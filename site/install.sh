#!/usr/bin/env bash
# STRIKE COMMANDER FLIGHT DECK   /   Steam Deck and Linux desktop installer
#
# Read this first. The main menu is in install() near the bottom.
# This is a single file so you can save it, read it and run it with bash.
# It does NOT need sudo, install packages, change DNS, or open a firewall.
#
#   Check        Inspect the local game, Proton, controller files and shortcut.
#   Repair       Re-run setup with the files already on disk. No internet needed.
#   Update       Ask GitHub for the latest stable kit and check the download.
#   Remove       Disconnect the managed Steam shortcut. Keep the kit and saves.
#   Uninstall    Disconnect it and move the whole kit to a dated backup folder.
#
# Install, Repair and Update use the game's own files to build a private copy.
# They can install templates under Steam/controller_base/templates, then ask the
# kit to edit the selected account's shortcuts, controller settings and artwork.
# The original Strike Commander game and shared controller templates stay put
# when you remove the shortcut. No game files, saves or account IDs get uploaded.
# The only network requests here are for release information and the release ZIP.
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
    echo 'Flight Deck needs Python 3.8 or newer.' >&2
    exit 1
  fi
  python3 -I -c 'import sys; INSTALLER_SOURCE=sys.stdin.read(); exec(compile(INSTALLER_SOURCE,"Flight Deck setup","exec"))' "$@" <<'FLIGHT_DECK_PYTHON'
import argparse
from contextlib import contextmanager
import datetime
import time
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
            print(problem,"Retrying…",flush=True)
            # This path is inside this run's private temporary directory.
            path.unlink(missing_ok=True)
            time.sleep(2**attempt)
    raise DownloadError(problem)


def transfer(path):
    # Ask GitHub which release is marked latest. Ignore drafts and previews.
    # Check the name, byte count and SHA-256 supplied for that release asset.
    # This detects corruption, not a compromise of the GitHub account itself.
    with get(API) as reply:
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
    print("Downloading", name, flush=True)
    # Stream at most 256 KiB at a time so the whole ZIP needn't sit in RAM.
    # Exclusive creation (xb) refuses to overwrite anything already there.
    checksum = hashlib.sha256()
    with get(DOWNLOADS + tag + "/" + name) as source, path.open("xb") as stream:
        while True:
            block = source.read(262144)
            if not block:
                break
            require(stream.tell() + len(block) <= size, "Oversized download.")
            checksum.update(block)
            stream.write(block)
    require(path.stat().st_size == size and digest == "sha256:" + checksum.hexdigest(),
            "Incomplete download or SHA-256 mismatch. Nothing installed.")
    print("Verified SHA-256 for", tag, flush=True)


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


def message(body, error=False):
    print(body, file=sys.stderr if error else sys.stdout, flush=True)
    app = gui()
    if app == "kdialog":
        subprocess.run([app, "--title", "Flight Deck", "--error" if error else "--msgbox", body])
    elif app:
        subprocess.run([app, "--title=Flight Deck", "--error" if error else "--info",
                        "--no-markup", "--width=500", "--text", body])


def choose(question, options):
    app = gui()
    if app:
        args = ([app, "--title", "Flight Deck", "--menu", question] if app == "kdialog" else
                [app, "--list", "--title=Flight Deck", "--text", html.escape(question),
                 "--width=640", "--height=400", "--column=ID", "--column=Choose an option",
                 "--hide-column=1", "--print-column=1"])
        answer = subprocess.run(args + [s for pair in options for s in pair],
                                capture_output=True, text=True)
        if answer.returncode == 0 and answer.stdout.strip() in dict(options):
            return answer.stdout.strip()
        if answer.returncode in (0, 1, 5):
            raise Cancelled()
    # With curl | bash and the embedded Python, stdin isn't the user's terminal.
    try:
        with open("/dev/tty","w",encoding="utf-8") as tty, open("/dev/tty","r",encoding="utf-8") as keyboard:
            tty.write("\nFlight Deck\n"+question+"\n")
            for i, (_, label) in enumerate(options, 1):
                tty.write("  %d. %s\n" % (i, label))
            tty.write("Choose a number, or press Enter to cancel. ")
            tty.flush()
            value = keyboard.readline().strip()
            if value.isdigit() and 1 <= int(value) <= len(options):
                return options[int(value)-1][0]
    except OSError:
        raise ValueError("Open a terminal in Desktop Mode or install KDialog or Zenity to choose an option.")
    raise Cancelled()


