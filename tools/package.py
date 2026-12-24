"""Build the public archives from an explicit list. Never walk the game or player profile."""
from pathlib import Path
import hashlib, argparse, sys
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
DECK = ROOT / "SC-Deck"
WINDOWS_VERSION = "2.1.4-preview.1"
DECK_VERSION = "2.1.4-preview.1"
GUIDES = ["Designer.jpg", "Routes.jpg", "StrikeCommander.png", "Manual.html", "History.html", "Controls.html", "Campaign comparison.html", "Campaign shots.csv"]
MODELS = ("neptune", "triton", "xboxone", "xbox360", "ps4", "ps5", "switch_pro", "steamcontroller_gordon")
LAYOUTS = [f"Layouts/SC_Flight_Keyboard_controller_{name}.vdf" for name in MODELS] + [
    f"Layouts/SC_Flight_Joystick_controller_{name}.vdf" for name in MODELS[:-1]]
KIT = [
    "Missions.json", "Briefings.html", "Briefings.sh", "Check for updates.sh", "Save Game Generator.sh", "operations.py",
    "Read me.txt", "START HERE.txt", "Checks.txt", "Setup.sh", "Choose controller.sh", "Integrate.sh", "steam_paths.py", "steam_setup.py", "shortcuts.py", "Flight Deck.sh", "Controls.sh", "flight.py",
    "changes.bin", "moves.bin", "FLIGHT.BAT", "STICK.COM", "DECK.COM", "ROUTE.COM",
    "Prepare on Windows.cmd", "Play on Windows.cmd", "1A.INV", "1B.INV", "10C.INV",
    "12B.INV", "14B.INV", "15A.INV"
]

ENGINE = ['Air.exe', 'Cinema.exe', 'SDL.dll', 'SDL2.dll', 'SDL3.dll', 'SDL_net.dll', 'libdl.dll', 'libgcc_s_seh-1.dll', 'libiconv-2.dll', 'libmpg123-0.dll', 'libmt32emu-2.dll', 'libogg-0.dll', 'libopus-0.dll', 'libopusfile-0.dll', 'libstdc++-6.dll', 'libvorbis-0.dll', 'libvorbisfile-3.dll', 'libwinpthread-1.dll', 'near2.dll', 'test.dll']
SOURCE = ['Air.cpp', 'Cinema.cpp', 'ports.h', 'BUILD.txt', 'COPYING.txt', 'DOSBox.patch', 'Packages.txt', 'local.mk', 'maps.inc', 'materials.inc', 'near2.cpp', 'sc17.inc', 'stage.inc', 'stage.py', 'steering.h', 'inspection.h', 'countermeasures.h', 'grip.h', 'roland.h', 'structures.inc', 'terrain.inc']
NOTICES = ['Notices/SDL3/LICENSE.txt', 'Notices/dlfcn/LICENSE', 'Notices/gcc/COPYING.RUNTIME', 'Notices/gcc/COPYING3', 'Notices/libffi/LICENSE', 'Notices/libgcc/COPYING.RUNTIME', 'Notices/libgcc/COPYING3', 'Notices/libiconv/COPYING', 'Notices/libiconv/COPYING.LIB', 'Notices/libiconv/README', 'Notices/libiconv/libcharset/COPYING.LIB', 'Notices/libogg/COPYING', 'Notices/libstdc++/COPYING.RUNTIME', 'Notices/libstdc++/COPYING3', 'Notices/libtasn1/COPYING', 'Notices/libtasn1/COPYING.LESSERv2', 'Notices/libwinpthread/COPYING', 'Notices/mpg123/COPYING', 'Notices/munt-mt32emu/LICENSE', 'Notices/opus/COPYING', 'Notices/opusfile/LICENSE', 'Notices/sdl-net/COPYING', 'Notices/sdl12-compat/LICENSE.txt', 'Notices/sdl2-compat/LICENSE.txt', 'Notices/winpthreads/COPYING', 'Notices/zlib/LICENSE', 'Notices/zstd/LICENSE']

