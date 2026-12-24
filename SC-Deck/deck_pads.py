"""Short pulses on a Deck's own pads. No device settings, grabs or input remapping."""
import contextlib
import mmap
import os
from pathlib import Path
import select
import struct
import sys
import tempfile
import threading
import time

# A single, short, self-terminating burst per event. The Deck firmware
# accepts on time and gap in microseconds, repeat count and gain in dB.
# Keep the two defensive releases on their original Steam rumble path.
# See Linux drivers/hid/hid-steam.c, steam_haptic_pulse().
PATTERNS = {
    1: (1600, 2400, 32, 3),   # cannon, 128 ms
    2: (2100, 2400, 32, 3),   # other stores
    3: (2200, 2300, 46, 4),   # incoming hit
    4: (1800, 2700, 48, 3),   # afterburner
    5: (2100, 2600, 32, 3),   # touchdown
    6: (1500, 2200, 36, 3),   # lift-off, 133.2 ms
    7: (1500, 2100, 40, 3),   # gear up, 144 ms
    8: (1900, 2400, 28, 3),   # gear down
}


def is_deck():
    # The Steam environment variable alone is also used on other handhelds.
    try:
        return (sys.platform.startswith("linux") and
                Path("/sys/class/dmi/id/product_name").read_text().strip() in ("Jupiter", "Galileo"))
    except (OSError, UnicodeError):
        return False


def solo_deck(inputs=Path("/sys/class/input")):
    """Auto is conservative. Let Steam route the rumble if another pad may be playing."""
    if not is_deck():
        return False
    # Allow the built-in controller and one Steam virtual pad. Steam can
    # hide the physical controller, so the virtual pad may be all we see.
    # open_pad still requires a live, matching physical Deck HID report.
    visible = set()
    try:
        for node in inputs.glob("event[0-9]*"):
            dev = node/"device"
            words = (dev/"capabilities/key").read_text().split()
            bits = 64 if sys.maxsize > 2**32 else 32
            keys = sum(int(word,16) << (i*bits) for i,word in enumerate(reversed(words)))
            if not (keys & ((0xffffffff << 0x120) | (15 << 0x220) | (1 << 0x2c0))):
                continue
            pair = tuple(int((dev/"id"/part).read_text(),16) for part in ("vendor","product"))
            if pair not in ((0x28de,0x1205),(0x28de,0x11ff)) or pair in visible:
                return False
            visible.add(pair)
    except (OSError, ValueError):
        return False
    return bool(visible)


def enabled(strength):
    return strength == 8 or (strength == 12 and solo_deck())


def packet(event, pad):
    if pad not in (0, 1):
        raise ValueError("Unknown pad")
    # Zero is the Linux hidraw report ID. Payload 0x8f is a finite pulse.
    return struct.pack("<BBBBHHHb", 0, 0x8f, 8, pad, *PATTERNS[event]).ljust(65, b"\0")


def send(fd, event, ioctl=None):
    if ioctl is None:
        from fcntl import ioctl
    for pad in (0, 1):
        data = packet(event, pad)
        # HIDIOCSFEATURE(65) on x86-64. No user-controlled command bytes.
        if ioctl(fd, 0xc0414806, bytearray(data)) <= 0:
            raise OSError("The Deck rejected the pulse.")


def open_pad():
    if not sys.platform.startswith("linux"):
        raise OSError("Deck pads need SteamOS or Linux on a Steam Deck.")
    from fcntl import ioctl
    # Several HID interfaces share these IDs. Require a live Deck gamepad
    # report as well. Each hidraw opener gets its own copy of input reports.
    denied = False
    for node in Path("/sys/class/hidraw").glob("hidraw*"):
        try:
            props = (node/"device/uevent").read_text().lower().splitlines()
            if "hid_id=0003:000028de:00001205" not in props:
                continue
            fd = os.open("/dev/"+node.name, os.O_RDWR | os.O_NONBLOCK | os.O_CLOEXEC | os.O_NOFOLLOW)
            try:
                info = ioctl(fd, 0x80084803, bytes(8))  # HIDIOCGRAWINFO
                if struct.unpack("<IHH", info) == (3, 0x28de, 0x1205):
                    end = time.monotonic()+0.12
                    while time.monotonic() < end:
                        if not select.select([fd], [], [], .03)[0]:
                            continue
                        frame = os.read(fd, 128)
                        if len(frame) == 64 and frame[:4] == b"\x01\x00\x09\x40":
                            ready, fd = fd, None
                            return ready
            finally:
                if fd is not None:
                    os.close(fd)
        except PermissionError:
            denied = True
        except OSError:
            continue
    if denied:
        raise OSError("Linux hasn't given this app access to the built-in pads. Use Strong in Flight Deck.")
    raise OSError("No live Steam Deck pads detected. This option needs the built-in Steam Deck controller.")


def try_pads():
    fd = open_pad()
    try:
        send(fd, 5)
    finally:
        os.close(fd)
    return "Sent a landing pulse to both trackpads. If you felt it, select Deck pads under Rumble strength and confirm a flight."


def listen(fd, shared, done, stats, auto=False):
    # Read the newest cue only. No queue of old events after a pause or stutter.
    last, allowed, recheck = 0, 0.0, 0.0
    while not done.wait(.005):
        word = struct.unpack_from("<I", shared, 4)[0]
        now = time.monotonic()
        if word != last:
            last = word
            event = word & 255
            if event not in PATTERNS or now < allowed:
                continue
            if auto and now >= recheck:
                # Stop sending directly if a second pad joins during play.
                # This worker is independent of the simulation thread.
                if not solo_deck():
                    return
                recheck = now + 1
            try:
                send(fd, event)
                stats[0] += 1
            except OSError:
                stats[1] = True
                return
            allowed = now + .055


@contextlib.contextmanager
def bridge(folder, env, winpath, auto=False):
    # A private shared word lets Proton signal events without blocking the
    # game on a USB call. SDL rumble stays available on every failure path.
    env.pop("FD_DECK_TAPS", None)
    with contextlib.ExitStack() as stack:
        try:
            fd = open_pad()
            stack.callback(os.close, fd)
            tmp = Path(stack.enter_context(tempfile.TemporaryDirectory(dir=folder)))
            path = tmp/"cues.bin"
            f = stack.enter_context(path.open("x+b"))
            f.write(b"FDP1"+bytes(12))
            f.flush()
            shared = stack.enter_context(mmap.mmap(f.fileno(),16))
            done, stats = threading.Event(), [0, False]
            worker = threading.Thread(target=listen, args=(fd,shared,done,stats,auto), daemon=True)
            worker.start()
        except (OSError, RuntimeError, ValueError) as error:
            print("Using ordinary rumble.", error, flush=True)
            yield False
            return
        env["FD_DECK_TAPS"] = winpath(path)
        try:
            yield True
        finally:
            done.set()
            worker.join()
            env.pop("FD_DECK_TAPS", None)
            print("Deck pad cues sent:", stats[0], "disconnected:", stats[1], flush=True)
