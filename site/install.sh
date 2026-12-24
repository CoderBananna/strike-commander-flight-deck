#!/usr/bin/env bash
# STRIKE COMMANDER FLIGHT DECK   /   SteamOS and Linux desktop installer
#
# Read this first. The main menu is in install() near the bottom.
# On a new machine you can try Rumble Lab before adding Flight Deck.
# On an existing install choose Rumble Lab and diagnostic reports.
# Reports stay local. Use Copy report or photograph the QR to share one.
# The generated block below includes only the diagnostic tools, their
# offline viewer and the file checks for the optional lab download.
# This is a single file so you can save it, read it and run it with bash.
# It does NOT need sudo, install packages, change DNS, or open a firewall.
#
#   Update       Get the Roland preview from its own GitHub release.
#   Return       Restore 2.1.3 while keeping your pilot and imported ROMs.
#   Repair       Re-run setup with the files already on disk. No internet needed.
#   Exports      Optionally download verified FFmpeg into a compatible kit.
#   Rumble Lab   Try a controller, or read and share a local diagnostic report.
#   Check        Inspect the local game, Proton, controller files and shortcut.
#   Backups      Review old copies beside this kit. Save pilots before removal.
#   Remove       Disconnect the managed Steam shortcut. Keep the kit and saves.
#   Uninstall    Choose a dated backup or confirm deletion of the entire kit.
#   Exit         Close the maintenance menu without changing anything.
#
# Install, Repair and Update use the game's own files to build a private copy.
# Updates and repairs need room for a temporary working copy. Choose whether
# to keep the old folder afterwards. Cleanup is a separate, optional action.
# After an interrupted flight the working copy can also restore the joystick
# settings saved by STICK.COM. It keeps the small originals in Recovered controls.
# Temporary sound and practice settings go in Recovered settings. The game
# in your Steam library, the Roland ROMs and your music selection stay put.
# The Steam shortcut also runs these checks locally before and after play.
# Steam can stop the entire process tree, so recovery never depends on an
# exit handler running. No background service, internet or Steam restart.
# They can install templates under Steam/controller_base/templates, then ask the
# kit to edit the selected account's shortcuts, controller settings and artwork.
# The original Strike Commander game and shared controller templates stay put
# when you remove the shortcut. No game files, saves or account IDs get uploaded.
# The optional media download is separate. Only choosing it contacts GitHub
# for FFmpeg. Playing, watching films and saving WAV files need none of it.
#
# On a Deck, leave Steam open for the controls and finish any games first.
# Choose a layout, then press "Close Steam and continue" when you're ready.
# Setup handles the restart. With multiple clients it asks you to exit manually.
# All the animation is local to the terminal. Set NO_COLOR=1 for plain colours.
#
# For a non-standard install, download this file and use one or more options:
#   bash install.sh --steam "/path/to/Steam" --game "/path/to/Strike Commander"
#   bash install.sh --folder "/path/to/SC-Deck" --user 12345678
#
# The shell handles one job. Start the Python 3 interpreter already on the PC.
# The quoted block below is plain Python. Bash cannot expand any of its contents.
# We keep a readable copy for the offline manager. The last line starts setup.
install_flight_deck() (
  set -eu
  if ! command -v python3 >/dev/null; then
    echo 'Flight Deck needs Python 3.8 or newer. Report FD-PYTHON at https://github.com/CoderBananna/strike-commander-flight-deck/issues/new' >&2
    exit 1
  fi
  python3 -I -c 'import sys; INSTALLER_SOURCE=sys.stdin.read(); exec(compile(INSTALLER_SOURCE,"Flight Deck setup","exec"))' "$@" <<'FLIGHT_DECK_PYTHON'
import argparse
from contextlib import contextmanager
import datetime
import filecmp
import time
import threading
import textwrap
import hashlib
import html
import http.client
import json
import os
from pathlib import Path
import re
import shutil
import socket
import ssl
import stat
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
import zipfile

# Only accept assets from this project. The download URL is constructed from
# the checked version number below. No archive is trusted just by its filename.
REPO = "CoderBananna/strike-commander-flight-deck"
PREVIEW_TAG = "v2.1.4-preview.1"
STABLE_TAG = "v2.1.3"
TAGS = "https://api.github.com/repos/" + REPO + "/releases/tags/"
API = TAGS + PREVIEW_TAG
DOWNLOADS = "https://github.com/" + REPO + "/releases/download/"
LIMIT = 128 * 1024 * 1024


# ------- The bit we would have put on a 1990s shareware disk -------
# Only animate an interactive terminal. Logs, pipes and simple terminals get
# plain text, with one line per completed step. Never clear the player's history,
# hide the cursor or change the terminal size. NO_COLOR turns off ANSI styling.
def interactive():
    return sys.stdout.isatty() and os.environ.get("TERM") != "dumb"


def width():
    return max(1, shutil.get_terminal_size((80, 24)).columns - 1)


def ink(text, colour):
    if interactive() and not os.environ.get("NO_COLOR"):
        return "\033[1;"+str(colour)+"m"+text+"\033[0m"
    return text


def log(label, detail, colour=36):
    step(label)
    print(ink("  [%-6s] " % label, colour)+str(detail), flush=True)


def intro():
    if not interactive():
        print("Strike Commander  /  Flight Deck  /  SteamOS + Linux", flush=True)
        return
    # F-16 in plan view. A narrow Konsole still gets the title, without
    # wrapping a wingtip around onto the next line.
    jet = r"""
              /\
             /  \
             |()|
           / |()| \
       | _/  |  |  \_ |
   |___/   __|  |__   \___|
   |____---. |  | .---____|
           /_|  |_\
          /__|==|__\
             '~~'""".splitlines()[1:]
    title = r"""
   S T R I K E   C O M M A N D E R

   ____ _    ___ ___ _  _ _____
  |  __| |  |_ _/ __| || |_   _|
  |  _|| |__ | | (_ | __ | | |
  |_|  |____|___\___|_||_| |_|
   ___  ___ ___ _  __
  |   \| __/ __| |/ /
  | |) | _| (__|   <
  |___/|___\___|_|\_\ """.rstrip().splitlines()[1:]
    cols = min(78, width())
    rule = ink("="*cols, 36)
    print("\n"+rule)
    if cols >= 68:
        for i, (wing, letters) in enumerate(zip(jet, title)):
            print(ink("  "+wing.ljust(32), 36)+ink(letters, 33 if i < 6 else 37))
    else:
        if cols >= 28:
            for line in jet:
                print(ink(line, 36))
        print(ink("STRIKE COMMANDER"[:cols], 33))
        print(ink("FLIGHT DECK"[:cols], 37))
    print(rule, flush=True)


@contextmanager
def activity(task, total=0):
    # Most of the time we're waiting for disk, Steam or a network reply.
    # A small helper redraws ONE line while we wait. It never touches the
    # files or Steam. The caller supplies real bytes written for a download.
    # For work of unknown duration we show a spinner and seconds, no fake %.
    live = interactive()
    if not live or total:
        log("BUSY", task)
    start = time.monotonic()
    count = 0

    def progress(received):
        nonlocal count
        count = received

    def frame(tick):
        cols = min(76, width())
        spinner = "|/-\\"[tick % 4]
        if total:
            received = count
            percent = 100 * received // total
            stats = "%3d%%  %.1f / %.1f MiB" % (percent, received/1048576, total/1048576)
            if cols < 38:
                stats = "%3d%%" % percent
            size = max(0, cols - len(stats) - 10)
            filled = received * size // total
            line = "  "+spinner+" ["+"#"*filled+"."*(size-filled)+"] "+stats
        else:
            line = "  %s  %ds  %s" % (spinner, int(time.monotonic()-start), task)
        print("\r"+ink(line[:cols].ljust(cols), 33), end="", flush=True)

    def animate():
        tick = 1
        while not stopped.wait(0.12):
            frame(tick)
            tick += 1

    worker = None
    if live:
        stopped = threading.Event()
        worker = threading.Thread(target=animate, daemon=True)
        frame(0)
        worker.start()
    try:
        yield progress
    finally:
        # Finish the redraw before the next log line, including on Ctrl+C,
        # transfer errors and timeouts. Failures never get a green OK.
        if worker:
            stopped.set()
            worker.join()
            print("\r"+" "*min(76, width())+"\r", end="", flush=True)
    if total:
        if live:
            frame(0)
            print(flush=True)
        else:
            log("FILE", "%d%%  %.1f MiB received" % (100 * count // total, count/1048576), 36)
    else:
        log("OK", "%s  (%.1fs)" % (task, time.monotonic()-start), 32)


def require(ok, message):
    if not ok:
        raise ValueError(message)


class DownloadError(ValueError):
    """A failed transfer can return to the local maintenance menu."""


def get(url):
    request = urllib.request.Request(url, headers={"User-Agent":"StrikeCommanderFlightDeck-Setup"})
    response = urllib.request.urlopen(request, timeout=25)
    require(response.status == 200 and response.url.startswith("https://"), "Unexpected download response.")
    return response


def download(path, returning=False):
    # Retry transient failures only. Start a partial ZIP from scratch rather
    # than joining two transfers. Don't retry a bad checksum or TLS certificate.
    for attempt in range(3):
        try:
            transfer(path, returning)
            return
        except urllib.error.HTTPError as exc:
            if exc.code in (403,429):
                raise DownloadError("GitHub declined the request or reached its rate limit. Try again later.") from exc
            if exc.code < 500:
                raise DownloadError("GitHub returned HTTP "+str(exc.code)+". Check the release page.") from exc
            problem = "GitHub returned HTTP "+str(exc.code)+"."
        except (urllib.error.URLError,socket.gaierror,TimeoutError,ConnectionError,http.client.IncompleteRead) as exc:
            cause = getattr(exc,"reason",exc)
            if isinstance(cause,ssl.SSLError):
                raise DownloadError("Could not verify the secure connection. Check your clock and network.") from exc
            if isinstance(cause,socket.gaierror) or "name resolution" in str(cause).lower():
                problem = ("DNS couldn't find GitHub's download service. Check Wi-Fi, sign in to any "
                           "network welcome page, then try opening github.com in a browser.")
            else:
                problem = "GitHub couldn't be reached. Check your connection and try again. "+str(cause)
        if attempt < 2:
            log("RETRY", problem+" Retrying in %d s." % (2**attempt), 33)
            # This path is inside this run's private temporary directory.
            path.unlink(missing_ok=True)
            time.sleep(2**attempt)
    raise DownloadError(problem)


def transfer(path, returning=False):
    # The public latest endpoint skips prereleases. Ask for the exact tag
    # the player selected. A missing preview must never install stable.
    # Check the name, byte count and SHA-256 supplied for that release asset.
    # This detects corruption, not a compromise of the GitHub account itself.
    wanted = STABLE_TAG if returning else PREVIEW_TAG
    with activity("Ask GitHub for "+wanted), get(TAGS + wanted) as reply:
        release = json.loads(reply.read(1048576))
    tag = release.get("tag_name", "")
    require(tag == wanted and release.get("draft") is False and
            release.get("prerelease") is (not returning), "Couldn't verify "+wanted+".")
    name = "Flight-Deck-" + tag[1:] + "-Steam-Deck.zip"
    matches = [a for a in release["assets"] if a["name"] == name and a["state"] == "uploaded"]
    require(len(matches) == 1, "Steam Deck package missing. Try again later.")
    asset = matches[0]
    size = asset["size"]
    require(0 < size <= LIMIT, "Unexpected download size.")
    digest = asset.get("digest") or ""
    require(re.fullmatch(r"sha256:[a-f0-9]{64}", digest), "No SHA-256 digest published.")
    log("VERSION", "Flight Deck "+tag+"  /  SteamOS + Linux", 33)
    log("ZIP", "%s  (%.1f MiB)" % (name, size/1048576))
    # Stream at most 256 KiB at a time so the whole ZIP needn't sit in RAM.
    # Exclusive creation (xb) refuses to overwrite anything already there.
    checksum = hashlib.sha256()
    with activity("Download the kit", size) as progress, \
            get(DOWNLOADS + tag + "/" + name) as source, path.open("xb") as stream:
        while True:
            block = source.read(262144)
            if not block:
                break
            require(stream.tell() + len(block) <= size, "Oversized download.")
            checksum.update(block)
            stream.write(block)
            progress(stream.tell())
    require(path.stat().st_size == size and digest == "sha256:" + checksum.hexdigest(),
            "Incomplete download or SHA-256 mismatch. Nothing installed.")
    log("OK", "Verified file size and SHA-256 for "+tag, 32)


def unpack(archive, folder):
    # Don't use extractall. A damaged or unexpected archive must never reach
    # outside our staging folder or supply its own copy of the player's profile.
    # Reject links, absolute paths, duplicate entries and unusually large ZIPs.
    with zipfile.ZipFile(archive) as z:
        files = z.infolist()
        require(len(files) < 4096 and sum(f.file_size for f in files) <= 4 * LIMIT,
                "Unexpected package size.")
        seen = set()
        for item in files:
            pieces = item.filename.split("/")
            require(len(pieces) >= 2 and pieces[0] == "SC-Deck"
                    and pieces[1].lower() != "profile"
                    and not any(s in ("", ".", "..") or "\\" in s or ":" in s for s in pieces)
                    and stat.S_ISREG(item.external_attr >> 16)
                    and item.filename not in seen, "Unexpected archive entry.")
            seen.add(item.filename)
            dest = folder.joinpath(*pieces[1:])
            dest.parent.mkdir(parents=True, exist_ok=True)
            with z.open(item) as source, dest.open("wb") as target:
                shutil.copyfileobj(source, target)
            dest.chmod(0o755 if dest.suffix == ".sh" else 0o644)
        require({"SC-Deck/Setup.sh", "SC-Deck/flight.py", "SC-Deck/DECK.COM"} <= seen,
                "The package is missing setup files.")


# BEGIN steam_paths.py
"""Steam discovery shared with the self-contained web installer. No Steam writes."""
import os
from pathlib import Path
import re


def distinct_paths(paths):
    # A typical Deck exposes the same Steam client through several links.
    # Resolve them first so we never ask the player to choose between aliases.
    seen = set()
    for path in paths:
        try:
            if not path.is_absolute() or not path.is_dir():
                continue
            real = path.resolve()
            if real not in seen:
                seen.add(real)
                yield real
        except (OSError, RuntimeError):
            continue  # A stale mount or cyclic symlink should not hide the next library.


def linux_clients(home, env=None):
    env = os.environ if env is None else env
    # Look for Steam itself, not a particular distribution or username.
    # Native packages use XDG, Valve or Debian paths. Flatpak and Snap have
    # separate, per-application data folders. Do not search the whole drive.
    locations = []
    for key in ("STEAM_COMPAT_CLIENT_INSTALL_PATH", "STEAM_ROOT", "STEAM_DIR"):
        if env.get(key):
            locations.append(Path(env[key]))
    if env.get("XDG_DATA_HOME"):
        locations.append(Path(env["XDG_DATA_HOME"]) / "Steam")
    for base in (home, home/".var/app/com.valvesoftware.Steam", home/"snap/steam/common"):
        for relative in (".local/share/Steam", ".steam/steam", ".steam/root",
                         ".steam/debian-installation", "data/Steam", ".steam/Steam"):
            locations.append(base / relative)
    for folder in distinct_paths(locations):
        if (folder/"steamapps").is_dir() or (folder/"userdata").is_dir():
            yield folder


def client_kind(client):
    # Use the client we actually found to decide which command can start it.
    path = client.as_posix() + "/"
    if "/.var/app/com.valvesoftware.Steam/" in path:
        return "Flatpak"
    if "/snap/steam/" in path:
        return "Snap"
    return "Steam"


def library_paths(client):
    # Steam records extra libraries (including SD cards) in libraryfolders.vdf.
    # Older clients used a number as the key, newer ones put the path inside
    # a numbered section. Missing mounts are skipped by distinct_paths().
    def candidates():
        yield client
        for where in ("steamapps", "config"):
            try:
                data = (client/where/"libraryfolders.vdf").read_text("utf-8-sig", errors="replace")
            except OSError:
                continue
            for name in re.findall(r'"(?:path|[0-9]+)"\s+"([^"\n]+)"', data, re.I):
                yield Path(name.replace("\\\\", "\\"))
    yield from distinct_paths(candidates())


def installed_game(client):
    # 3067110 is Strike Commander. Prefer the manifest's install folder but
    # also handle a missing manifest and case differences on Linux disks.
    for folder in library_paths(client):
        apps = folder/"steamapps"
        names = ["Strike Commander"]
        try:
            manifest = (apps/"appmanifest_3067110.acf").read_text("utf-8-sig", errors="replace")
            found = re.search(r'"installdir"\s+"([^/\\"]+)"', manifest, re.I)
            if found and found[1] not in (".", ".."):
                names.insert(0, found[1])
        except OSError:
            pass
        for name in names:
            candidate = apps/"common"/name
            try:
                if any(f.name.lower() == "strike.exe" and f.is_file() for f in candidate.iterdir()):
                    return candidate.resolve()
            except OSError:
                continue
    return None


def steam_users(client):
    # Ignore account 0 and leftover empty directories. No passwords or tokens
    # are read. We just check whether a per-account configuration file exists.
    try:
        return sorted(p.name for p in (client/"userdata").iterdir()
                      if re.fullmatch(r"[1-9][0-9]{0,9}", p.name)
                      and (p/"config/localconfig.vdf").is_file())
    except OSError:
        return []
# END steam_paths.py


class Cancelled(Exception):
    pass


# ------- Menus and messages -------
# Prefer KDE's KDialog on a Deck. Zenity works on desktops such as GNOME.
# With neither installed, use the terminal. Closing a menu means cancel.
def gui():
    if os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"):
        for program in ("kdialog", "zenity"):
            if shutil.which(program):
                return program
    return None


def message(body, error=False, summary=None, title="Flight Deck", emphasis=()):
    # Keep full paths and diagnostics in the scrollback. One long filename
    # should never push the buttons off a handheld screen.
    if error:
        print(ink("  [ERROR] ", 31)+body, file=sys.stderr, flush=True)
    else:
        print(body, flush=True)
    body = summary or body
    if len(body.splitlines()) > (11 if summary else 8) or any(len(line)>60 for line in body.splitlines()):
        lines = [part for line in body.splitlines() for part in textwrap.wrap(line, 54)]
        body = "\n".join(lines[:6])+("\n\nFull details in the terminal." if len(lines)>6 else "")
    app = gui()
    # Only the short success card uses rich text. KDE understands Qt HTML,
    # Zenity uses Pango with real newlines. Escape text before adding bold.
    if emphasis:
        lines = [("<b>"+html.escape(line)+"</b>" if line in emphasis else html.escape(line))
                 for line in body.splitlines()]
        body = ("<html>"+"<br>".join(lines)+"</html>") if app=="kdialog" else "\n".join(lines)
    if app == "kdialog":
        subprocess.run([app, "--title", title, "--error" if error else "--msgbox", body])
    elif app:
        subprocess.run([app, "--title="+title, "--error" if error else "--info",
                        *([] if emphasis else ["--no-markup"]), "--width=500", "--text", body])


def choose(question, options):
    app = gui()
    if app:
        # Both window managers already provide a Cancel button. Keep the
        # rows for actual choices, and put long folder names in the terminal.
        rows = [(key, label) for key, label in options if key!="cancel"]
        if any(len(label)>48 for _, label in rows):
            for i, (_, label) in enumerate(rows, 1):
                log(str(i), label)
            rows = [(key, "%d. %s" % (i, label if len(label)<=44 else label[:14]+"..."+label[-27:]))
                    for i, (key, label) in enumerate(rows, 1)]
            question += "\nFull paths are in the terminal."
        # The maintenance menu can have nine rows. Leave room for larger
        # fonts and the panel on a 1280 x 800 Deck, even at desktop scaling.
        height = str(min(512, 206 + 34*len(rows)))
        args = ([app, "--title", "Flight Deck", "--geometry", "600x"+height,
                 "--menu", question] if app == "kdialog" else
                [app, "--list", "--title=Flight Deck", "--text", html.escape(question),
                 "--width=600", "--height="+height, "--column=ID", "--column=Choose an option",
                 "--hide-column=1", "--print-column=1"])
        log("SELECT", question.splitlines()[0], 33)
        answer = subprocess.run(args + [s for pair in rows for s in pair],
                                capture_output=True, text=True)
        if answer.returncode == 0 and answer.stdout.strip() in dict(rows):
            return answer.stdout.strip()
        if answer.returncode in (1, 2, 5):
            raise Cancelled()
        if answer.returncode == 0:
            raise ValueError("No option selected. Select a row before pressing OK.")
    # With curl | bash and the embedded Python, stdin isn't the user's terminal.
    try:
        with open("/dev/tty","w",encoding="utf-8") as tty, open("/dev/tty","r",encoding="utf-8") as keyboard:
            tty.write("\nFlight Deck\n"+question+"\n")
            for i, (_, label) in enumerate(options, 1):
                tty.write("  %d. %s\n" % (i, label))
            tty.write("Choose a number, or press Enter to exit. " if "exit" in dict(options) else
                      "Choose a number, or press Enter to cancel. ")
            tty.flush()
            value = keyboard.readline().strip()
            if value.isdigit() and 1 <= int(value) <= len(options):
                return options[int(value)-1][0]
    except OSError:
        raise ValueError("Open a terminal in Desktop Mode or install KDialog or Zenity to choose an option.")
    raise Cancelled()


def confirm(question, label, *, closing_steam=False):
    # A menu is a poor fit here. Its OK button accepts the highlighted row,
    # which used to be Cancel. Give each action its own button instead.
    # KDialog and Zenity report a button press through the exit code. They
    # don't print a menu selection. Only a successful exit permits the action.
    app = gui()
    if app == "kdialog":
        command = [app, "--title", "Flight Deck", "--yes-label", label,
                   "--no-label", "Cancel", "--yesno" if closing_steam else "--warningyesno", question]
    elif app == "zenity":
        command = [app, "--question", "--title=Flight Deck", "--no-markup",
                   "--width=460", "--ok-label="+label, "--cancel-label=Cancel",
                   "--text", question]
        if not closing_steam:
            command.append("--default-cancel")
    else:
        # Without a desktop, print the choices on the controlling terminal.
        # This still requires an explicit number. Empty input cancels setup.
        if choose(question, [("yes", label), ("cancel", "Cancel")])=="yes":
            return
        raise Cancelled()

    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode == 0:
        return
    if result.returncode in (1, 2, 5):
        raise Cancelled()
    raise ValueError("Couldn’t show the confirmation. No action taken. "+result.stderr.strip()[:300])


# ------- Find local installations before trying the network -------
def record(path):
    # Reading the small setup records lets us find a moved or custom kit.
    # A corrupt record is not permission to edit an unknown shortcut.
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 1048576:
        return {}
    try:
        data = json.loads(path.read_text("utf-8"))
        return data if isinstance(data, dict) else {}
    except (ValueError, OSError):
        return {}


def records(home):
    return home/".local/state/strike-commander-flight-deck"


def managed_by(home, dest):
    expected = '"'+str(dest/"Flight Deck.sh")+'"'
    # Only the account whose recorded executable points at this exact folder
    # can remove its managed shortcut. Titles alone aren't unique.
    for marker in records(home).glob("*/installed.json"):
        rec = record(marker)
        shortcut = rec.get("shortcut")
        if marker.parent.name.isdigit() and isinstance(shortcut,dict) and shortcut.get("exe") == expected:
            yield marker.parent.name


def integration_found(home, dest, client=None, user=None):
    expected = ('"'+str(dest/"Flight Deck.sh")+'"').encode()+b"\0"
    for account in managed_by(home, dest):
        if user and account != user:
            continue
        for root in ([client] if client else linux_clients(home)):
            try:
                buf = (root/"userdata"/account/"config/shortcuts.vdf").read_bytes()
                if b"Strike Commander - Flight Deck\0" in buf and expected in buf:
                    if (dest/"Library/studio-icon.png").is_file():
                        second = ('"'+str(dest/"Asset Studio.sh")+'"').encode()+b"\0"
                        return b"Strike Commander - Asset Studio\0" in buf and second in buf
                    return True
            except OSError:
                continue
    return False


def recognised(folder):
    if not folder.is_dir() or folder.is_symlink():
        return False
    # Allow a missing menu or script so a failed setup can still be repaired.
    # Naming an arbitrary directory SC-Deck is not enough to qualify.
    files = ("Setup.sh", "flight.py", "DECK.COM", "steam_setup.py", "Missions.json", "FLIGHT.BAT")
    return sum((folder/f).is_file() for f in files) >= 4 and (
        (folder/"Layouts").is_dir() or (folder/"profile/BUILD.TXT").is_file())


def installs(home):
    locations = [home/"SC-Deck", home/".var/app/com.valvesoftware.Steam/data/SC-Deck",
                 home/"snap/steam/common/SC-Deck", home/"Downloads/SC-Deck", home/"Games/SC-Deck",
                 home/"Desktop/SC-Deck"]
    for marker in records(home).glob("*/installed.json"):
        shortcut = record(marker).get("shortcut")
        if not isinstance(shortcut,dict):
            continue
        path = shortcut.get("exe","")
        if isinstance(path, str) and path.endswith('/Flight Deck.sh"') and path.startswith('"/'):
            locations.append(Path(path[1:-1]).parent)
    return list(distinct_paths(p for p in locations if recognised(p) and
                              not p.name.startswith(("SC-Deck-backup-", "SC-Deck-removed-"))))


def select(items, question, label=str):
    if len(items) == 1:
        return items[0]
    require(items, question)
    return items[int(choose(question, [(str(i),label(v)) for i,v in enumerate(items)]))]


def select_client(home, dest, specified=None):
    # Prefer the previous selection, then a Steam library containing the game.
    # A genuine tie goes to the user. A stale alias must never win by accident.
    roots = [specified.expanduser().resolve()] if specified else list(linux_clients(home))
    if dest:
        saved = record(dest/".flight-deck.json").get("steam")
        if saved and list(managed_by(home,dest)):
            # A Steam user number can exist in two clients. Never apply one
            # client's undo record to the other's controller configuration.
            require(any(str(c)==saved for c in roots), "This shortcut belongs to "+str(saved)+
                    ". Mount that Steam folder or use --steam to select it.")
            roots = [c for c in roots if str(c)==saved]
        elif not specified and saved and Path(saved).is_absolute() and steam_users(Path(saved)):
            roots = [Path(saved)]
        matched = [c for c in roots if str(c) == saved or integration_found(home,dest,c)]
        if matched:
            roots = matched
    viable = [p for p in roots if steam_users(p)]
    if not dest:
        games = [p for p in viable if installed_game(p)]
        if len(games) == 1:
            return games[0]
    require(viable, "Couldn't find a signed-in Steam client. Open Steam once and sign in. "
                    "For a custom location, run the installer with --steam followed by your Steam folder.")
    return select(viable, "Which Steam library should have the shortcut?",
                  lambda c: client_kind(c)+"   "+str(c)+("   (game found)" if installed_game(c) else ""))


def default_folder(home, client):
    if client_kind(client)=="Flatpak":
        return home/".var/app/com.valvesoftware.Steam/data/SC-Deck"
    if client_kind(client)=="Snap":
        return home/"snap/steam/common/SC-Deck"
    return home/"SC-Deck"


def select_user(home, client, dest, requested, removing=False):
    users = steam_users(client)
    linked = [u for u in managed_by(home,dest) if u in users]
    if requested:
        require(requested in users,"Steam account not found in "+str(client))
        if not removing:
            return requested
        users = [requested]
        linked = [u for u in linked if u==requested]
    if removing:
        # An older kit may still have a recorded LaunchOptions change on the
        # store game. Its own integration helper can undo that change safely.
        if not linked:
            for uid in users:
                previous = record(records(home)/uid/"installed.json")
                if not previous.get("shortcut") and str(dest) in str(previous.get("value","")):
                    linked.append(uid)
        return select(linked, "Choose the Steam account to disconnect.") if linked else None
    return select(linked or users, "Choose your Steam account number.")


# ------- Steam shutdown and restart -------
def steam_running():
    # Check this user's process list. Some Linux images don't ship pgrep, so
    # the kernel's /proc list is the fallback. No processes get killed here.
    if shutil.which("pgrep"):
        code = subprocess.run(["pgrep","-u",str(os.getuid()),"-x","steam"],
                              stdout=subprocess.DEVNULL).returncode
        if code in (0,1):
            return code == 0
    require(Path("/proc/self/comm").is_file(), "Can't check Steam. Run this from a Linux desktop.")
    for f in Path("/proc").glob("[0-9]*/comm"):
        try:
            if f.stat().st_uid == os.getuid() and f.read_text().strip()=="steam":
                return True
        except (OSError,UnicodeError):
            continue
    return False


def steam_command(client):
    kind = client_kind(client)
    commands = {"Flatpak":["flatpak","run","com.valvesoftware.Steam"],
                "Snap":["snap","run","steam"],"Steam":["steam"]}
    args = commands[kind]
    path = shutil.which(args[0])
    if path:
        return [path]+args[1:]
    return []


@contextmanager
def pause_steam(home, client):
    if not steam_running():
        log("STEAM", "Already closed. Open Steam when setup finishes.")
        yield
        return
    # Steam writes its settings when it exits. Editing them first risks losing
    # our changes. With two clients, let the user close the right one by hand.
    command = steam_command(client)
    require(command and list(linux_clients(home)) == [client],
            "Please quit Steam completely, then try again. I couldn't safely choose which client to restart.")
    # This is the last question. The Deck needs Steam for desktop controls,
    # so the player must be able to finish every choice before Steam exits.
    try:
        log("STEAM", "Finish any games. Leave Steam open and confirm in the window.", 33)
        confirm("Finish any games and leave Steam open.\n\n"
                "Steam will close and restart in the tray.\n"
                "Your controls may pause. No further input needed.",
                "Close Steam and continue", closing_steam=True)
    except Cancelled:
        raise Cancelled("Cancelled before closing Steam. No shutdown request was sent.") from None
    # Send the same graceful shutdown request as the Steam menu, then wait up
    # to one minute. If it stays open, leave all profile and Steam files alone.
    # If the player closed Steam while the question was visible, there is
    # no need to send another shutdown request to a client that has exited.
    try:
        with activity("Wait for Steam to close"):
            request = None
            if steam_running():
                request = subprocess.Popen(command+["-shutdown"], stdin=subprocess.DEVNULL,
                                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            for _ in range(60):
                if not steam_running():
                    break
                time.sleep(1)
            else:
                raise ValueError("Steam is still running. Close any games or Steam prompts, then try again.")
            if request:
                request.poll()
        log("STEAM", "Steam is closed. No input needed.", 32)
        yield
    finally:
        # This branch runs on both success and failure. Steam stays closed
        # if it was already closed when the installer started.
        if not steam_running():
            try:
                log("STEAM", "Restarting Steam in the tray so you can see the setup guide.", 33)
                # Steam usually opens its Library over the final instructions.
                # Ask this invocation to stay in the tray. Don't change any
                # persistent Steam settings. Give the Deck controls a moment
                # to reconnect before displaying export or completion windows.
                subprocess.Popen(command+["-silent"], start_new_session=True, stdin=subprocess.DEVNULL,
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                for _ in range(24):
                    if steam_running():
                        time.sleep(2)
                        break
                    time.sleep(.5)
                else:
                    log("STEAM", "Open Steam from the tray or start it manually if needed.", 33)
            except OSError:
                print("Please reopen Steam.", file=sys.stderr)


def installed_version(dest):
    # Read a version string without starting the installed launcher. This tells
    # us what is on disk, even with Wi-Fi off. Only Update asks GitHub.
    file = dest/"flight.py"
    if file.is_file() and not file.is_symlink():
        match = re.search(r'^VERSION\s*=\s*"([0-9.]+)"(?:[ \t]*# (Preview [0-9]+))?',file.read_text("utf-8",errors="replace"),re.M)
        if match:
            return " v"+match[1]+(" "+match[2] if match[2] else "")
    return ""


def action_for(version, dest=None):
    options = [("update","Install 2.1.4 Preview 1 from GitHub"),
               ("repair","Repair this version (offline)"),
               ("check","Check local files and Steam setup"),
               ("tools","Rumble Lab and diagnostic reports"),
               ("remove","Remove shortcut and keep Flight Deck"),
               ("uninstall","Uninstall Flight Deck..."),
               ("exit","Exit without changes")]
    try:
        if dest:
            count = sum(1 for _ in backup_candidates(dest))
            if count:
                log("FOUND", "Dated copies beside Flight Deck: "+str(count)+". Choose Clean up old backups to review them.", 33)
                options.insert(3, ("backups","Clean up old backups…"))
        if dest and (dest/"exports.py").is_file():
            options.insert(3,("exports","Enable MP3 and MP4 exports"))
        if version.strip()=="v2.1.4 Preview 1":
            options.insert(1, ("return","Return to stable 2.1.3"))
        return choose("Manage Flight Deck\nInstalled on this device   Flight Deck"+version, options)
    except Cancelled:
        # Closing the main menu is a normal exit. A cancelled Steam shutdown
        # or destructive operation still gets its own, separate explanation.
        return "exit"


# ------- Prepare, verify and connect a private copy -------
def offer_exports(dest, manual=False):
    # Older releases have no exporter. Let them keep using the same menu.
    # Run only this kit's helper. It checks for MP3, H.264 and AAC locally
    # before offering a download, and never changes system packages.
    tool = dest/"exports.py"
    if not tool.is_file() or tool.is_symlink():
        return
    cmd = [sys.executable, "-I", str(tool)]
    try:
        state = subprocess.run(cmd+["--check"], cwd=dest, timeout=25).returncode
        if state == 0:
            log("MEDIA", "MP3 and MP4 exports are ready. No download needed.", 32)
            if manual:
                message("MP3 and MP4 exports are ready. No download needed.")
            return
        if state != 1:
            if manual:
                message("Install FFmpeg for this system to enable exports.")
            return
        try:
            choice = choose("Save music as MP3 and films as MP4?\n"
                            "FFmpeg is an optional 65 MB download.\n"
                            "You can also add it from Asset Studio.",
                            [("skip","Skip for now"),("enable","Download FFmpeg into Flight Deck")])
        except Cancelled:
            return
        if choice != "enable":
            return
        with activity("Downloading and checking FFmpeg"):
            result = subprocess.run(cmd+["--install"], cwd=dest, timeout=420)
        if result.returncode:
            raise ValueError("Media setup did not finish.")
        if manual:
            message("MP3 and MP4 exports are ready. Reopen Asset Studio if it was running.")
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        log("MEDIA", str(exc), 33)
        show_report(exc)
        message("Flight Deck is still installed. Try Enable media exports in Asset Studio later.")


def nothing_running():
    require(not steam_running(), "Steam is running. Exit it completely before changing your shortcut.")


def check_flight(dest, proc=Path("/proc")):
    # Steam can be closed while Proton is still running. FDJOY.BAK exists
    # throughout a flight, but also survives a forced exit. Never use the file
    # alone to decide it's safe to recover. Check the two game hosts, including
    # Proton starting them, without stopping anything or looking at other users.
    require((proc/"self/comm").is_file(), "Couldn't check for a running flight. Close the game and try again from Desktop Mode.")
    hosts = {(dest/file).as_posix().lower() for file in ("profile/DOSBOX/DOSBox.exe","Scenery/Engine/Air.exe")}
    hosts.update({"z:"+path for path in hosts})
    for task in proc.glob("[0-9]*"):
        try:
            if task.stat().st_uid != os.getuid() or task.name == str(os.getpid()):
                continue
            name = (task/"comm").read_text(errors="replace").strip().lower()
            # Wine may present a Windows path, or just the process name.
            # If we can't distinguish two DOSBox sessions, leave both alone.
            if name in ("dosbox.exe", "air.exe"):
                raise ValueError("Close "+name+" before updating Flight Deck.\n"
                                 "Finish any flights and close the game menu, then try again.")
            if name.startswith(("proton","python","wine")):
                args = (task/"cmdline").read_bytes().split(b"\0")
                require(not any(os.fsdecode(a).replace("\\","/").lower() in hosts for a in args),
                        "Flight Deck is still running under Proton. Close the game and try again.")
        except (FileNotFoundError, ProcessLookupError):
            continue  # A process finished between listing it and reading it.


def saved_controls(profile):
    # STICK.COM makes this 75-byte record before borrowing the joystick ports.
    # See SC-Deck/Source/stick.py. A bad record needs attention, not a guess
    # at the player's settings. Check the size before reading any file.
    path = profile/"FDJOY.BAK"
    if not os.path.lexists(path):
        return None
    def read(file, size):
        require(file.is_file() and not file.is_symlink() and file.stat().st_size == size,
                "Can't restore the joystick settings. Check "+file.name+
                ".\nKeep FDJOY.BAK. Your installation and saves haven't changed.")
        return file.read_bytes()
    data = read(path,75)
    require(data[:4] == b"FD14" and data[4] <= 3 and data[5] <= 1 and data[40] <= 1,
            "I couldn't read the joystick backup. Keep FDJOY.BAK and your current installation. No settings were changed.")
    options = bytearray(read(profile/"OPTIONS.CFG",50))
    options[15] = data[4]  # Only the input mode. Keep other changes made in flight.
    restored = {"OPTIONS.CFG":bytes(options)}
    for name,offset in (("JOYA.DAT",5),("JOYB.DAT",40)):
        if os.path.lexists(profile/name):
            read(profile/name,34)
        # One presence byte followed by the 34 original calibration bytes.
        # A missing port should go back to having no calibration file.
        restored[name] = data[offset+1:offset+35] if data[offset] else None
    return restored


def keep_session_files(kit, folder, files):
    # Only the small files we are about to restore. Identical interruptions
    # reuse one copy rather than leaving a new folder after every flight.
    originals = {}
    for path in files:
        if path.exists():
            originals[path.relative_to(kit/"profile")] = path.read_bytes()
    if not originals:
        return
    key = hashlib.sha256()
    for name,data in sorted(originals.items()):
        key.update(name.as_posix().encode()+b"\0"+hashlib.sha256(data).digest())
    saved = kit/folder/("flight-"+key.hexdigest()[:20])
    for directory in (kit/folder,saved):
        require(not directory.is_symlink(), "Check the "+folder+" folder before flying.")
        directory.mkdir(exist_ok=True)
    for name,data in originals.items():
        copy = saved/name
        require(not copy.parent.is_symlink() and not copy.is_symlink(), "Unexpected link in "+folder+".")
        copy.parent.mkdir(exist_ok=True)
        if not copy.exists():
            restore_file(copy,data)
        require(copy.is_file() and copy.stat().st_size==len(data) and copy.read_bytes()==data,
                "Couldn't preserve "+name.name+" in "+folder+".")


def restore_file(path, data):
    # Never truncate a live configuration. If Steam stops us during recovery,
    # the file at its usual name is always either the old or the restored one.
    require(not path.is_symlink(), "Unexpected link at "+path.name+".")
    if data is None:
        path.unlink(missing_ok=True)
        return
    if path.is_file() and path.read_bytes()==data:
        return
    with tempfile.NamedTemporaryFile(dir=path.parent,prefix=".fd-restore-",delete=False) as out:
        tmp = Path(out.name)
        out.write(data)
    try:
        os.replace(tmp,path)
    finally:
        tmp.unlink(missing_ok=True)
    require(path.read_bytes()==data, "Couldn't restore "+path.name+".")


def recover_controls(kit):
    profile = kit/"profile"
    restored = saved_controls(profile)
    if restored is None:
        return
    keep_session_files(kit,"Recovered controls",[profile/name for name in ("FDJOY.BAK",*restored)])
    for name,value in restored.items():
        restore_file(profile/name,value)
    # The backup is also our retry marker. Retire it last.
    (profile/"FDJOY.BAK").unlink()
    log("REPAIR","Restored your joystick settings. Kept the originals in Recovered controls.")


def roland_config(data):
    # Match Config::variant in scenery/roland.h. The game changes exactly
    # one music line for the flight. Even the line endings must match.
    result, count = re.subn(rb"(?:\A|(?<=[\r\n]))-[mM][^\r\n]+", b"-mr", data)
    return result if count == 1 else None


def flight_settings(profile):
    # Plan the entire recovery before writing anything. Paths mapped to None
    # are temporary files to retire AFTER saving a copy outside the game.
    changes = {}
    def read(path):
        if not os.path.lexists(path):
            return None
        require(not path.is_symlink() and path.is_file() and path.stat().st_size <= 8192,
                "Unexpected settings file: "+str(path.relative_to(profile))+". Your files are unchanged.")
        return path.read_bytes()

    # The campaign files are authoritative. A Roland flight may have stopped
    # before Air.exe put the originals back. Only accept an exact match to
    # the saved file or its single-line Roland variant. Never guess a driver.
    campaign = {}
    for name in ("SC.CFG","SCTO1.CFG"):
        cfg = profile/name
        backup, pending = profile/(name+".fd-roland"), profile/(name+".fd-new")
        current, prior, temp = read(cfg), read(backup), read(pending)
        if prior is not None or temp is not None:
            original = prior if prior is not None else current
            expected = roland_config(original) if original else None
            # Power loss between the two renames can leave just backup + temp.
            require(expected is not None and temp in (None,expected) and
                    (current in (original,expected) or (current is None and temp == expected)),
                    "The saved sound settings don't match "+name+".\n"
                    "Keep the files in your profile. Your installation is unchanged.")
            if current != original:
                changes[cfg] = original
            if prior is not None:
                changes[backup] = None
            if temp is not None:
                changes[pending] = None
            current = original
        campaign[name] = current

    # Jump to Mission borrows the selected campaign's SC.CFG for one sortie.
    # The tagged practice folder is a generated copy. It can still be set to
    # Tactical Operations or Roland, even after a normal return to the menu.
    # Never copy practice settings back over the actual campaign.
    drill = profile/"DRILL12"
    if not drill.is_dir() or drill.is_symlink() or read(drill/"FD12.TAG") != b"Flight Deck practice":
        return changes
    for name,original in campaign.items():
        if not original:
            continue  # Let the kit handle a missing campaign file.
        cfg = drill/name
        current = read(cfg)
        for suffix in (".fd-roland",".fd-new"):
            sidecar = drill/(name+suffix)
            if read(sidecar) is not None:
                changes[sidecar] = None
        if current is not None and current != original:
            changes[cfg] = original
    return changes


def recover_settings(kit, changes):
    # Restore the settings first. Retire the matching backups only when
    # both campaigns and the practice folder have their original files.
    keep_session_files(kit,"Recovered settings",changes)
    for path,value in changes.items():
        if value is not None:
            restore_file(path,value)
    for path,value in changes.items():
        if value is None:
            restore_file(path,None)
    log("REPAIR","Restored flight settings. Kept the previous files in Recovered settings.")


def settle_flight(kit):
    # The installer works on a copy. During play we have the exclusive
    # launcher lock instead. Only inspect files owned by a Flight Deck session.
    profile = kit/"profile"
    require(not profile.is_symlink(), "Check the Flight Deck profile folder.")
    controls = (profile/"FDJOY.BAK").exists()
    settings = flight_settings(profile)
    # The menu creates this short-lived file exclusively for manual update
    # checks. A previous request must never be replayed on a fresh launch.
    slot = profile/"FDUPD.DAT"
    mailbox = (not slot.is_symlink() and slot.is_file() and slot.stat().st_size==141
               and re.match(rb"FDCHK162[-?*!]",slot.read_bytes()))
    if not (controls or settings or mailbox):
        return
    # Steam can stop the Python launcher before Proton finishes exiting.
    # Never restore the files underneath a surviving DOSBox or Air process.
    check_flight(kit)
    if controls:
        recover_controls(kit)
    if settings:
        recover_settings(kit,settings)
    if mailbox:
        slot.unlink()


def play_from_steam(kit):
    step('PLAY')
    context['dest']=kit
    # Linux releases the lock even on a hard stop. No stale lock file and
    # no background process. The second launch mustn't touch the first one.
    import fcntl
    lock = os.open(kit,os.O_RDONLY|os.O_DIRECTORY)
    try:
        try:
            fcntl.flock(lock,fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise ValueError("Flight Deck is already running. Close it before starting another flight.") from None
        settle_flight(kit)
        sys.path.insert(0,str(kit))
        import flight
        client = record(kit/".flight-deck.json").get("steam")
        if isinstance(client,str) and Path(client).is_absolute():
            flight.clients = lambda: iter([Path(client)])
        try:
            flight.main(["shortcut"])
        finally:
            # If only the game exited we can clean up now. If Steam also
            # killed the launcher the same cleanup runs at the next start.
            try:
                settle_flight(kit)
            except (OSError,ValueError) as exc:
                print("Flight Deck will retry recovery next time.",exc,file=sys.stderr)
    finally:
        os.close(lock)


def run_kit(folder, program, *args):
    # Keep paths with spaces as ONE argument. No user input goes through a shell.
    # -I ignores user site packages and PYTHONPATH, including modules in downloads.
    nothing_running()
    cmd = [sys.executable,"-I",program]+[str(a) for a in args]
    step = {"setup":"Prepare your private game files", "verify":"Verify the game files",
            "templates":"Install Steam Input layouts", "remove":"Remove the Steam shortcut and bindings"}
    with activity(step.get(args[0], "Add the Flight Deck shortcut and controls to Steam")):
        result = subprocess.run(cmd,cwd=folder,text=True,capture_output=True)
        if result.returncode:
            raise ValueError((result.stdout+"\n"+result.stderr).strip()[-1400:] or program+" failed.")
    # The standalone template helper tells players to restart Steam by
    # hand. This installer is already taking care of that, so keep its
    # directory report and skip the conflicting instruction.
    for line in result.stdout.strip().splitlines():
        if args[0]=="templates" and line.startswith("Restart Steam."):
            continue
        if program=="steam_setup.py" and line=="In Steam, open Library → Non-Steam and launch":
            break  # The web installer prints the guide once, after Steam restarts.
        print(line,flush=True)


def health(home, client, dest, user, summary=None):
    # Read only. Keep a short set of results for the window while the full
    # report goes to the terminal. No folder names need to fit in the window.
    def mark(ok, label, detail=""):
        status = "OK   " if ok else "Check   "
        if summary is not None:
            summary.append(status+label)
        return status+label+detail
    lines = [str(dest), client_kind(client)+"   "+str(client), "Account "+user]
    game = installed_game(client)
    lines.append(mark(game, "Original game", "   "+str(game) if game else " not found in Steam libraries"))
    protons = [p for lib in library_paths(client) for p in (lib/"steamapps/common").glob("Proton */proton")
               if p.is_file() and os.access(p,os.X_OK) and "hotfix" not in p.parent.name.lower()]
    lines.append(mark(protons, "Proton", "" if protons else "   Install Proton Experimental in Steam → Library → Tools"))
    lines.append(mark(integration_found(home,dest,client,user),"Flight Deck shortcut"))
    if (dest/"profile/FDJOY.BAK").exists():
        lines.append(mark(False, "Joystick settings", "   Close the game, then choose Repair or Update to restore them. Keep FDJOY.BAK."))
    layouts = list((dest/"Layouts").glob("SC_Flight_*.vdf"))
    target = client/"controller_base/templates"
    lines.append(mark(layouts and all((target/f.name).is_file() and
                 (target/f.name).read_bytes().replace(b"\r\n",b"\n")==f.read_bytes().replace(b"\r\n",b"\n")
                 for f in layouts),"Steam Input layouts", " (custom layouts may differ)"))
    result = subprocess.run([sys.executable,"-I","flight.py","verify"],cwd=dest,capture_output=True,text=True)
    lines.append(mark(result.returncode==0, "Private game files", "" if not result.returncode else
                      "\n"+(result.stdout+result.stderr).strip()[-420:]))
    return "\n".join(lines)


def check_folder(dest, home, client):
    # Never treat a Steam library, a user's home or their original game as a kit.
    # In particular, --folder must not turn this script into a general folder mover.
    protected = [home.resolve(),client.resolve(),records(home).resolve()]
    protected.extend(library_paths(client))
    game = installed_game(client)
    if game:
        protected.append(game)
    require(dest.is_absolute() and not dest.is_symlink() and
            not any(p == dest or dest in p.parents for p in protected)
            and client not in dest.parents and not (dest/"STRIKE.EXE").exists(),
            "Choose the separate SC-Deck folder, outside Steam and the original game.")
    require(not os.path.lexists(dest) or recognised(dest),
            "Unfamiliar folder at "+str(dest)+". Nothing changed. Choose the Flight Deck kit instead.")
    if dest.exists():
        # A link inside an old kit might point at a real save or an unrelated file.
        # Copying, overwriting or moving that link would be unsafe. Stop and explain.
        for p in dest.rglob("*"):
            require(not p.is_symlink() and (p.is_file() or p.is_dir()),"Unexpected link or special file. Check "+str(p))


def spare(dest, purpose):
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    path = dest.with_name(dest.name+"-"+purpose+"-"+stamp)
    require(not os.path.lexists(path),"Backup already exists at "+str(path))
    return path


# Every installer since 1.7.3 has put the date, time and six digits of
# microseconds after the original folder name. Only look at its siblings.
# Never crawl all of Home, run a backup's Python, or trust a name on its own.
def backup_stamp(dest, folder):
    match = re.fullmatch(re.escape(dest.name)+r"-(backup|removed)-([0-9]{8}-[0-9]{6}-[0-9]{6})",
                         folder.name)
    if match and recognised(folder) and all((folder/f).is_file() for f in ("flight.py","Setup.sh","DECK.COM")):
        return datetime.datetime.strptime(match[2],"%Y%m%d-%H%M%S-%f"), match[1]


def backup_candidates(dest):
    try:
        for folder in dest.parent.iterdir():
            try:
                stamp = backup_stamp(dest,folder)
                if stamp:
                    yield (folder, *stamp)
            except (ValueError, OSError):
                continue
    except OSError:
        return  # A non-readable parent must not block an ordinary update.


def repair_missing(staged, game):
    # The original setup deliberately refuses to overwrite unfamiliar data.
    # Replace missing stock files only. An altered file needs the owner's attention.
    # If a disc image or base game file is gone, build a clean *temporary* profile
    # from the original game, then copy only missing files into the working copy.
    profile = staged/"profile"
    if not profile.exists():
        return
    for name in ("DECK.COM","STICK.COM","ROUTE.COM","FLIGHT.BAT","DOSBOX/SDL.dll"):
        source = staged/("Steering/SDL.dll" if name.endswith(".dll") else name)
        target = profile/name
        if not target.exists() and source.is_file():
            target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(source,target)
    needed = ("STRIKE.EXE","CD.ISO","FLOPPY.ISO","BUILD.TXT","DOSBOX/dosbox.conf",
              "SCCD.EXE","JEMM.OVL","LILTRE.TRE","MENU.EXE","OPTTEST.EXE","TOPTTST1.EXE",
              "SC.CFG","SCTO1.CFG","DOSBOX/DOSBox.exe","DOSBOX/SDL_net.dll","OPTIONS.CFG")
    missing = [name for name in needed if not (profile/name).is_file()]
    if missing:
        log("REPAIR", "Restoring missing files from your game. "+", ".join(missing))
        require(game,"To restore "+missing[0]+", locate your original Strike Commander folder with --game.")
        old = staged.parent/"pilot"
        profile.rename(old)
        run_kit(staged,"flight.py","setup","--game",game,"--fresh")
        for name in missing:
            (old/name).parent.mkdir(exist_ok=True,parents=True)
            shutil.copyfile(profile/name,old/name)
        profile.rename(staged.parent/"clean")
        old.rename(profile)


def install_manager(staged):
    # The first download comes from the project site. Keep that same readable
    # Python source beside the kit, so next time the menu works with Wi-Fi off.
    # There is no scheduled job, background service or automatic update check.
    script = staged/"Manage Flight Deck.sh"
    source = staged/".flight-deck-manager.py"
    if "INSTALLER_SOURCE" in globals():
        source.write_bytes(INSTALLER_SOURCE.encode("utf-8"))
    else:
        # Updating from the offline menu unpacks a ZIP on top of our working
        # copy. Don't let the original 2.1.2 ZIP put its older menu back.
        # Any other release supplies its own manager, which takes precedence.
        if (source.is_file() and hashlib.sha256(source.read_bytes()).hexdigest()
                == "c503674d3d72b43c05f349559efef77fcc6187ac45cabbb76b6d4b17564913fa"):
            source.write_bytes(Path(__file__).read_bytes())
        return
    script.write_bytes('''#!/usr/bin/env bash
# Flight Deck maintenance, saved by the web installer. Works offline.
set -eu
cd -- "$(dirname -- "$0")"
exec python3 -I .flight-deck-manager.py --folder "$PWD" "$@"
'''.encode("utf-8"))
    script.chmod(0o755)


def bind_client(staged, client):
    # Both the stock ZIP and the previous web installer have a known launch
    # script. Repair can upgrade either without downloading the game again.
    # Leave custom scripts intact. The shortcut name, path and layouts are
    # unchanged. The local manager reads the selected client from the kit.
    launch = staged/"Flight Deck.sh"
    require(launch.is_file(),"Missing Flight Deck.sh. Choose Update to restore the kit.")
    original = launch.read_bytes().replace(b"\r\n",b"\n")
    if hashlib.sha256(original).hexdigest() in (
            "b9e99f3fb2c92387f13e0365911bbfe21e1d988ce5c8383fa33ace78eb896edf",
            "cfbae31dd8352c1fdc42a27306fa4b03f05ecfc5d5611f693f600d6e9257c78c"):
        launch.write_text('''#!/bin/bash
set -eu
cd -- "$(dirname -- "$0")"
exec python3 -I ./.flight-deck-manager.py --play
''',encoding="utf-8")
    launch.chmod(0o755)


def integrate(home, dest, client, user, choice):
    # Only the named account and client are passed to Steam setup. Its existing
    # writer keeps a backup, verifies changed files and rolls back partial writes.
    run_kit(dest,"steam_setup.py",choice,"--steam",client,"--user",user)


def roland_desktop(home, dest, remove=False):
    """The ZIP installer, upgrade and offline manager share this shortcut."""
    roland = desktop_entry(home,dest,remove,False)
    studio = desktop_entry(home,dest,remove,True)
    return "\n".join(note for note in (roland,studio) if note)


def desktop_entry(home,dest,remove,studio):
    title = "Flight Deck - "+("Asset Studio" if studio else "Roland setup")
    script = "Asset Studio.sh" if studio else "Roland setup.sh"
    helper = dest/("asset_studio.py" if studio else "roland_helper.py")
    needed = not remove and helper.is_file() and (dest/script).is_file() and (
        not studio or (dest/"Library/studio-icon.png").is_file())
    # Honour localised Desktop names. Don't write into Home if the user has
    # explicitly disabled the Desktop directory in their XDG settings.
    location = home/"Desktop"
    fallback = "Run "+script+" in "+str(dest)+"." if needed else ""
    try:
        if home == Path.home() and shutil.which("xdg-user-dir"):
            value = subprocess.run(["xdg-user-dir","DESKTOP"],capture_output=True,
                                   text=True,timeout=4)
            if not value.returncode and Path(value.stdout.strip()).is_absolute():
                location = Path(value.stdout.strip())
        if location.resolve() == home.resolve() or dest in location.resolve().parents or location.resolve()==dest:
            return fallback
        # Exec is a desktop-entry argument list. There is no shell. Double
        # percent signs and escape metacharacters at both parsing layers.
        if any(ord(c)<32 for c in str(helper)):
            return fallback
        quoted = "".join("\\"+c if c in '\\"$' or ord(c)==96 else c for c in str(helper))
        quoted = quoted.replace("\\","\\\\").replace("%","%%")
        terminal = "false" if shutil.which("kdialog") or shutil.which("zenity") else "true"
        comment = ("Browse aircraft, films, maps, music, controls and manuals" if studio else
                   "Copy your own MT-32 or CM-32L files into Flight Deck")
        icon = str(dest/"Library/studio-icon.png").replace("\\","\\\\") if studio else "audio-card"
        if studio:terminal="false"
        body = ("[Desktop Entry]\nType=Application\nName="+title+"\nComment="+comment+
                "\nIcon="+icon+"\nTerminal="+terminal+"\nExec=python3 -I \""+quoted+"\"\n").encode("utf-8")
        link = location/(title+".desktop")
        # Never overwrite another install's link or remove an edited file.
        if os.path.lexists(link):
            if link.is_symlink() or not link.is_file() or link.stat().st_size > 8192 or link.read_bytes().replace(b"Terminal=true\n",b"Terminal=false\n")!=body.replace(b"Terminal=true\n",b"Terminal=false\n"):
                return fallback
            if not needed:
                link.unlink()
                return ""
        elif needed:
            location.mkdir(parents=True,exist_ok=True)
            with link.open("xb") as out:
                out.write(body)
        else:
            return ""
        link.chmod(0o755)
        if studio:
            log("STUDIO",link,32)
            return "Open Flight Deck - Asset Studio on your desktop for the browser tools."
        log("ROLAND", link, 32)
        return "On your desktop, open Flight Deck - Roland setup\nto choose the folder with your ROM files."
    except (OSError, subprocess.SubprocessError, ValueError) as exc:
        log("DESKTOP", "Couldn't change the Roland shortcut. "+str(exc), 33)
        return fallback


def removable_kit(dest, home, client):
    # A repair may work on a partial folder. Permanent removal needs a
    # dedicated kit, never a loose collection of files in a shared location.
    check_folder(dest,home,client)
    require(dest==dest.resolve() and recognised(dest) and
            (dest.name=="SC-Deck" or (dest/".flight-deck.json").is_file()) and
            dest not in [home/n for n in ("Desktop","Downloads","Documents","Music","Videos","Pictures","Games")] and
            not dest.is_mount() and not any(p.is_dir() and p.is_mount() for p in dest.rglob("*")),
            "Can't safely delete this folder. Choose the backup option instead.")
    check_mounts(dest)
    return dest.stat()


def check_mounts(dest):
    # Linux bind mounts may have the same device number as their parent.
    mounts=Path("/proc/self/mountinfo")
    if mounts.exists():
        for line in mounts.read_text("utf-8",errors="surrogateescape").splitlines():
            point=Path(re.sub(r"\\([0-7]{3})",lambda m:chr(int(m[1],8)),line.split()[4]))
            require(point!=dest and dest not in point.parents, "Unmount drives inside the kit before deleting it.")


def kit_inventory(root):
    # Reading the CD images twice would slow down an SD card. Record the
    # original file identities and timestamps instead. Renaming the parent
    # folder leaves its contents alone. A new or edited file changes this list.
    files = {}
    def unreadable(error):
        raise error  # Never silently skip an unreadable directory of saves.
    for folder, dirs, names in os.walk(root, onerror=unreadable):
        for leaf in dirs+names:
            path = Path(folder)/leaf
            info = path.lstat()
            require(stat.S_ISREG(info.st_mode) or stat.S_ISDIR(info.st_mode),
                    "Unexpected link or special file. Check "+str(path))
            files[path.relative_to(root)] = (info.st_dev, info.st_ino, info.st_mode,
                                             info.st_size, info.st_mtime_ns, info.st_ctime_ns)
    return files


def is_pilot_file(name):
    # .fdname is the long name shown by the save generator. The two campaigns
    # use separate slots and also have temporary files for the current mission.
    return name.suffix.lower() in (".sav",".to1",".fdname",".rom") or name.name.upper() in (
        "GENSAVE.TMP","GENSAVE.TM1","TMPSAV.TMP","TMPSAV.TM1","MISN2OP.IFF","OP2MISN.IFF")


def check_pilot_files(old, new, inventory):
    # The game verifier checks the engine and discs. Also compare the pilot's
    # actual saves and imported ROMs before retiring the earlier installation.
    for name in inventory:
        if is_pilot_file(name):
            if (old/name).is_file():
                require((new/name).is_file() and not (new/name).is_symlink()
                        and (old/name).read_bytes() == (new/name).read_bytes(),
                        "Couldn't verify "+str(name)+". Your old installation is still in place.")


def inspect_backup(home, dest, folder, clients):
    # This runs again after confirmation. A symlink, mount or active Steam
    # entry makes the whole folder ineligible, including nested links.
    require(dest.resolve()==dest and recognised(dest) and folder.parent==dest.parent
            and folder.resolve()==folder and not folder.samefile(dest)
            and backup_stamp(dest,folder),
            "The installation or backup changed.")
    protected = [home, records(home), Path.cwd(), dest, *installs(home)]
    for client in clients:
        protected.extend(library_paths(client))
        game = installed_game(client)
        if game:
            protected.append(game)
        # Also catch a shortcut that someone added by hand in Steam.
        for db in (client/"userdata").glob("*/config/shortcuts.vdf"):
            require(os.fsencode(str(folder)+os.sep) not in db.read_bytes(), "Steam uses this folder.")
    require(not any(p==folder or folder in p.parents for p in protected)
            and not any(managed_by(home,folder)) and not (folder/"STRIKE.EXE").exists()
            and not folder.is_mount(), "This folder is in use or contains another installation.")
    check_mounts(folder)
    info = folder.lstat()
    require(stat.S_ISDIR(info.st_mode), "The backup folder changed.")
    files = kit_inventory(folder)
    require(all(item[0]==info.st_dev for item in files.values()), "Another drive is mounted here.")
    return info.st_dev, info.st_ino, files


def keep_from_backup(name):
    # Keep every pilot, even if today's copy has a slot with the same name.
    # Also rescue imported ROMs and personal projects and recordings. Never
    # merge these into the live profile or decide which pilot is newer.
    return is_pilot_file(name) or name.suffix.lower() in (".wav",".mp3",".mp4") or (
        name.suffix.lower()==".json" and name.as_posix() not in (
            ".flight-deck.json","Missions.json","Studio/stats.json"))


def space_label(size):
    if size >= 1024**3:
        return "%.2f GiB" % (size/1024**3)
    return "%.1f MiB" % (size/1024**2) if size>=1024**2 else "%d KiB" % ((size+1023)//1024)


def recover_files(dest, selected):
    # Use a fresh folder per run, with one subfolder per backup. A full
    # drive or interrupted copy mustn't leave partial files labelled as saves.
    with tempfile.TemporaryDirectory(prefix=".flight-deck-recovery-",dir=dest.parent) as work:
        stage = Path(work)/"saved"
        for folder,snap,_,_ in selected:
            for name,item in snap[2].items():
                if not stat.S_ISREG(item[2]) or not keep_from_backup(name):
                    continue
                if not stage.exists():
                    stage.mkdir(mode=0o700)
                target = stage/folder.name/name
                target.parent.mkdir(parents=True,exist_ok=True)
                with (folder/name).open("rb") as src, target.open("xb") as out:
                    shutil.copyfileobj(src,out)
                    out.flush()
                    os.fsync(out.fileno())
                require(filecmp.cmp(folder/name,target,shallow=False), "Save check failed. Backups kept.")
        if stage.exists():
            saved = spare(dest,"saved-files")
            stage.rename(saved)
            log("SAVES", saved, 32)
            return saved


def clean_backups(home, dest, specified=None):
    # No network, Steam shutdown, template writes or update required. This
    # should still work when there isn't room to stage another installation.
    clients = set(linux_clients(home))
    if specified:
        clients.add(specified.expanduser().resolve())
    rows = []
    for folder,date,kind in sorted(backup_candidates(dest), key=lambda item:item[1]):
        try:
            snap = inspect_backup(home,dest,folder,clients)
            size = sum(item[3] for name,item in snap[2].items()
                       if stat.S_ISREG(item[2]) and not keep_from_backup(name))
            label = date.strftime("%d %b %Y %H:%M:%S")+"   "+(
                "Uninstall" if kind=="removed" else "Backup")+"   "+space_label(size)
            log("FOUND", label+"   "+str(folder))
            rows.append((folder,snap,size,label))
        except (OSError,ValueError,RuntimeError) as exc:
            log("SKIP", str(folder)+"  /  "+str(exc),33)
    if not rows:
        message("No old copies were safe to remove. See the terminal for details.")
        return
    options = [("back","Go back without removing anything")]
    options += [(str(i),r[3]) for i,r in enumerate(rows)]
    if len(rows)>1:
        options.append(("all","All listed copies   ·   "+space_label(sum(r[2] for r in rows))))
    try:
        picked = choose("Old backups   /   Estimated space to recover\n"
                        "Pick one copy or all. Your current game stays put.", options)
        if picked in ("cancel","back"):
            return
        selected = rows if picked=="all" else [rows[int(picked)]]
        count = len(selected)
        total = space_label(sum(r[2] for r in selected))
        which = selected[0][3] if count==1 else "All "+str(count)+" listed copies   ·   "+total
        confirm("Remove permanently?\n"+which+"\n\n"
                "We’ll keep the old saves and ROMs separately.\n"
                "Other files in these backups will be removed.\n"
                "Your current game and saves stay put.", "Remove selected backups")
    except Cancelled:
        return

    # Verify all selections before touching anything. A new directory created
    # after the list was displayed is never part of an 'all' selection.
    def recheck(folder, snap):
        require(inspect_backup(home,dest,folder,clients)==snap,
                "A backup changed. Review the list again before removing it.")
    for folder,snap,_,_ in selected:
        recheck(folder,snap)
    saved = recover_files(dest,selected)
    # Leave the originals in place on a copy or verification failure. Remove
    # only inspected files, then empty directories. Don't sweep up new files.
    for folder,snap,_,_ in selected:
        recheck(folder,snap)
        for name,item in reversed(list(snap[2].items())):
            if stat.S_ISDIR(item[2]):
                (folder/name).rmdir()
            else:
                (folder/name).unlink()
        folder.rmdir()
        log("REMOVED", folder, 32)
    result = "Removed %d old %s. About %s freed." % (
        count, "copy" if count==1 else "copies", total)
    result += "\nYour current installation and saves are unchanged."
    if saved:
        result += "\nFiles kept from the old backups are in\n"+str(saved)
    message(result)
    return True


def disconnect(home, dest, client, user, uninstall):
    # No choice affects the Steam game, shared templates, Proton prefix or
    # earlier dated backups. A shortcut-only removal leaves the kit intact.
    others = set(managed_by(home,dest))-{user}
    require(not uninstall or not others,"Other Steam accounts still use this folder. Remove their shortcuts first.")
    require(user or uninstall,"There is no recorded Flight Deck shortcut here. Nothing changed.")
    backup = spare(dest,"removed") if uninstall else None
    delete = False
    if uninstall:
        option = choose("Uninstall Flight Deck\nWhat should happen to this kit and its saves?",
                        [("backup","Keep a dated backup (recommended)"),
                         ("delete","Delete this kit and its saves"),
                         ("cancel","Cancel")])
        if option == "delete":
            delete = True
            original = removable_kit(dest,home,client)
            confirm("Permanently delete everything in\n"+str(dest)+
                    "\n\nThis includes saves, missions, imported ROMs and any other files in this folder."
                    "\nNo new backup will be made. The Steam game and older backups stay put.",
                    "Delete kit and saves")
        elif option == "backup":
            log("BACKUP", "Proposed backup folder  /  "+str(backup), 33)
            confirm("Remove Flight Deck from Steam?\n\n"
                    "The kit and saves move to a dated backup.\n"
                    "This keeps the original game and uses the same space.\n"
                    "The backup path is in the terminal.", "Uninstall and keep backup")
        else:
            raise Cancelled()
    else:
        confirm("Remove the shortcut, bindings and artwork\nfor Steam account "+user+
                "?\n\nYour game, saves and Flight Deck folder stay put.", "Remove from Steam")
    if uninstall and (Path.cwd()==dest or dest in Path.cwd().parents):
        os.chdir(dest.parent)
    with pause_steam(home,client):
        if delete:
            require(os.path.samestat(original,removable_kit(dest,home,client)),
                    "The folder changed during setup. Try again.")
        if user:
            integrate(home,dest,client,user,"remove")
        if uninstall:
            nothing_running()
            require(not os.path.lexists(backup),"Another folder appeared during setup. Try again.")
            dest.rename(backup)
            roland_desktop(home,dest,remove=True)
            if delete:
                # Retire the verified folder first so no new launches can
                # re-open it. If removal fails, name the remaining folder.
                require(not backup.is_symlink() and os.path.samestat(original,backup.stat()),
                        "The folder changed. Check "+str(backup))
                try:
                    shutil.rmtree(backup)
                except OSError as exc:
                    raise ValueError("Uninstall incomplete. Check remaining files in "+str(backup)) from exc
                return "Uninstalled Flight Deck and deleted this kit without a backup. Your Steam game is unchanged."
    return ("Flight Deck is uninstalled. Your files and saves are in\n"+str(backup) if backup else
            "Removed the managed Steam entry. Your installation and saves are in\n"+str(dest))


def restore_menu(staged):
    # 2.1.3 protects unknown menu files. Its verifier predates this preview.
    # Replace only this exact preview menu, only inside the working copy.
    # Leave every other file for the regular 2.1.3 verifier to check.
    private = staged/"profile/DECK.COM"
    menu = staged/"DECK.COM"
    if private.is_file() and not private.is_symlink():
        if hashlib.sha256(private.read_bytes()).hexdigest()=="333982e94c052912aa5b014984327f977d7d2b16747352fb36017f9936aef02a":
            require(hashlib.sha256(menu.read_bytes()).hexdigest()=="011d7fabbe50a68f030f9e4cf1dc726e4a2555e02061b9154531d24aedc29d78",
                    "Unexpected 2.1.3 menu. Your installation is unchanged.")
            shutil.copyfile(menu,private)


def prepare(home, dest, client, user, action, mode, game):
    # Keep downloads separate from the existing copy. If DNS, TLS, GitHub or
    # the checksum fails, we haven't closed Steam or changed the player's kit.
    upgrading = dest.exists()
    offline = action=="repair"
    controls = upgrading and (dest/"profile/FDJOY.BAK").exists()
    settings = upgrading and flight_settings(dest/"profile")
    if controls or settings:
        # Catch a live flight or an unreadable backup before downloading a kit
        # or asking to shut Steam down. Repeat on the copy after Steam exits.
        check_flight(dest)
        if controls:
            saved_controls(dest/"profile")
            log("FOUND", "Joystick settings from a previous flight. Setup will restore them in the working copy.")
        if settings:
            log("FOUND", "Sound or practice settings from a previous flight. Setup will keep a copy before restoring them.")
    if offline:
        require(upgrading,"No previous installation to repair.")
        log("LOCAL", "Offline repair. Using your local files. No download or version check.")
    require(game or (dest/"profile").is_dir(),
            "Couldn't find Strike Commander. Run it once in Steam, mount its library, or use --game with the game folder.")
    require((client/"controller_base/templates").is_dir(),
            "Steam's controller templates folder is missing. Run Steam once and let it finish updating.")
    # Steam Flatpak can read its own data directory. Don't grant home-wide access
    # or silently change a user's sandbox permissions just to make setup work.
    if client_kind(client)!="Steam":
        permitted = default_folder(home,client).parent
        require(permitted in dest.parents, "This Steam client may not see "+str(dest)+". Use "+
                str(permitted/"SC-Deck")+" and keep your old profile backed up.")
    require(dest.parent.is_dir(),"Parent folder not found. Create "+str(dest.parent)+" first.")
    with tempfile.TemporaryDirectory(prefix=".flight-deck-",dir=dest.parent) as work:
        temp = Path(work)
        archive = temp/"flight.zip"
        if not offline:
            download(archive, action=="return")
        # Ask before closing Steam so the Deck controls still work. An update
        # always uses a staging folder, even when the player wants just one copy.
        single = False
        if upgrading:
            choice = choose("Keep a spare copy of Flight Deck?\nYour saves carry over either way.",
                            [("single","Keep one installation (save space)"),
                             ("backup","Keep a dated backup as well"),
                             ("cancel","Cancel")])
            if choice == "cancel":
                raise Cancelled()
            single = choice == "single"
        with pause_steam(home,client):
            nothing_running()
            # A sibling directory makes the final rename stay on one filesystem.
            # Work exclusively on copies until the private profile verifies.
            staged = temp/"SC-Deck"
            if upgrading:
                check_folder(dest,home,client)
                if single:
                    original = removable_kit(dest,home,client)
                inventory = kit_inventory(dest)
                with activity("Copy the current installation and saves to a working folder"):
                    shutil.copytree(dest,staged,symlinks=True)
                require(not any(p.is_symlink() for p in staged.rglob("*")), "The kit changed during setup.")
                settings = flight_settings(staged/"profile")
                controls = (staged/"profile/FDJOY.BAK").exists()
                if controls or settings:
                    check_flight(dest)
                if controls:
                    recover_controls(staged)
                if settings:
                    recover_settings(staged,settings)
            else:
                staged.mkdir()
            if offline:
                log("REPAIR", "Checking for missing game files and drivers.")
                repair_missing(staged,game)
            else:
                with activity("Check and unpack the downloaded files"):
                    unpack(archive,staged)
                if action=="return":
                    restore_menu(staged)
            for f in ("flight.py","steam_setup.py","shortcuts.py","Flight Deck.sh","Setup.sh","DECK.COM"):
                require((staged/f).is_file(),"Missing "+f+". Use Update to restore the kit from GitHub.")
            # Invoke the same steps as Setup.sh with explicit paths. The original
            # script can otherwise choose the first library or a different account.
            run_kit(staged,"flight.py","setup","--steam",client,*(["--game",game] if game else []))
            run_kit(staged,"flight.py","verify")
            bind_client(staged,client)
            if action!="return":
                install_manager(staged)
            log("LOCAL", "Saving the offline manager and your Steam settings.")
            (staged/".flight-deck.json").write_text(json.dumps({"steam":str(client),"mode":mode,
                                                             "user":user},indent=2)+"\n","utf-8")
            nothing_running()
            backup = spare(dest,"backup") if upgrading else None
            if upgrading:
                if controls or settings or (dest/"profile/FDJOY.BAK").exists():
                    check_flight(dest)
                check_pilot_files(dest,staged,inventory)
                require((not single or os.path.samestat(original, dest.stat())) and kit_inventory(dest)==inventory,
                        "Your installation changed during setup. Close the game and try again.")
            # A downgrade to an older kit cannot manage the Studio shortcut.
            # Let the installed writer retire its own two records first.
            if upgrading and (dest/"Library/studio-icon.png").is_file() and not (staged/"Library/studio-icon.png").is_file():
                users=set(managed_by(home,dest))
                require(not users-{user},"Other accounts use Asset Studio. Remove their shortcuts before going back.")
                if user in users:
                    integrate(home,dest,client,user,"remove")
            if backup:
                # Manage Flight Deck.sh starts inside the old kit. A client
                # started later must not inherit a deleted working directory.
                if Path.cwd()==dest or dest in Path.cwd().parents:
                    os.chdir(dest.parent)
                dest.rename(backup)
                log("ROLLBACK" if single else "BACKUP", backup, 32)
            try:
                require(not os.path.lexists(dest),"The target appeared during setup. Try again.")
                staged.rename(dest)
            except BaseException:
                if backup and not os.path.lexists(dest):
                    backup.rename(dest)
                raise
            # Integration must use the final path. On failure leave the verified
            # kit and backup in place, so Repair can finish without a download.
            try:
                run_kit(dest,"flight.py","templates","install","--steam",client)
                if mode!="manual":
                    integrate(home,dest,client,user,mode)
                    require(integration_found(home,dest,client,user),"Steam shortcut could not be verified.")
                    log("OK", "Verified the Flight Deck shortcut in Steam.", 32)
            except (ValueError,OSError) as exc:
                raise ValueError("The game files are ready. Steam setup needs attention.\n"+str(exc)+
                                 "\nRun Manage Flight Deck.sh and choose Repair.\n"+str(dest)+
                                 ("\nPrevious copy saved in "+str(backup) if backup else "")) from exc
            if single:
                # This path belongs to this transaction. Never scan for, reuse
                # or delete older backups. On a failed Steam check we never
                # reach this point, so the old folder stays available.
                try:
                    require(not backup.is_symlink() and os.path.samestat(original,backup.stat()),
                            "The previous folder changed.")
                    check_mounts(backup)
                    require(kit_inventory(backup)==inventory, "Files changed during setup.")
                    shutil.rmtree(backup)
                except (ValueError,OSError) as exc:
                    log("CHECK", str(exc)+" Check remaining files in "+str(backup), 33)
                    return "Flight Deck is ready. Check the previous folder at\n"+str(backup)
                backup = None
                log("SPACE", "Keeping one installation. Earlier backups were left alone.", 32)
    return "Offline menu and uninstall\n"+str(dest/"Manage Flight Deck.sh")+("\n\nPrevious copy\n"+str(backup) if backup else "")


def welcome(mode, desktop, studio):
    # One action first, then a gap before the optional extras. Put the
    # version in the window title and leave longer tips in Konsole.
    name = "Strike Commander - Flight Deck"
    lines = (["In Steam, add Flight Deck.sh",
              "as a non-Steam game and name it", name] if mode=="manual" else
             ["Steam → Library → Non-Steam",name,
              "The original shortcut skips the fixes."])
    lines.append("Leave forced compatibility off.")
    heading = "On your desktop" if ("On your desktop" in desktop and
               (not studio or "Asset Studio on your desktop" in desktop)) else "In your Flight Deck folder"
    if desktop:
        lines.extend(["",heading])
        if studio:
            lines.append("Asset Studio  ·  Films, music, maps and manuals")
        lines.append("Roland setup  ·  Import MT-32 or CM-32L ROMs")
    return "\n".join(lines), (name,heading)


def launch_instructions(mode):
    # Keep the shortcut name and the reason to use it together in both
    # Konsole and the last window. Files-only setup hasn't added a shortcut.
    if mode=="manual":
        start = ("In Steam, add Flight Deck.sh as a non-Steam game.\n"
                 "Name it Strike Commander - Flight Deck and launch it.")
    else:
        start = ("In Steam, open Library → Non-Steam and launch\n"
                 "Strike Commander - Flight Deck")
    return (start+"\nLeave forced compatibility off for this shortcut.\n\n"
            "The regular Strike Commander entry runs the original\n"
            "game without the Flight Deck fixes.")


# ------- Start here if you want to follow the normal user journey -------
def install(home, argv=()):
    parser = argparse.ArgumentParser(description="Install or maintain Strike Commander Flight Deck.")
    parser.add_argument("--folder",type=Path,help="Existing SC-Deck folder or a new install location")
    parser.add_argument("--steam",type=Path,help="Steam client directory containing userdata")
    parser.add_argument("--game",type=Path,help="Folder containing the original STRIKE.EXE")
    parser.add_argument("--user",help="Steam userdata account number")
    args = parser.parse_args(argv)
    intro()
    log("SCAN", "Looking for Flight Deck on this computer.")
    # No web requests until the user actually picks Install or Update.
    found = installs(home) if not args.folder else []
    dest = args.folder.expanduser().absolute() if args.folder else (
        select(found,"Which Flight Deck folder do you want to manage?") if found else None)
    if dest:
        require(not dest.is_symlink(),"Choose the real SC-Deck directory rather than a link.")
        dest = dest.resolve()
    # Show the local menu first. Even a missing SD card or Steam client
    # should never leave someone wondering whether an earlier install exists.
    client = None
    if not dest:
        log("SCAN", "Looking for Steam and your game libraries.")
        client = select_client(home,None,args.steam)
        dest = default_folder(home,client)
    if dest.exists():
        require(recognised(dest),"Unfamiliar SC-Deck folder at "+str(dest)+". No files changed.")
    context["dest"]=dest
    version = installed_version(dest) if dest.exists() else None
    if version is not None:
        log("LOCAL", "Installed on this device   Flight Deck"+version+"  /  "+str(dest), 32)
    while True:
        action = action_for(version,dest) if version is not None else "install"
        if action=="exit":
            log("EXIT", "Closed the menu. No changes made.")
            return
        if action=="backups":
            if clean_backups(home,dest,args.steam):
                return
            continue
        if action=="tools":
            tools_menu(home, first=False)
            return
        if action=="exports":
            offer_exports(dest, manual=True)
            return
        if action=="update":
            log("TASK", "Install Flight Deck 2.1.4 Preview 1 over"+version+".", 33)
        elif action=="return":
            log("TASK", "Return to Flight Deck 2.1.3. Keep your pilot and ROMs.", 33)
        else:
            log("TASK", action.capitalize()+" Flight Deck", 33)
        if client is None:
            client = select_client(home,dest,args.steam)
        log("STEAM", client_kind(client)+"  /  "+str(client))
        log("FOLDER", dest)
        check_folder(dest,home,client)
        removing = action in ("remove","uninstall")
        user = select_user(home,client,dest,args.user,removing)
        if user:
            log("USER", "Steam account "+user)
        if action=="check":
            summary = []
            with activity("Inspect the game, Proton, controls and Steam shortcut"):
                report = health(home,client,dest,user,summary)
            message(report, False, "\n".join(summary)+"\n\nFull report in the terminal.")
            continue
        if removing:
            message(disconnect(home,dest,client,user,action=="uninstall"))
            return
        context["client"]=client
        game = args.game.expanduser().resolve() if args.game else installed_game(client)
        log("GAME", game or "Original folder not found. Checking for a private game copy.")
        saved = record(records(home)/user/"installed.json")
        old = record(dest/".flight-deck.json")
        # Two different Steam clients can use the same account number. Never
        # remove or overwrite a recorded link belonging to another installation.
        if saved and saved.get("shortcut"):
            require(user in set(managed_by(home,dest)),
                    "A Steam shortcut already points to another Flight Deck folder. Manage that folder first.")
        # Put the existing mapping first in the list. A repair should not
        # quietly change someone's Keyboard setup to Joystick.
        mode = "digital" if "Keyboard" in saved.get("template","") or (
            not saved and old.get("mode")=="digital") else "analogue"
        layouts = {"analogue":"Joystick   ·   proportional steering", "digital":"Keyboard   ·   arrow keys"}
        order = [mode]+[k for k in layouts if k!=mode]
        options = [(k,layouts[k]) for k in order]
        if not saved:
            options.append(("manual","Files only   ·   no Steam shortcut"))
        options.append(("cancel","Cancel"))
        mode = choose(action.capitalize()+" Flight Deck   /   Choose controls\n"+
                      client_kind(client)+"   ·   Account "+user,options)
        if mode=="cancel":
            raise Cancelled()
        context["mode"]=mode
        log("INPUT", dict(options)[mode])
        try:
            result = prepare(home,dest,client,user,action,mode,game)
        except DownloadError as exc:
            if not dest.exists():
                raise
            message(str(exc)+"\nYour old installation is still in place. Choose Repair for offline setup.",True)
            show_report(exc)
            continue
        current = installed_version(dest)
        ready = "Flight Deck"+current+" is ready."
        if action=="update" and version and current and current!=version:
            ready = "Updated Flight Deck from"+version+" to"+current+"."
        elif action=="repair":
            ready = "Repaired Flight Deck"+current+"."
        log("READY", ready, 32)
        # Choose after Steam restarts, so the Deck controls work. Repair
        # stays offline. The optional extra cannot undo a successful setup.
        if action!="repair":
            offer_exports(dest)
        desktop = roland_desktop(home,dest)
        guide = launch_instructions(mode)
        studio = (dest/"Library/studio-icon.png").is_file()
        summary, emphasis = welcome(mode,desktop,studio)
        details = [result,ink(guide,33)]
        if studio:
            details.append("Add Asset Studio.sh to Steam for the browser tools." if mode=="manual" else
                           "Open Strike Commander - Asset Studio for films, music, maps and manuals.")
        if desktop:
            details.append(desktop)
            details.append("We reckon the music sounds heaps better on a Roland.\n"
                           "Import your ZIP or ROMs with Roland setup, then choose\n"
                           "MT-32 or CM-32L under Music before you fly.")
        message("\n\n".join(details),False,summary,"Flight Deck"+current+"  ·  Ready to fly",emphasis)
        return


# BEGIN FLIGHT DECK DIAGNOSTICS
# Generated by tools/fixer.py from support/.
"""Read-only, allowlisted facts. Neither a terminal transcript nor a crash dump."""
import base64
import datetime as dt
import os
import platform
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import traceback

TRIAL = "The Fixer Upper 2.1.4 Preview 1"
ISSUE = "https://github.com/CoderBananna/strike-commander-flight-deck/issues/new"
events = []
context = {}
REPORT_TEMPLATE = ""  # set by packaged installer or Rumble Lab


def sample(path, default=""):
    try:
        with open(path, "rb") as stream:
            return stream.read(512).decode("ascii", "ignore").strip()
    except (OSError, ValueError):
        return default


def number(path, base=16):
    try:
        return int(sample(path), base) & 65535
    except ValueError:
        return 0


def bit(path, index):
    try:
        chunks = sample(path).split()
        word = 64 if sys.maxsize > 2**32 else 32
        return bool(int(chunks[-1-index//word],16) & (1 << (index % word)))
    except (IndexError, ValueError):
        return False


def gamepads():
    # Xbox virtual pads and the built-in pad may both be present. Never
    # read button states or input streams here. Only query capabilities.
    result = []
    for p in sorted(Path("/sys/class/input").glob("event[0-9]*")):
        if not re.fullmatch("event[0-9]+", p.name):
            continue
        dev = p/"device"
        cap = dev/"capabilities"
        if not any(bit(cap/"key", n) for n in (0x120, 0x130, 0x131, 0x133, 0x134,0x220,0x2c0)):
            continue
        path = Path("/dev/input")/p.name
        try:
            # Session identity only. A new controller can reuse an event
            # number, even with the same VID and PID as the old one.
            identity=(path.stat().st_ino,p.resolve().name,dev.resolve().name)
        except OSError:
            continue
        result.append(dict(node=path, vid=number(dev/"id/vendor"), pid=number(dev/"id/product"),
                           identity=identity, read=os.access(path,os.R_OK),
                           bus={3:"USB",5:"Bluetooth",6:"virtual"}.get(number(dev/"id/bustype"),"other"),
                           write=os.access(path, os.W_OK | os.R_OK), rumble=bit(cap/"ff",80),
                           sticks=bit(cap/"abs",0) and bit(cap/"abs",1), hat=bit(cap/"abs",16)))
    return result


def model():
    return {"Jupiter":"LCD", "Galileo":"OLED"}.get(sample("/sys/class/dmi/id/product_name"),"unknown")


def free_space(home):
    try:
        gb = shutil.disk_usage(home).free/2**30
        return next((s for n,s in [(0.5,"<512MiB"),(2,"<2GiB"),(10,"<10GiB")] if gb<n),"10+GiB")
    except OSError:
        return "?"


def describe(home=None):
    home = home or Path.home()
    kernel = re.match(r"\d+(\.\d+){0,2}", platform.release())
    dist = re.search(r'(?m)^ID="?([a-z0-9_-]{1,24})"?$',sample("/etc/os-release"))
    system = dist[1] if dist and dist[1] in ("steamos","pop","bazzite","cachyos","arch","fedora","ubuntu","debian","linuxmint") else "Linux"
    steam = any(sample(f)=="steam" for f in Path("/proc").glob("[0-9]*/comm"))
    roots = [home/".local/share/Steam",home/".steam/steam",home/".var/app/com.valvesoftware.Steam/data/Steam"]
    def yes(b):
        return "yes" if b else "no"
    def app(name):
        return bool(shutil.which(name))
    lines = ["%s %s %dbit  Python %d.%d  Deck %s" % (system,kernel[0] if kernel else "?",64 if sys.maxsize>2**32 else 32,*sys.version_info[:2],model()),
             "Steam running %s, native %s, Flatpak %s, Steam launch %s" % tuple(map(yes,
             [steam,any(p.is_dir() for p in roots[:2]),roots[2].is_dir(),bool(os.getenv("SteamAppId") or os.getenv("SteamGameId"))]))]
    nodes = [p for p in Path("/sys/class/hidraw").glob("hidraw*")
             if "hid_id=0003:000028de:00001205" in sample(p/"device/uevent").lower().splitlines()]
    lines.append("Deck HID %d, read/write %d, hid_steam %s" % (len(nodes),sum(os.access("/dev/"+n.name,os.R_OK|os.W_OK) for n in nodes),yes(Path("/sys/module/hid_steam").exists())))
    pads = gamepads()
    lines.append("Gamepads %d" % len(pads))
    for p in pads[:6]:
        lines.append("%s %04x:%04x %s FF%d RW%d XY%d hat%d" % (p["node"].name,p["vid"],p["pid"],p["bus"],p["rumble"],p["write"],p["sticks"],p["hat"]))
    dest = context.get("dest", home/"SC-Deck")
    profile = dest/"profile"
    lines.append("Home free %s, kit %s, profile %s" % (free_space(home),yes((dest/"flight.py").is_file()),yes(profile.is_dir())))
    if (dest/"flight.py").is_file() and not (dest/"flight.py").is_symlink():
        with (dest/"flight.py").open("rb") as stream:
            version=re.search(r'(?m)^VERSION\s*=\s*"(\d{1,3}\.\d{1,3}\.\d{1,3})"',stream.read(65536).decode("utf8","ignore"))
        lines.append("Kit %s, layouts %d, pending controls %s" % (version[1] if version else "?",len(list((dest/"Layouts").glob("SC_Flight_*.vdf"))),yes((profile/"FDJOY.BAK").is_file())))
    if "linux_clients" in globals():
        clients=list(linux_clients(home))
        client=context.get("client") or (clients[0] if len(clients)==1 else None)
        lines.append("Steam folders %d" % len(clients))
        if client:
            libs=list(library_paths(client))
            protons=[p for lib in libs for p in (lib/"steamapps/common").glob("Proton */proton") if p.is_file()]
            lines.append("Libraries %d, game %s, Proton %d runnable %d" % (len(libs),yes(installed_game(client)),len(protons),sum(os.access(p,os.X_OK) for p in protons)))
            lines.append("Shortcut %s, templates %d" % (yes(integration_found(home,dest,client)),len(list((client/"controller_base/templates").glob("SC_Flight_*.vdf")))))
    for name,sig in (("FDLOOK.DAT",(b"FDG",)),("FDHINT.DAT",(b"FCM",b"FCL"))):
        try:
            if not (profile/name).is_file() or (profile/name).is_symlink():
                continue
            with (profile/name).open("rb") as stream:
                data = stream.read(5)
            if len(data)==4 and data[:3] in sig:
                lines.append("%s %02x" % (name,data[3]) + (((" Strong"," Standard"," Deck pads"," Auto")[data[3]>>2 & 3]) if name=="FDLOOK.DAT" else ""))
        except OSError:
            pass
    return lines


def step(label):
    if label in ("SCAN","LOCAL","FOUND","SELECT","TASK","STEAM","FOLDER","USER","GAME","INPUT","LATEST","ZIP","BUSY","OK","REPAIR","CHECK","BACKUP","WARN","ERROR","LAB","MEDIA","PLAY"):
        events.append(label)
        del events[:-12]


def failure(exc):
    # Values such as exception messages, URLs and filenames often include
    # private details. Map them to known causes and include the source line.
    lines = []
    for _ in range(4):
        if exc is None:
            break
        frames = traceback.extract_tb(exc.__traceback__)
        point = next((f for f in reversed(frames) if f.filename in ("Flight Deck setup",globals().get("__file__")) or Path(f.filename).name in ("lab.py","diagnostics.py","deck_pads.py")),None)
        kind = type(exc).__name__
        kind = kind if re.fullmatch(r"[A-Za-z]{1,36}",kind) else "Failure"
        code = getattr(exc,"code",None) or getattr(exc,"errno",None)
        hint = next((tag for keyword,tag in (("dns","DNS"),("resolve","DNS"),("name resolution","DNS"),("certificate","TLS"),
            ("checksum","hash"),("sha-256","hash"),("space","disk"),("permission","access"),("controller","input"),
            ("joystick","input"),("game","game"),("steam","steam"),("timeout","timeout"),("timed out","timeout"),
            ("download","download"),("zip","archive"),("shortcut","shortcut")) if keyword in str(exc).lower()),"")
        lines.append("%s%s %s%s" % (kind, " %d"%code if type(code) is int else "",hint,
            " L%d"%point.lineno if point else ""))
        exc = exc.__cause__ or getattr(exc,"reason",None) or exc.__context__
        if not isinstance(exc, BaseException):
            break
    return " > ".join(lines)


def report(component, error=None, details=()):
    lines = [TRIAL+" / "+component,dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")]
    if error:
        lines.append("Error "+failure(error))
    if events:
        lines.append("Steps "+" ".join(events))
    lines.extend(details)
    try:
        lines.extend(describe())
        if component!="Rumble Lab":
            lines.append("Tools "+", ".join(k for k in ("kdialog","zenity","xdg-open","steam","flatpak","ffmpeg") if shutil.which(k)))
            lines.append("Session "+("Wayland" if os.getenv("WAYLAND_DISPLAY") else "X11" if os.getenv("DISPLAY") else "console"))
            if context.get("mode") in ("digital","analog","analogue"):
                lines.append("Controls "+context["mode"])
    except Exception:
        lines.append("Some system checks unavailable")
    return "\n".join(lines).encode("ascii","replace").decode("ascii")


def save_report(text, name="diagnostic"):
    folder = Path.home()/".local/state/strike-commander-flight-deck"
    folder.mkdir(mode=0o700,parents=True,exist_ok=True)
    doc = REPORT_TEMPLATE.replace("__REPORT__",base64.b64encode(text.encode("ascii")).decode("ascii"))
    for suffix,body in ((".txt",text),(".html",doc)):
        path = folder/(name+suffix)
        with tempfile.NamedTemporaryFile(dir=folder,delete=False) as f:
            f.write(body.encode("utf8"))
        os.replace(f.name,path)
    return path


def show_report(error=None):
    text = report("Launch" if "--play" in sys.argv else "Linux setup",error)
    print("\n"+text+"\n\n"+ISSUE, flush=True)
    try:
        path=save_report(text,"last-error" if error else "system")
        print("Read, copy or photograph your report at",path, flush=True)
        if error and choose("Your report is saved on this device.", [("read","Open report and QR code"),("exit","Close")])!="read":
            return
        subprocess.Popen(["xdg-open",path.as_uri()],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    except Exception:
        print("You can also copy the report from this terminal.",flush=True)

# Embedded offline HTML and Kazuhiko Arase's MIT QR library. No Python is loaded from this data.
import zlib
REPORT_TEMPLATE=zlib.decompress(base64.b64decode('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')).decode('utf8')
# The controller lab is a separate, optional download. Opening this
# menu never contacts GitHub, closes Steam or changes a pilot profile.
LAB_NAME = "Flight-Deck-Rumble-Lab.zip"
LAB_URL = DOWNLOADS + "v2.1.4-preview.1/" + LAB_NAME
LAB_HASH = "e859169197baca256dd6e53b50b6c5c4cba51cd5dad7f3a09904bee6556c531d"
LAB_FILES = {
    "report.html": "ed9963ead39a6537dfe86dcd82e5e107be4d2dde2ca49eea45e6f41b151ff2af",
    "lab.html": "65b38b9bef5cb25ac93f9f981995e79dee099198094e438a3b82ffa24ead51b8",
    "lab.py": "2162ac5956cca043c8641cdee890340a6038815ae8c716806e5304d5abbb07d3",
    "diagnostics.py": "8c40e6d77ca421f4db138abf226d06d055f18b87683b41f7b462d9419ac45502",
    "LICENSE-qrcode.txt": "3a850fa5f08101db6f40676c2786e10bd2cd5fff7b12ffdf1e0c434d4e49d90c",
    "pulses.csv": "ddbb98a22324147ac5560cd4c58393720ffdf9d16783d4392b5619f04784298e",
    "deck_pads.py": "9b58192afa0be608dac80e64404da2a575156632aaeb85ce9d06d112cfa1d7de"
}


def lab_link(home,folder,remove):
    desktop=home/"Desktop"
    if shutil.which("xdg-user-dir"):
        location=subprocess.run(["xdg-user-dir","DESKTOP"],capture_output=True,text=True,timeout=4)
        if location.returncode==0 and Path(location.stdout.strip()).is_absolute():
            desktop=Path(location.stdout.strip())
    if not desktop.is_dir() or desktop.resolve()==home.resolve():
        return
    path=str(folder/"lab.py")
    if any(ord(c)<32 for c in path):
        return
    arg="".join("\\"+c if c in '\\"$' or ord(c)==96 else c for c in path)
    arg=arg.replace("\\","\\\\").replace("%","%%")
    body=('[Desktop Entry]\nType=Application\nName=Flight Deck - Rumble Lab 2.1.3\n'
          'Icon=input-gaming\nTerminal=true\nExec=python3 -I -B "'+arg+'"\n').encode("utf8")
    link=desktop/"Flight Deck - Rumble Lab 2.1.3.desktop"
    if os.path.lexists(link):
        if not link.is_symlink() and link.is_file() and link.stat().st_size==len(body) and link.read_bytes()==body and remove:
            link.unlink()
    elif not remove:
        with link.open("xb") as f:
            f.write(body)
        link.chmod(0o755)


def tools_menu(home, first=True):
    folder=home/".local/share/strike-commander-flight-deck/rumble-lab-2.1.3"
    require(not folder.is_symlink(),"Please check your Rumble Lab folder.")
    installed=folder.is_dir()
    options=[("lab","Open Rumble Lab" if installed else "Download and try Rumble Lab"),
             ("report","Read system report or show QR code")]
    if first:
        options.insert(0,("manage","Install Flight Deck"))
    if installed:
        options.append(("remove","Remove Rumble Lab"))
    options.append(("exit","Exit"))
    choice=choose("Flight Deck   /   Setup and controller tests\nRumble Lab works without a game installation.",options)
    if choice=="report":
        show_report()
    if choice=="manage":
        return True
    if choice not in ("lab","remove"):
        return False
    log("LAB","Checking Rumble Lab")
    if installed:
        # Refuse local edits and symlinks. Never delete unknown files.
        require(set(p.name for p in folder.iterdir())==set(LAB_FILES) and
                all(p.is_file() and not p.is_symlink() and p.stat().st_size<1024*1024 and
                hashlib.sha256(p.read_bytes()).hexdigest()==LAB_FILES[p.name] for p in folder.iterdir()),
                "Rumble Lab files have changed. Check "+str(folder)+" before continuing.")
        if choice=="remove":
            lab_link(home,folder,True)
            for name in LAB_FILES:
                (folder/name).unlink()
            folder.rmdir()
            message("Removed Rumble Lab. Your reports and game are still there.")
            return False
    else:
        # Only this menu option fetches the small, pinned diagnostic ZIP.
        folder.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=folder.parent) as tmp:
            archive=Path(tmp)/LAB_NAME
            log("LAB","Downloading "+LAB_NAME)
            with get(LAB_URL) as stream:
                data=stream.read(1024*1024)
            require(hashlib.sha256(data).hexdigest()==LAB_HASH,"Rumble Lab checksum failed. Try the command again.")
            archive.write_bytes(data)
            stage=Path(tmp)/"lab"
            stage.mkdir(mode=0o700)
            with zipfile.ZipFile(archive) as package:
                for name,expected in LAB_FILES.items():
                    data=package.read(name)
                    require(hashlib.sha256(data).hexdigest()==expected,"File checksum failed.")
                    (stage/name).write_bytes(data)
            stage.rename(folder)
        log("OK","Verified Rumble Lab. Choose Finish in the browser when you're done.")
    try:
        lab_link(home,folder,False)
    except (OSError,subprocess.TimeoutExpired):
        log("WARN","Couldn’t add a desktop shortcut. Run the same command to reopen the lab.")
    result=subprocess.run([sys.executable,"-I","-B",str(folder/"lab.py")])
    require(result.returncode==0,"Rumble Lab stopped. Check the terminal for details.")
    return False

# END FLIGHT DECK DIAGNOSTICS

if __name__ == "__main__":
    try:
        require(sys.version_info >= (3,8),"Flight Deck needs Python 3.8 or newer.")
        require(os.geteuid()!=0,"Run in a terminal as your regular user, without sudo.")
        if sys.argv[1:]==["--play"] and "__file__" in globals():
            play_from_steam(Path(__file__).resolve().parent)
        elif sys.argv[1:]==["--roland-desktop"]:
            note = roland_desktop(Path.home(),Path(__file__).resolve().parent)
            if note:
                message(note+"\n\nWe reckon the music sounds heaps better on a Roland.\n"
                        "Use your own ZIP or ROMs, then choose MT-32 or CM-32L\nunder Music before you fly.")
        else:
            # Keep Update first for existing players. On a new machine,
            # testers can try the lab before we even look for Steam.
            if sys.argv[1:] or installs(Path.home()) or tools_menu(Path.home()):
                install(Path.home(),sys.argv[1:])
    except Cancelled as reason:
        log("CANCEL", str(reason) or "Cancelled.", 33)
    except Exception as error:
        title = "Flight Deck couldn't start." if sys.argv[1:]==["--play"] else "Flight Deck setup stopped."
        message(title+"\n"+str(error), True)
        show_report(error)
        sys.exit(1)
FLIGHT_DECK_PYTHON
)
install_flight_deck "$@"