def scenery():
    kit = ROOT / "Build/Scenery"
    contents = {"Scenery/Engine/"+name: kit/"Engine"/name for name in ENGINE}
    lines = (ROOT/"Build/scenery.sha256").read_text("ascii").splitlines()
    expected = {name:sha for sha,name in (s.split(" ",1) for s in lines)}
    if set(expected) != set(ENGINE) or any(hashlib.sha256((kit/"Engine"/f).read_bytes()).hexdigest() != h for f,h in expected.items()):
        raise ValueError("Rebuild with exactly the verified scenery components.")
    contents["Scenery/scenery.sha256"] = ROOT/"Build/scenery.sha256"
    archive = kit/"Source/DOSBox-core-d38fcb5.zip"
    if hashlib.sha256(archive.read_bytes()).hexdigest() != "77c6813490ad0abcb9e3ad02e888c30f725e928813d39657289037fd66a9e5bd":
        raise ValueError("Unexpected DOSBox source archive")
    contents["Scenery/Source/"+archive.name] = archive
    contents.update({"Scenery/Source/"+f: ROOT/"scenery"/f for f in SOURCE})
    contents.update({"Scenery/Source/"+f: kit/"Source"/f for f in NOTICES})
    return contents

def archive(name, folder, assets, version):
    assets.update(scenery())
    path = ROOT / "dist" / f"Flight-Deck-{version}-{name}.zip"
    path.parent.mkdir(exist_ok=True)
    with ZipFile(path, "w", ZIP_DEFLATED) as output:
        for relative, file in sorted(assets.items()):
            file.resolve(strict=True).relative_to(ROOT)
            if file.is_symlink() or not file.is_file() or file.stat().st_size > (26_000_000 if relative.startswith("Scenery/") else 3_000_000 if relative=="Steering/SDL-source.zip" else 4_300_000 if relative=="Flight Deck.exe" or relative.startswith("CDRuntime/") else 1_500_000):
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
    return path

def studio_assets(portable=False):
    files = {"Examples/Intercept.json": ROOT/"studio"/"Intercept.json",
             "Examples/Lights Out.campaign.json": ROOT/"studio"/"Lights Out.campaign.json",
             "Asset Studio.txt": ROOT/"studio"/"Guide.txt",
             "Examples/Silent Relay.json": ROOT/"studio"/"Silent Relay.json",
             "Examples/Silent Relay II.json": ROOT/"studio"/"Silent Relay II.json",
             "Examples/Ridge Patrol.json": ROOT/"studio"/"Ridge Patrol.json"}
    files["Studio/synth-source.zip"]=ROOT/"studio/synth-source.zip"
    fonts = ROOT/"docs/assets/fonts"
    for name in ("barlow", "barlow-condensed", "ibm-plex-mono"):
        files["Studio/fonts/"+name+".txt"] = fonts/(name+".txt")
    if portable:
        for name in ("Asset Studio.sh","asset_studio.py","exports.py","roland_helper.py","Roland setup.sh"):
            files[name] = DECK/name
        files["Studio/mark.svg"] = ROOT/"site/mark.svg"
        for font in fonts.glob("*.woff2"):
            files["Studio/fonts/"+font.name] = font
        for name in ("index.html","stats.json","studio.css","studio.js","maps.css","maps.js",
                     "objects.css","objects.js","cinema.css","cinema.js","music.js","music.css","score.js","media.js","theatre.js","player.js","munt.wasm","opl.wasm","workshop.css","workshop.js","designer.js","designer.css","compiler.js","radio.js","inbound.js","brief-view.css","brief-view.js","campaign.js","squadron.js","campaigns.js","campaigns.css"):
            files["Studio/"+name] = ROOT/"studio"/name
    return files


