"""Offline Desktop Mode assistant for the player's own MT-32 and CM-32L files."""
import importlib.util
import os
from pathlib import Path
import shutil
import subprocess
import zipfile

# Use the same matching and copy rules as the launcher and Asset Studio.
root = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("flight", root/"flight.py")
flight = importlib.util.module_from_spec(spec)
spec.loader.exec_module(flight)

names = {"mt32": "MT-32", "cm32l": "CM-32L"}
title = "Flight Deck  /  Roland setup"


def dialog(kind, text):
    """A close, Escape or failed dialogue always means keep the originals."""
    desktop = os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")
    if desktop and shutil.which("kdialog"):
        args = ["kdialog", "--title", title]
        if kind == "source":
            args += ["--menu", text, "files", "Choose a ZIP or both .ROM files", "folder", "Search a folder and its subfolders"]
        elif kind == "files":
            args = ["kdialog", "--title", text, "--getopenfilename", str(Path.home()),
                    "*.zip *.ZIP *.rom *.ROM|Roland ZIP or ROM files", "--multiple", "--separate-output"]
        elif kind == "folder":
            args = ["kdialog", "--title", text, "--getexistingdirectory", str(Path.home())]
        elif kind == "choose":
            args += ["--menu", text, "keep", "Keep originals (recommended)",
                     "delete", "Review files to delete"]
        elif kind == "confirm":
            args += ["--yes-label", "Delete originals", "--no-label", "Keep originals",
                     "--warningyesno", text]
        else:
            args += ["--error" if kind == "error" else "--msgbox", text]
    elif desktop and shutil.which("zenity"):
        args = ["zenity", "--title="+title, "--width=510"]
        if kind == "source":
            args += ["--list", "--no-markup", "--text", text, "--height=355", "--column=ID",
                     "--column=Where are your files?", "--hide-column=1", "--print-column=1",
                     "files", "Choose a ZIP or both .ROM files", "folder", "Search a folder and its subfolders"]
        elif kind == "files":
            args = ["zenity", "--file-selection", "--multiple", "--separator=\n", "--title="+text,
                    "--file-filter=Roland files | *.zip *.ZIP *.rom *.ROM"]
        elif kind == "folder":
            args = ["zenity", "--file-selection", "--directory", "--title="+text]
        elif kind == "choose":
            args += ["--list", "--no-markup", "--text", text, "--height=370",
                     "--column=ID", "--column=Original files", "--hide-column=1",
                     "--print-column=1", "keep", "Keep originals (recommended)",
                     "delete", "Review files to delete"]
        elif kind == "confirm":
            args += ["--question", "--no-markup", "--text", text, "--default-cancel",
                     "--ok-label=Delete originals", "--cancel-label=Keep originals"]
        else:
            args += ["--error" if kind == "error" else "--info", "--no-markup", "--text", text]
    else:
        print(text)
        if kind == "source":return "folder"
        if kind in ("folder", "choose", "confirm"):
            try:
                if kind == "folder":
                    return input("Folder (Enter to cancel) > ").strip()
                return "delete" if input("Press Enter to keep, or type DELETE > ") == "DELETE" else ""
            except EOFError:
                return ""
        return ""
    result = subprocess.run(args, capture_output=True, text=True)
    if result.returncode:
        return ""
    return "delete" if kind == "confirm" else result.stdout.rstrip("\n")


def identity(path):
    s = path.lstat()
    if path.is_symlink() or not path.is_file():
        raise flight.Issue("Please choose regular files.")
    return s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns


def candidates(folder, profile, selected=None):
    # Stay in the chosen folder. Don't follow links, scan the installed kit,
    # or unpack arbitrary archives. Limit work if someone points at Home.
    if not folder.is_dir() or folder == profile or profile in folder.parents:
        raise flight.Issue("Choose the folder with your original ROMs, outside Flight Deck's profile.")
    loose, archives = {}, []
    count = 0
    known = {digest for row in flight.ROLAND_PAIRS for digest in row[2:]}
    # An explicit file selection must never bring in its neighbours.
    if selected:
        if len(selected)>128 or any(p.parent.resolve()!=folder or p.is_symlink() for p in selected):
            raise flight.Issue("Select the files from one folder, or use Search a folder instead.")
        rows = [(folder, [], [p.name for p in selected])]
    else:
        rows = os.walk(folder)
    for here, dirs, files in rows:
        base = Path(here)
        count += len(files) + len(dirs)
        if count > 10000:
            raise flight.Issue("That's a big folder. Choose the folder closest to your ROMs.")
        dirs[:] = sorted(d for d in dirs if base/d != profile and not (base/d).is_symlink())
        for filename in sorted(files):
            path = base/filename
            if path.is_symlink() or not path.is_file():
                continue
            size = path.stat().st_size
            if path.suffix.lower() == ".rom" and size in (65536, 131072, 524288, 1048576):
                stamp = identity(path)
                key = flight.digest(path)
                if key in known:
                    loose.setdefault(key, (path, stamp))
            elif path.suffix.lower() == ".zip" and size <= 33554432:
                # Skip unrelated downloads. The importer checks internal sizes and hashes.
                if len(archives) >= 32:
                    raise flight.Issue("Choose a smaller folder with just your Roland ZIP or ROM files.")
                archives.append(path)
    return loose, archives


