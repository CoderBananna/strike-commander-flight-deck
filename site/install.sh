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
#   Update       Ask GitHub for the latest stable kit and check the download.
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
API = "https://api.github.com/repos/" + REPO + "/releases/latest"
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


def download(path):
    # Retry transient failures only. Start a partial ZIP from scratch rather
    # than joining two transfers. Don't retry a bad checksum or TLS certificate.
    for attempt in range(3):
        try:
            transfer(path)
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


def transfer(path):
    # Ask GitHub which release is marked latest. Ignore drafts and previews.
    # Check the name, byte count and SHA-256 supplied for that release asset.
    # This detects corruption, not a compromise of the GitHub account itself.
    with activity("Ask GitHub for the latest stable release"), get(API) as reply:
        release = json.loads(reply.read(1048576))
    tag = release.get("tag_name", "")
    require(release.get("draft") is False and release.get("prerelease") is False
            and re.fullmatch(r"v\d+\.\d+\.\d+", tag), "No stable release found.")
    name = "Flight-Deck-" + tag[1:] + "-Steam-Deck.zip"
    matches = [a for a in release["assets"] if a["name"] == name and a["state"] == "uploaded"]
    require(len(matches) == 1, "Steam Deck package missing. Try again later.")
    asset = matches[0]
    size = asset["size"]
    require(0 < size <= LIMIT, "Unexpected download size.")
    digest = asset.get("digest") or ""
    require(re.fullmatch(r"sha256:[a-f0-9]{64}", digest), "No SHA-256 digest published.")
    log("LATEST", "Flight Deck "+tag+"  /  SteamOS + Linux", 33)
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
    options = [("update","Update from GitHub (latest release)"),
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
            download(archive)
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
            for f in ("flight.py","steam_setup.py","shortcuts.py","Flight Deck.sh","Setup.sh","DECK.COM"):
                require((staged/f).is_file(),"Missing "+f+". Use Update to restore the kit from GitHub.")
            # Invoke the same steps as Setup.sh with explicit paths. The original
            # script can otherwise choose the first library or a different account.
            run_kit(staged,"flight.py","setup","--steam",client,*(["--game",game] if game else []))
            run_kit(staged,"flight.py","verify")
            bind_client(staged,client)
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
            log("TASK", "Update Flight Deck"+version+" to the latest release from GitHub.", 33)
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

TRIAL = "The Fixer Upper 2.1.3"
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
LAB_URL = DOWNLOADS + "v2.1.3/" + LAB_NAME
LAB_HASH = "125019c1f688ccb0255e4a7605ab8c7f94403a56a95a68621e728458d1ee834f"
LAB_FILES = {
    "report.html": "ef9e3f9d1ba824c96b8125119545cf9dc488b9b27ed158fc1178a53800feedf1",
    "lab.html": "c432c37b37a02569ddab7762855f075c7321e889b5b4ce36e8e9b5c09347c633",
    "lab.py": "2162ac5956cca043c8641cdee890340a6038815ae8c716806e5304d5abbb07d3",
    "diagnostics.py": "ddf026bb4e37ed1552100508143fa238d6fa79860419f5164834f6a7973618de",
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