def windows_archive():
    windows = {"Flight Deck.exe": ROOT / "Build" / "Flight Deck.exe"}
    windows.update(studio_assets())
    for item in ("header.png","hero.jpg","logo.png","portrait.png","icon.png"):
        windows["Library/flight-"+item]=DECK/("Library/flight-"+item)
    windows["Guides/CD.html"] = DECK/"CD.html"
    for name in ("DOSBox.exe","SDL.dll","SDL_net.dll","GPLv2 - DOSBox (0.74).txt","dosbox-0.74-2.1.tar.gz","SDL-1.2.13.tar.gz","SDL_net-1.2.7.tar.gz","SDL_net-1.2.8.tar.gz"):
        windows["CDRuntime/"+name] = ROOT/"Build/CDRuntime"/name
    windows["START HERE.txt"] = ROOT / "windows" / "START HERE.txt"
    windows.update({name: DECK / name for name in LAYOUTS})
    windows.update({"Guides/" + name: DECK / name for name in GUIDES})
    windows.update({"Steering/"+f: ROOT/"Build"/"Steering"/f for f in ["SDL.dll","COPYING","SDL-source.zip"]})
    windows["Guides/Flight-Deck-Controls.pdf"] = ROOT/"docs/Flight-Deck-Controls.pdf"
    return archive("Windows", "Flight Deck Preview "+WINDOWS_VERSION.split(".")[-1] if "-" in WINDOWS_VERSION else "Flight Deck", windows, WINDOWS_VERSION)


def main():
    parser=argparse.ArgumentParser(description="Package the Windows installer and both portable downloads.")
    parser.add_argument("--zip-only",action="store_true",help="Skip Windows Setup for a local ZIP-only build")
    parser.add_argument("--deck-only",action="store_true",help="Build the SteamOS/Linux kit without touching Windows downloads.")
    opts=parser.parse_args()
    if not opts.deck_only:windows=windows_archive()
    # Preview Setup uses separate per-user shortcuts, directory and uninstall key.
    if not opts.zip_only and not opts.deck_only:
        # Build Setup from the verified archive, not a second list of files.
        sys.path.insert(0,str(ROOT/"tools"))
        import windows_setup
        windows_setup.build(windows,WINDOWS_VERSION,tests=True)
    sys.path.insert(0,str(ROOT/"tools"))
    import fixer
    if fixer.VERSION != DECK_VERSION:
        raise ValueError("Update the Rumble Lab version before packaging")
    fixer.linux()
    deck = {name: DECK / name for name in KIT + LAYOUTS + GUIDES}
    deck.update(studio_assets(True))
    for item in ("deck_pads.py","library.js"):
        deck[item]=DECK/item
    for app in ("flight","studio"):
        for item in ("portrait","hero","logo","header","icon"):
            image=f"Library/{app}-{item}."+("jpg" if app=="flight" and item=="hero" else "png")
            deck[image]=DECK/image
    # Include the offline menu for ZIP users too. The one-line installer
    # refreshes these exact two files when it stages the same kit.
    menu = ROOT/"site/install.sh"
    manager = ROOT/"Build/DeckManager"
    manager.mkdir(exist_ok=True,parents=True)
    payload=menu.read_text("utf8").split("<<'FLIGHT_DECK_PYTHON'\n")[1].split("\nFLIGHT_DECK_PYTHON")[0]
    ns={"__name__":"builder","INSTALLER_SOURCE":payload}
    exec(compile(payload,"site/install.sh","exec"),ns)
    ns["install_manager"](manager)
    for name in (".flight-deck-manager.py","Manage Flight Deck.sh"):
        deck[name]=manager/name
    deck.update({"Steering/"+f: ROOT/"Build"/"PortableSteering"/f for f in ["SDL.dll","COPYING","SDL-source.zip"]})
    deck["Flight-Deck-Controls.pdf"] = ROOT/"docs/Flight-Deck-Controls.pdf"
    archive("Steam-Deck", "SC-Deck", deck, DECK_VERSION)

if __name__ == "__main__":
    main()