def installed(profile):
    return {family: flight.roland_files(profile, family) for family in names}


def copy_pairs(folder, profile, selected=None):
    if profile.is_symlink() or not profile.is_dir():
        raise flight.Issue("Run Setup.sh first so Flight Deck can prepare your profile.")
    existing = set((profile/"Roland").glob("*.ROM"))
    before = installed(profile)
    loose, archives = candidates(folder.resolve(), profile, selected)
    if loose:
        flight.import_roms(profile, [item[0] for item in loose.values()])
    # Prefer loose files. Keep ZIPs intact, as the player may have packed
    # other models, versions or documents in the same archive.
    for archive in archives:
        if all(installed(profile).values()):
            break
        try:
            with zipfile.ZipFile(archive) as z:
                if len(z.infolist()) > 128 or not any(i.filename.lower().endswith(".rom") for i in z.infolist()):
                    continue
            flight.import_roms(profile, [archive])
        except (zipfile.BadZipFile, NotImplementedError, RuntimeError):
            continue
    after = installed(profile)
    added = [family for family in names if after[family] and not before[family]]
    removable = []
    for family in added:
        row, targets = after[family]
        # Only offer the exact loose pair we just installed. Unused versions,
        # other files, existing pairs and the source folder stay put.
        if all(key in loose for key in row[2:]):
            for key, target in zip(row[2:], targets):
                path, stamp = loose[key]
                if target not in existing and not path.samefile(target):
                    removable.append((path, stamp, key, family, row))
    return added, removable


def remove_originals(profile, files):
    # Verify the complete installed pair again after the user has read the
    # prompt. Check every source before deleting any. Never delete a folder.
    def verify(item):
        path, stamp, key, family, row = item
        pair = flight.roland_files(profile, family)
        if (profile.is_symlink() or not pair or pair[0] != row or
                path.resolve() != path or identity(path) != stamp or
                flight.digest(path) != key or any(path.samefile(p) for p in pair[1])):
            raise flight.Issue("A file changed while the window was open. Stopped deleting originals.")
    for item in files:
        verify(item)
    for item in files:
        verify(item)
        item[0].unlink()


def run(profile):
    how = dialog("source", "Got a ZIP? Choose it as it is. No need to unzip it.\n"
                 "For loose ROMs, choose the control and PCM files together.\n\n"
                 "You can also search a whole folder. That picker only shows folders.")
    if how == "files":
        paths = [Path(p) for p in dialog("files", "Choose one ZIP or select the control and PCM files together").splitlines() if p]
        if not paths:return
        if any(p.suffix.lower()==".zip" for p in paths) and len(paths)!=1:
            raise flight.Issue("Choose one ZIP at a time, or use Search a folder.")
        added, files = copy_pairs(paths[0].parent, profile, paths)
    elif how == "folder":
        chosen = dialog("folder", "Choose the folder containing your ZIP or ROMs. Files are hidden in this view.")
        if not chosen:return
        added, files = copy_pairs(Path(chosen).expanduser(), profile)
    else:
        return
    available = installed(profile)
    if not any(available.values()):
        raise flight.Issue("I couldn't find a matching pair. Put both the control and PCM .ROM files "
                           "in one folder, or choose a folder with a Roland ZIP under 32 MB. AdLib works without them.")
    models = ", ".join(names[k]+" "+available[k][0][1] for k in names if available[k])
    guide = "\n\nIn Flight Deck, highlight Music and press A to cycle through the sound cards."
    if not added:
        dialog("info", "No new pair installed. Already available here\n"+models+guide+"\n\nOriginals left alone.")
        return
    text = "Copied and verified "+", ".join(names[k] for k in added)+" in\n"+str(profile/"Roland")
    text += guide+"\n\nFlight Deck now uses its own copy. You can keep the originals as a backup. ZIPs always stay where they are."
    if not files:
        dialog("info", text)
    elif dialog("choose", text) == "delete":
        question = "Permanently delete only these original files?\n\n"+"\n".join(str(i[0]) for i in files)
        question += "\n\nUninstalling Flight Deck without a backup will also remove its copies."
        if dialog("confirm", question) == "delete":
            remove_originals(profile, files)
            dialog("info", "Removed the listed originals. Your verified copies are in\n"+str(profile/"Roland"))


if __name__ == "__main__":
    try:
        run(flight.PROFILE)
    except (flight.Issue, OSError, ValueError) as exc:
        dialog("error", str(exc))
