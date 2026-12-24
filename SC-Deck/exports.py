"""Optional local MP3/MP4 export for Linux. No package manager or sudo.

Setup, the maintenance menu and Asset Studio all use the same checks.
Only an explicit install request contacts GitHub. Versions are pinned so
a changed archive, incomplete transfer or error page can never be run.
"""
from pathlib import Path
import hashlib
import os
import platform
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import urllib.request

ROOT = Path(__file__).resolve().parent
URL = "https://github.com/FFmpeg-Builds/FFmpeg-Builds/releases/download/autobuild-2026-11-30-12-45/ffmpeg-n9.1-7-gb19b76de55-linux64-gpl-9.1.tar.xz"
ARCHIVE = "1baa4ab43583a6c9882e7c7e61ed3bf16f8f09254c9a4265d616c30fe1fdf173"
SIZE = 64532092
BINARY = "91e5b1045b9cd1f7d5449307f5b10d4a1a149ddd750af1ce1402127463c1c3e2"
LICENSE = "8ceb4b9ee5adedde47b31e975c1d90c73ad27b6b165a1dcd80c7c545eb65b903"
FOLDER = ROOT / "Media tools"


def supported():
    return sys.platform.startswith("linux") and platform.machine().lower() in ("x86_64", "amd64")


def matches(path, expected):
    if path.is_symlink() or not path.is_file():
        return False
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest() == expected


def probe(exe):
    # A distro build may play H.264 but have no H.264 encoder. Ask for
    # encoders specifically, leaving any working format available.
    try:
        result = subprocess.run([str(exe), "-nostdin", "-hide_banner", "-encoders"],
                                cwd="/", stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                stdin=subprocess.DEVNULL, check=True, timeout=6)
        enc = set(re.findall(rb"(?m)^\s*[AV]\S{5}\s+(\w+)\s", result.stdout))
        return {k: str(exe) for k, required in
                (("mp3", {b"libmp3lame"}), ("mp4", {b"libx264", b"aac"})) if required <= enc}
    except (OSError, subprocess.SubprocessError):
        return {}


def find():
    found = {}
    try:
        if not FOLDER.is_symlink() and matches(FOLDER/"ffmpeg", BINARY):
            found = probe(FOLDER/"ffmpeg")
    except OSError:
        pass
    if len(found) != 2:
        # Ignore empty/relative entries. Don't run a file from a game's
        # working directory just because Setup was started from there.
        paths = os.pathsep.join(p for p in os.get_exec_path() if os.path.isabs(p))
        system = shutil.which("ffmpeg", path=paths)
        if system:
            for kind, path in probe(system).items():
                found.setdefault(kind, path)
    return found


def status():
    codecs = find()
    return dict(encoder=len(codecs)==2, mp3="mp3" in codecs, mp4="mp4" in codecs,
                available=supported(), mb=65, provider="FFmpeg-Builds for Linux")


def fetch(target):
    request = urllib.request.Request(URL, headers={"User-Agent": "Flight-Deck-Exports"})
    with urllib.request.urlopen(request, timeout=35) as source, target.open("xb") as out:
        if source.status != 200 or not source.geturl().startswith("https://"):
            raise ValueError("Check the connection to GitHub.")
        total, shown = 0, -1
        while True:
            chunk = source.read(256 * 1024)
            if not chunk:
                break
            total += len(chunk)
            if total > SIZE:
                raise ValueError("Unexpected FFmpeg download size.")
            out.write(chunk)
            step = total * 10 // SIZE
            if step != shown:
                print("[ MEDIA ] Downloading FFmpeg   %d%%" % (step * 10), flush=True)
                shown = step


def install():
    if len(find()) == 2:
        return
    if not supported() or os.path.lexists(FOLDER):
        raise ValueError("Check the existing Media tools folder or install FFmpeg for your system.")
    # Stage on the same disk. Only a verified executable and licence get
    # promoted. A failed download leaves the existing kit and pilot alone.
    with tempfile.TemporaryDirectory(dir=ROOT, prefix=".exports-") as temp:
        archive = Path(temp)/"ffmpeg.tar.xz"
        fetch(archive)
        if archive.stat().st_size != SIZE or not matches(archive, ARCHIVE):
            raise ValueError("The FFmpeg download didn't match the expected file.")
        stage = Path(temp)/"ready"
        stage.mkdir()
        prefix = URL.rsplit("/", 1)[1][:-7] + "/"
        with tarfile.open(archive, "r|xz") as files:
            for item in files:
                name = {prefix+"bin/ffmpeg":"ffmpeg", prefix+"LICENSE.txt":"LICENSE.txt"}.get(item.name)
                if name and item.isfile():
                    with files.extractfile(item) as src, (stage/name).open("xb") as dst:
                        shutil.copyfileobj(src, dst)
        if not matches(stage/"ffmpeg", BINARY) or not matches(stage/"LICENSE.txt", LICENSE):
            raise ValueError("The FFmpeg files failed verification.")
        (stage/"ffmpeg").chmod(0o755)
        if len(probe(stage/"ffmpeg")) != 2:
            raise ValueError("FFmpeg couldn't run here. Check the folder allows programs to run.")
        if os.path.lexists(FOLDER):
            raise ValueError("Media tools already exists.")
        stage.rename(FOLDER)


def dialog(question=False, message=""):
    gui = os.getenv("DISPLAY") or os.getenv("WAYLAND_DISPLAY")
    if gui and shutil.which("kdialog"):
        cmd = ["kdialog", "--title", "Flight Deck · Asset Studio"]
        cmd += (["--yes-label", "Enable exports", "--no-label", "Skip", "--yesno"] if question else ["--msgbox"])
    elif gui and shutil.which("zenity"):
        cmd = ["zenity", "--title=Flight Deck · Asset Studio", "--width=480", "--no-markup"]
        cmd += (["--question", "--ok-label=Enable exports", "--cancel-label=Skip"] if question else ["--info"])
        cmd.append("--text")
    else:
        if question and sys.stdin.isatty():
            return input(message+"\nDownload now? [y/N] ").strip().lower() in ("y","yes")
        return False
    return subprocess.run(cmd+[message]).returncode == 0


if __name__ == "__main__":
    # No prompt when the installed FFmpeg already does everything we need.
    if sys.argv[1:] == ["--check"]:
        raise SystemExit(0 if len(find()) == 2 else (1 if supported() else 2))
    if sys.argv[1:] == ["--offer"]:
        if not supported() or len(find()) == 2 or not dialog(True,
                "Save music as MP3 and films as MP4?\n\nDownload FFmpeg (65 MB) into Flight Deck.\n"
                "You can also do this later in Asset Studio.\nPlaying the game and watching films work either way."):
            raise SystemExit(0)
    elif sys.argv[1:] != ["--install"]:
        raise SystemExit("Choose --check, --offer or --install.")
    try:
        install()
        print("[ MEDIA ] MP3 and MP4 exports are ready.")
    except Exception as exc:
        print("[ MEDIA ]", exc, file=sys.stderr)
        if sys.argv[1:] == ["--offer"]:
            dialog(message="Flight Deck is ready. FFmpeg couldn't be installed.\nTry again later in Asset Studio.")
        raise SystemExit(1)
