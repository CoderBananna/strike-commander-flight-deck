#!/usr/bin/env bash
# Strike Commander Flight Deck / Desktop Mode
# Review this file before running. Only the final line starts the installer.
install_flight_deck() (
  set -eu
  if ! command -v python3 >/dev/null; then
    echo 'Flight Deck needs Python 3.8 or newer.' >&2
    exit 1
  fi
  python3 -I - <<'FLIGHT_DECK_PYTHON'
from contextlib import contextmanager
import datetime
import time
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import stat
import subprocess
import sys
import tempfile
import urllib.request
import zipfile

REPO = "CoderBananna/strike-commander-flight-deck"
API = "https://api.github.com/repos/" + REPO + "/releases/latest"
DOWNLOADS = "https://github.com/" + REPO + "/releases/download/"
LIMIT = 128 * 1024 * 1024


def require(ok, message):
    if not ok:
        raise ValueError(message)


def get(url):
    request = urllib.request.Request(url, headers={"User-Agent": "StrikeCommanderFlightDeck-Setup"})
    response = urllib.request.urlopen(request, timeout=60)
    require(response.status == 200 and response.url.startswith("https://"), "Unexpected download response.")
    return response


def download(path):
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


def steam_running():
    code = subprocess.run(["pgrep", "-u", str(os.getuid()), "-x", "steam"],
                          stdout=subprocess.DEVNULL).returncode
    require(code in (0, 1), "Could not check whether Steam is running. No files changed.")
    return code == 0


@contextmanager
def pause_steam():
    if not steam_running():
        yield
        return
    client = shutil.which("steam")
    require(client, "Cannot find the Steam command. Quit Steam and run setup again.")
    print("Asking Steam to close. Save and close any running games.", flush=True)
    # Only ask the client to exit. Never kill Steam or a running game.
    request = subprocess.Popen([client, "-shutdown"], stdin=subprocess.DEVNULL)
    try:
        for _ in range(60):
            if not steam_running():
                break
            time.sleep(1)
        else:
            raise ValueError("Steam is still running. Close any games and finish any Steam prompts, then try again.")
        request.poll()
        yield
    finally:
        if not steam_running():
            print("Starting Steam again...", flush=True)
            try:
                subprocess.Popen([client], start_new_session=True, stdin=subprocess.DEVNULL,
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except OSError as error:
                print("Please reopen Steam yourself.", error, file=sys.stderr)


def integration_found(home, dest):
    expected = json.dumps("python3 -I " + shlex.quote(str((dest / "flight.py").resolve())) +
                          " play %command%", ensure_ascii=False)
    state = home / ".local/state/strike-commander-flight-deck"
    for marker in state.glob("*/installed.json"):
        account = marker.parent.name
        if not account.isdigit():
            continue
        try:
            if json.loads(marker.read_text(encoding="utf-8")).get("value") != expected:
                continue
            for rel in (".local/share/Steam", ".steam/steam", ".steam/root"):
                config = home / rel / "userdata" / account / "config/localconfig.vdf"
                if config.is_file() and re.search(r'"LaunchOptions"\s+' + re.escape(expected),
                                                   config.read_text(encoding="utf-8"), re.I):
                    return True
        except (OSError, ValueError, AttributeError):
            continue
    return False


def install(home):
    dest = home / "SC-Deck"
    require(not dest.is_symlink(), "SC-Deck is a link. Use the manual ZIP instructions.")
    upgrading = dest.exists()
    if upgrading:
        require(all((dest / f).is_file() for f in ["Setup.sh", "flight.py", "DECK.COM"]),
                "Home already contains an unfamiliar SC-Deck folder. No files changed.")
        require(not any(p.is_symlink() for p in dest.rglob("*")),
                "Existing installation contains links. Please upgrade manually.")
    with tempfile.TemporaryDirectory(prefix=".flight-deck-", dir=home) as work:
        archive = Path(work) / "flight.zip"
        download(archive)
        with pause_steam():
            print("Choose Yes when asked to connect Flight Deck to Strike Commander.", flush=True)
            staged = Path(work) / "SC-Deck"
            if upgrading:
                # Copy the entire kit first, retaining saves, custom files and integration state.
                shutil.copytree(dest, staged)
            else:
                staged.mkdir()
            unpack(archive, staged)
            require(not steam_running(), "Steam reopened during setup. No files changed. Please retry.")
            backup = None
            if upgrading:
                stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S-%f")
                backup = home / ("SC-Deck-backup-" + stamp)
                require(not os.path.lexists(backup), "Backup folder already exists.")
                dest.rename(backup)
                print("Previous installation preserved at", backup, flush=True)
            try:
                require(not os.path.lexists(dest), "SC-Deck appeared during setup. Please retry.")
                staged.rename(dest)
            except BaseException:
                if backup and not os.path.lexists(dest):
                    backup.rename(dest)
                raise
            print("Starting", dest / "Setup.sh", flush=True)
            status = subprocess.run(["bash", "./Setup.sh"], cwd=dest).returncode
            require(status == 0, "Setup did not finish. Correct the issue above, then run bash \"$HOME/SC-Deck/Setup.sh\".")
            connected = integration_found(home, dest)
    if connected:
        print("Found Flight Deck launch options for a Steam account. Press Play on Strike Commander.")
    else:
        print("Could not confirm automatic integration. In Strike Commander > Properties > General,")
        print("check Launch Options against", dest / "Steam launch option.txt")
    print("On Deck, Flight Deck uses the existing Strike Commander entry in your library.")


if __name__ == "__main__":
    try:
        require(sys.version_info >= (3, 8), "Python 3.8 or newer is required.")
        require(os.geteuid() != 0, "Run in Konsole as your regular user, without sudo.")
        install(Path.home())
    except (OSError, ValueError, KeyError, TypeError, RuntimeError, zipfile.BadZipFile) as error:
        print("Flight Deck setup stopped.", error, file=sys.stderr)
        sys.exit(1)
FLIGHT_DECK_PYTHON
)
install_flight_deck
