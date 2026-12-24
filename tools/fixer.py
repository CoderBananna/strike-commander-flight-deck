"""Build The Fixer Upper from this branch. Never replace a stable asset."""
import base64
import hashlib
import json
from pathlib import Path
import sys
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
import zlib

BASE=Path(__file__).resolve().parents[1]
SOURCE=BASE/"support"
DIST=BASE/"dist"
BUILD=BASE/"Build/Fixer"
VERSION="2.1.3-preview.2"


def text(path):
    return (SOURCE/path).read_text("utf8")


def swap(s,old,new):
    if s.count(old)!=1:
        raise ValueError("Review installer integration at "+old)
    return s.replace(old,new)


def report():
    license=text("vendor/LICENSE.txt")
    library="/*\n"+license+"*/\n"+text("vendor/qrcode.js")
    doc=swap(text("report.html"),"/*QR_LIBRARY*/",library)
    doc=swap(doc,"/*REPORT_CODEC*/",text("qr-report.js"))
    BUILD.mkdir(parents=True,exist_ok=True)
    (BUILD/"report.html").write_bytes(doc.encode("utf8"))
    return doc


def linux():
    doc=report()
    markup,js=text("lab.html").split("<script>")
    lab=swap(swap(swap(doc,"<!--LAB-->",markup),"<!--LAB_SCRIPT-->","<script>"+js),"__REPORT__","")
    DIST.mkdir(exist_ok=True)
    archive=DIST/"Flight-Deck-Rumble-Lab.zip"
    files={"report.html":doc, "lab.html":lab, "lab.py":text("lab.py"),
           "diagnostics.py":text("diagnostics.py"), "LICENSE-qrcode.txt":text("vendor/LICENSE.txt"),
           "pulses.csv":text("pulses.csv"),
           "deck_pads.py":(BASE/"SC-Deck/deck_pads.py").read_text("utf8")}
    digests={}
    with ZipFile(archive,"w") as package:
        for name,body in files.items():
            data=body.encode("utf8")
            digests[name]=hashlib.sha256(data).hexdigest()
            package.writestr(ZipInfo(name,(2026,12,24,0,0,0)),data,ZIP_DEFLATED)
    digest=hashlib.sha256(archive.read_bytes()).hexdigest()
    menu=swap(swap(text("menu.py"),"__LAB_HASH__",digest),"__LAB_FILES__",json.dumps(digests,indent=4))
    source=(BASE/"site/install.sh").read_text("utf8")
    source=swap(source,"# STRIKE COMMANDER FLIGHT DECK", "# THE FIXER UPPER trial 2. Rumble Lab is optional. Check support/ and tools/fixer.py on the trial branch.\n# STRIKE COMMANDER FLIGHT DECK")
    source=swap(source,"def log(label, detail, colour=36):","def log(label, detail, colour=36):\n    step(label)")
    source=swap(source,"def play_from_steam(kit):","def play_from_steam(kit):\n    step('PLAY')\n    context['dest']=kit")
    source=swap(source,'    version = installed_version(dest) if dest.exists() else None','    context["dest"]=dest\n    version = installed_version(dest) if dest.exists() else None')
    source=swap(source,'        log("INPUT", dict(options)[mode])','        context["mode"]=mode\n        log("INPUT", dict(options)[mode])')
    source=swap(source,'        game = args.game.expanduser().resolve() if args.game else installed_game(client)','        context["client"]=client\n        game = args.game.expanduser().resolve() if args.game else installed_game(client)')
    source=swap(source,"            message(str(exc)+","            show_report(exc)\n            message(str(exc)+")
    source=swap(source,'        log("MEDIA", str(exc), 33)','        log("MEDIA", str(exc), 33)\n        show_report(exc)')
    template=base64.b64encode(zlib.compress(doc.encode("utf8"),9)).decode("ascii")
    inject=(text("diagnostics.py")+"\n# Embedded offline HTML and Kazuhiko Arase's MIT QR library. No Python is loaded from this data.\n"
            "import zlib\nREPORT_TEMPLATE=zlib.decompress(base64.b64decode('"+template+"')).decode('utf8')\n"+menu)
    source=swap(source,'if __name__ == "__main__":',inject+'\nif __name__ == "__main__":')
    source=swap(source,'            install(Path.home(),sys.argv[1:])','            if sys.argv[1:] or trial_menu(Path.home()):\n                install(Path.home(),sys.argv[1:])')
    source=swap(source,'    except (OSError,ValueError,KeyError,TypeError,RuntimeError,zipfile.BadZipFile) as error:\n        title =','    except Exception as error:\n        title =')
    source=swap(source,'        sys.exit(1)\nFLIGHT_DECK_PYTHON','        show_report(error)\n        sys.exit(1)\nFLIGHT_DECK_PYTHON')
    source=swap(source,"echo 'Flight Deck needs Python 3.8 or newer.'","echo 'Flight Deck needs Python 3.8 or newer. Report FD-PYTHON at https://github.com/CoderBananna/strike-commander-flight-deck/issues/new'")
    py=source.split("<<'FLIGHT_DECK_PYTHON'\n")[1].split("\nFLIGHT_DECK_PYTHON")[0]
    compile(py,"Flight Deck setup","exec")
    (DIST/"Flight-Deck-Fixer-Upper.sh").write_bytes(source.encode("utf8"))
    # For local trials, carry the identical verified ZIP inside the
    # installer. Lab install and removal then work without any network.
    offline=swap(source,'with get(LAB_URL) as stream:\n                data=stream.read(1024*1024)',
                 "data=base64.b64decode('"+base64.b64encode(archive.read_bytes()).decode("ascii")+"')")
    offline=offline.replace("Download and try Rumble Lab","Install and try Rumble Lab").replace(
            'log("LAB","Downloading "+LAB_NAME)','log("LAB","Checking the included Rumble Lab ZIP")')
    (DIST/"Flight-Deck-Rumble-Lab-2.sh").write_bytes(offline.encode("utf8"))
    return py


if __name__=="__main__":
    if "--report" in sys.argv:
        report()
    else:
        linux()
        if "--windows" in sys.argv:
            import package, windows_setup
            package.WINDOWS_VERSION=VERSION
            windows_setup.build(package.windows_archive(),VERSION,tests=True)
