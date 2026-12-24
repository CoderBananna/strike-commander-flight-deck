# The controller lab is a separate, optional download. Opening this
# menu never contacts GitHub, closes Steam or changes a pilot profile.
LAB_NAME = "Flight-Deck-Rumble-Lab.zip"
LAB_URL = DOWNLOADS + "v2.1.4-preview.1/" + LAB_NAME
LAB_HASH = "__LAB_HASH__"
LAB_FILES = __LAB_FILES__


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
