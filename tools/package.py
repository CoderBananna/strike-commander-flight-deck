"""Build the public archives from an explicit list. Never walk the game or player profile."""
from pathlib import Path
import hashlib
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
DECK = ROOT / "SC-Deck"
VERSION = "1.2.0"
GUIDES = ["StrikeCommander.png", "Manual.html", "Controls.html", "Campaign comparison.html", "Campaign shots.csv"]
MODELS = ("neptune", "triton", "steamcontroller_gordon")
LAYOUTS = [f"Layouts/SC_Flight_10_controller_{name}.vdf" for name in MODELS] + [
    f"Layouts/SC_Flight_Analogue_controller_{name}.vdf" for name in MODELS[:2]]
KIT = [
    "Read me.txt", "START HERE.txt", "Checks.txt", "Setup.sh", "Controls.sh", "flight.py",
    "changes.bin", "moves.bin", "FLIGHT.BAT", "STICK.COM", "DECK.COM", "ROUTE.COM",
    "Prepare on Windows.cmd", "Play on Windows.cmd", "1A.INV", "1B.INV", "10C.INV",
    "12B.INV", "14B.INV", "15A.INV"
]

def archive(name, folder, assets):
    path = ROOT / "dist" / f"Flight-Deck-{VERSION}-{name}.zip"
    path.parent.mkdir(exist_ok=True)
    with ZipFile(path, "w", ZIP_DEFLATED) as output:
        for relative, file in sorted(assets.items()):
            file.resolve(strict=True).relative_to(ROOT)
            if file.is_symlink() or not file.is_file() or file.stat().st_size > 1_500_000:
                raise ValueError(f"Unexpected release input {file}")
            info = ZipInfo(f"{folder}/{relative}")
            info.create_system = 3
            info.external_attr = (0o100755 if relative.endswith(".sh") else 0o100644) << 16
            output.writestr(info, file.read_bytes(), compress_type=ZIP_DEFLATED)
    with ZipFile(path) as check:
        if check.testzip() is not None:
            raise ValueError("Archive check failed")
        for relative, file in assets.items():
            if check.read(f"{folder}/{relative}") != file.read_bytes():
                raise ValueError(f"Contents changed for {file}")
    print(hashlib.sha256(path.read_bytes()).hexdigest(), path.name)

def main():
    windows = {name: ROOT / "Build" / name for name in ("Flight Deck.exe", "Flight Deck Analogue.exe")}
    windows["START HERE.txt"] = ROOT / "windows" / "START HERE.txt"
    windows.update({name: DECK / name for name in LAYOUTS})
    windows.update({"Guides/" + name: DECK / name for name in GUIDES})
    archive("Windows", "Flight Deck", windows)
    archive("Steam-Deck", "SC-Deck", {name: DECK / name for name in KIT + LAYOUTS + GUIDES})

if __name__ == "__main__":
    main()