def confirm(question, label):
    if choose(question, [("cancel", "Cancel"), ("yes", label)]) != "yes":
        raise Cancelled()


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
        yield
        return
    # Steam writes its settings when it exits. Editing them first risks losing
    # our changes. With two clients, let the user close the right one by hand.
    command = steam_command(client)
    require(command and list(linux_clients(home)) == [client],
            "Please quit Steam completely, then try again. I couldn't safely choose which client to restart.")
    confirm("Close any games first. Setup will ask Steam to exit and reopen it afterwards.", "Close Steam and continue")
    # Send the same graceful shutdown request as the Steam menu, then wait up
    # to one minute. If it stays open, leave all profile and Steam files alone.
    request = subprocess.Popen(command+["-shutdown"],stdin=subprocess.DEVNULL)
    try:
        for _ in range(60):
            if not steam_running():
                break
            time.sleep(1)
        else:
            raise ValueError("Steam is still running. Close any games or Steam prompts, then try again.")
        request.poll()
        yield
    finally:
        # This branch runs on both success and failure. Steam stays closed
        # if it was already closed when the installer started.
        if not steam_running():
            try:
                subprocess.Popen(command, start_new_session=True, stdin=subprocess.DEVNULL,
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except OSError:
                print("Please reopen Steam.", file=sys.stderr)


def action_for(dest):
    if not dest:
        return "install"
    version = ""
    file = dest/"flight.py"
    if file.is_file() and not file.is_symlink():
        match = re.search(r'^VERSION\s*=\s*"([0-9.]+)"',file.read_text("utf-8",errors="replace"),re.M)
        if match:
            version = " "+match[1]
    options = [("check","Check installation and Steam shortcut"),
               ("repair","Repair local files and Steam setup (offline)"),
               ("update","Update from GitHub"),
               ("remove","Remove from Steam and keep Flight Deck"),
               ("uninstall","Uninstall Flight Deck and keep a dated backup"),
               ("cancel","Cancel")]
    return choose("Found Flight Deck"+version+"\n"+str(dest), options)


# ------- Prepare, verify and connect a private copy -------
def nothing_running():
    require(not steam_running(), "Steam is running. Exit it completely before changing your shortcut.")


def run_kit(folder, program, *args):
    # Keep paths with spaces as ONE argument. No user input goes through a shell.
    # -I ignores user site packages and PYTHONPATH, including modules in downloads.
    nothing_running()
    cmd = [sys.executable,"-I",program]+[str(a) for a in args]
    result = subprocess.run(cmd,cwd=folder,text=True,capture_output=True)
    if result.returncode:
        raise ValueError((result.stdout+"\n"+result.stderr).strip()[-1400:] or program+" failed.")
    print(result.stdout.strip(),flush=True)


def health(home, client, dest, user):
    # Read only. Verifying the two disc images may take a moment on an SD card.
    def mark(ok, label):
        return ("OK   " if ok else "Check   ")+label
    lines = [str(dest), client_kind(client)+"   "+str(client), "Account "+user]
    game = installed_game(client)
    lines.append(mark(game, "Original game"+("   "+str(game) if game else " not found in Steam libraries")))
    protons = [p for lib in library_paths(client) for p in (lib/"steamapps/common").glob("Proton */proton")
               if p.is_file() and os.access(p,os.X_OK) and "hotfix" not in p.parent.name.lower()]
    lines.append(mark(protons, "Proton" if protons else "Install Proton Experimental in Steam → Library → Tools"))
    lines.append(mark(integration_found(home,dest,client,user),"Flight Deck shortcut"))
    layouts = list((dest/"Layouts").glob("SC_Flight_*.vdf"))
    target = client/"controller_base/templates"
    lines.append(mark(layouts and all((target/f.name).is_file() and
                 (target/f.name).read_bytes().replace(b"\r\n",b"\n")==f.read_bytes().replace(b"\r\n",b"\n")
                 for f in layouts),"Steam Input layouts (custom layouts may differ)"))
    result = subprocess.run([sys.executable,"-I","flight.py","verify"],cwd=dest,capture_output=True,text=True)
    lines.append(mark(result.returncode==0, "Private game files" if not result.returncode else
                      "Private game files\n"+(result.stdout+result.stderr).strip()[-420:]))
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
    if "INSTALLER_SOURCE" not in globals():
        # Running from the saved copy. The staged folder already includes it.
        return
    script = staged/"Manage Flight Deck.sh"
    source = staged/".flight-deck-manager.py"
    source.write_text(INSTALLER_SOURCE,encoding="utf-8")
    script.write_text('''#!/usr/bin/env bash
# Flight Deck maintenance, saved by the web installer. Works offline.
set -eu
cd -- "$(dirname -- "$0")"
exec python3 -I .flight-deck-manager.py --folder "$PWD" "$@"
''',encoding="utf-8")
    script.chmod(0o755)


def bind_client(staged, client):
    # 2.1.0 looks in the first three traditional Steam folders on every launch.
    # If two clients are installed it can select Proton from the wrong one.
    # Change only the exact, stock three-line start command we recognise.
    # The game, flight.py, the Proton executable and the release ZIP stay as supplied.
    launch = staged/"Flight Deck.sh"
    require(launch.is_file(),"Missing Flight Deck.sh. Choose Update to restore the kit.")
    original = launch.read_bytes()
    if hashlib.sha256(original).hexdigest()=="b9e99f3fb2c92387f13e0365911bbfe21e1d988ce5c8383fa33ace78eb896edf":
        launch.write_text('''#!/usr/bin/env bash
# Flight Deck web installer. This shortcut uses the same Steam client as setup.
set -eu
cd -- "$(dirname -- "$0")"
exec python3 -I - <<'FLIGHT_DECK_START'
import json, sys
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
import flight
client = Path(json.loads(Path(".flight-deck.json").read_text("utf-8"))["steam"])
# Supply just this client to the kit's own Proton finder. No other launch changes.
flight.clients = lambda: iter([client])
flight.main(["shortcut"])
FLIGHT_DECK_START
''',encoding="utf-8")
    launch.chmod(0o755)


def integrate(home, dest, client, user, choice):
    # Only the named account and client are passed to Steam setup. Its existing
    # writer keeps a backup, verifies changed files and rolls back partial writes.
    run_kit(dest,"steam_setup.py",choice,"--steam",client,"--user",user)


def disconnect(home, dest, client, user, uninstall):
    # No recursive delete. Steam's original game, shared templates and the
    # Proton prefix stay put. Uninstall retires this whole folder in one rename.
    # If another account still points at it, disconnect that account first.
    others = set(managed_by(home,dest))-{user}
    require(not uninstall or not others,"Other Steam accounts still use this folder. Remove their shortcuts first.")
    require(user or uninstall,"There is no recorded Flight Deck shortcut here. Nothing changed.")
    backup = spare(dest,"removed") if uninstall else None
    if uninstall:
        confirm("Remove Flight Deck from Steam and move the whole kit, including your profile and saves, to\n"+
                str(backup)+"?\nThe original game stays in place. This keeps a backup and won't free that space.",
                "Uninstall and keep the backup")
    else:
        confirm("Remove the managed shortcut, controller bindings and artwork for account "+user+
                "?\nYour game, Flight Deck folder, saves and shared templates stay in place.", "Remove from Steam")
    with pause_steam(home,client):
        if user:
            integrate(home,dest,client,user,"remove")
        if uninstall:
            nothing_running()
            dest.rename(backup)
    return ("Flight Deck is uninstalled. Your files and saves are in\n"+str(backup) if backup else
            "Removed the managed Steam entry. Your installation and saves are in\n"+str(dest))


def prepare(home, dest, client, user, action, mode, game):
    # Keep downloads separate from the existing copy. If DNS, TLS, GitHub or
    # the checksum fails, we haven't closed Steam or changed the player's kit.
    upgrading = dest.exists()
    offline = action=="repair"
    if offline:
        require(upgrading,"No previous installation to repair.")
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
        with pause_steam(home,client):
            nothing_running()
            # A sibling directory makes the final rename stay on one filesystem.
            # Work exclusively on copies until the private profile verifies.
            staged = temp/"SC-Deck"
            if upgrading:
                check_folder(dest,home,client)
                shutil.copytree(dest,staged,symlinks=True)
                require(not any(p.is_symlink() for p in staged.rglob("*")), "The kit changed during setup.")
            else:
                staged.mkdir()
            if offline:
                repair_missing(staged,game)
            else:
                unpack(archive,staged)
            for f in ("flight.py","steam_setup.py","shortcuts.py","Flight Deck.sh","Setup.sh","DECK.COM"):
                require((staged/f).is_file(),"Missing "+f+". Use Update to restore the kit from GitHub.")
            # Invoke the same steps as Setup.sh with explicit paths. The original
            # script can otherwise choose the first library or a different account.
            run_kit(staged,"flight.py","setup","--steam",client,*(["--game",game] if game else []))
            run_kit(staged,"flight.py","verify")
            bind_client(staged,client)
            install_manager(staged)
            (staged/".flight-deck.json").write_text(json.dumps({"steam":str(client),"mode":mode,
                                                             "user":user},indent=2)+"\n","utf-8")
            nothing_running()
            backup = spare(dest,"backup") if upgrading else None
            if backup:
                dest.rename(backup)
                print("Previous installation preserved at",backup,flush=True)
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
            except (ValueError,OSError) as exc:
                raise ValueError("The game files are ready. Steam setup needs attention.\n"+str(exc)+
                                 "\nRun Manage Flight Deck.sh and choose Repair.\n"+str(dest)) from exc
    done = ("Open Library → Non-Steam → Strike Commander - Flight Deck. Leave forced compatibility off."
            if mode!="manual" else "Add Flight Deck.sh as a non-Steam game if you want a shortcut.")
    return done+"\n\nOffline menu\n"+str(dest/"Manage Flight Deck.sh")+("\n\nPrevious copy\n"+str(backup) if backup else "")


# ------- Start here if you want to follow the normal user journey -------
def install(home, argv=()):
    parser = argparse.ArgumentParser(description="Install or maintain Strike Commander Flight Deck.")
    parser.add_argument("--folder",type=Path,help="Existing SC-Deck folder or a new install location")
    parser.add_argument("--steam",type=Path,help="Steam client directory containing userdata")
    parser.add_argument("--game",type=Path,help="Folder containing the original STRIKE.EXE")
    parser.add_argument("--user",help="Steam userdata account number")
    args = parser.parse_args(argv)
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
        client = select_client(home,None,args.steam)
        dest = default_folder(home,client)
    if dest.exists():
        require(recognised(dest),"Unfamiliar SC-Deck folder at "+str(dest)+". No files changed.")
    while True:
        action = action_for(dest if dest.exists() else None)
        if action=="cancel":
            raise Cancelled()
        if client is None:
            client = select_client(home,dest,args.steam)
        check_folder(dest,home,client)
        removing = action in ("remove","uninstall")
        user = select_user(home,client,dest,args.user,removing)
        if action=="check":
            message(health(home,client,dest,user))
            continue
        if removing:
            message(disconnect(home,dest,client,user,action=="uninstall"))
            return
        game = args.game.expanduser().resolve() if args.game else installed_game(client)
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
            options.append(("manual","Prepare files only, without adding a shortcut"))
        options.append(("cancel","Cancel"))
        mode = choose(action.capitalize()+" Flight Deck\n"+str(dest)+"\n"+client_kind(client)+
                      "   "+str(client)+"\nAccount "+user+"\nChoose your controls.",options)
        if mode=="cancel":
            raise Cancelled()
        try:
            result = prepare(home,dest,client,user,action,mode,game)
        except DownloadError as exc:
            if not dest.exists():
                raise
            message(str(exc)+"\nYour old installation is still in place. Choose Repair for offline setup.",True)
            continue
        message(result)
        return


if __name__ == "__main__":
    try:
        require(sys.version_info >= (3,8),"Flight Deck needs Python 3.8 or newer.")
        require(os.geteuid()!=0,"Run in a terminal as your regular user, without sudo.")
        install(Path.home(),sys.argv[1:])
    except Cancelled:
        print("Cancelled.")
    except (OSError,ValueError,KeyError,TypeError,RuntimeError,zipfile.BadZipFile) as error:
        message("Flight Deck setup stopped.\n"+str(error), True)
        sys.exit(1)
FLIGHT_DECK_PYTHON
)
install_flight_deck "$@"
