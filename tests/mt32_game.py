"""Private MT-32 regression. See docs/engine/music.md for the required base save.

Run on Windows with MinGW on PATH. Count the synth's own reports inside a
temporary copy of the game host. Never record audio, MIDI or note numbers.
"""
from pathlib import Path
import argparse
import os
import re
import shutil
import subprocess
import tempfile
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]


def meter(temp):
    # Build the same Munt release with counters in the private test DLL only.
    with ZipFile(ROOT / "studio/synth-source.zip") as z:
        z.extractall(temp)
    src = temp / "munt/mt32emu/src"
    config = (src / "config.h.in").read_text()
    for name, value in dict(VERSION="2.8.6", VERSION_MAJOR="2", VERSION_MINOR="8",
                            VERSION_PATCH="6", EXPORTS_TYPE="1", RUNTIME_VERSION_CHECK="0",
                            SHARED_DEFINITION="#define MT32EMU_SHARED").items():
        config = config.replace("@libmt32emu_" + name + "@", value)
    (src / "config.h").write_text(config)

    # A voice being silenced to free a partial is a different event from a
    # rejected note. Count successful starts immediately after poly creation.
    part = src / "Part.cpp"
    code = part.read_text()
    for marker, counter in [("synth->getReportHandler3()->onNoteOnIgnored(", "ignored"),
                            ("synth->getReportHandler3()->onPlayingPolySilenced(", "cuts"),
                            ("synth->reportHandler->onPolyStateChanged(", "starts")]:
        assert marker in code
        code = code.replace(marker, counter + "++; " + marker, 1)
    part.write_text("unsigned ignored=0, cuts=0, starts=0;\n" + code)
    api = src / "c_interface/c_interface.cpp"
    code = api.read_text()
    closing = "void MT32EMU_C_CALL mt32emu_free_context(mt32emu_context data) {"
    assert code.count(closing) == 1
    report = r'''if (data && starts)
        fprintf(stderr, "Meter %u %u %u %u\n", data->partialCount, starts, ignored, cuts);
    '''
    api.write_text("#include <cstdio>\nextern unsigned ignored, cuts, starts;\n" +
                   code.replace(closing, closing + "\n" + report))
    files = [p for p in src.glob("*.cpp") if p.name != "VersionTagging.cpp"]
    files += [api, src / "sha1/sha1.cpp", src / "srchelper/InternalResampler.cpp"]
    files.extend((src / "srchelper/srctools/src").glob("*.cpp"))
    subprocess.run(["g++", "-std=gnu++17", "-O2", "-DNDEBUG", "-fno-use-linker-plugin",
                    "-shared", "-Dmt32emu_EXPORTS", "-DMT32EMU_WITH_INTERNAL_RESAMPLER=1",
                    "-I" + str(src), *files, "-o", temp / "libmt32emu-2.dll"], check=True)


def flight():
    frames = []

    def wait(n, event="0 0 0 0 0"):
        frames.extend([event + "\n"] * n)

    def escape():
        wait(1, "0 0 0 27 1")
        wait(5)
        wait(1, "0 0 0 27 0")
        wait(14)

    def move(x, y):
        wait(1, f"{x} {y} 0 0 0")
        wait(5)

    def click(x, y, delay):
        move(-900, -900)
        move(x * 2, y * 2)
        wait(6, "0 0 1 0 0")
        wait(10 + delay)

    wait(675)
    escape()
    wait(240)
    click(154, 45, 760)  # Strike Commander
    escape()
    wait(170)
    click(148, 58, 140)  # Load game
    click(134, 77, 12)   # Only save in this disposable profile
    click(154, 132, 830)
    move(30, -100)       # Fly Mission
    wait(6, "0 0 1 0 0")
    wait(170)
    escape()
    wait(1090)           # First 13 seconds of Select payload
    return "".join(frames)


def check(temp, args, limit):
    work = temp / str(limit or "default")
    work.mkdir()
    for name in ("SC.CFG", "SCTO1.CFG", "OPTIONS.CFG", "OPTDFLT.CFG", "LILTRE.TRE",
                 "JEMM.OVL", "F1.DAT", "MENU.EXE", "SCCD.EXE", "STRIKE.EXE"):
        shutil.copyfile(args.profile / name, work / name)
    shutil.copyfile(args.save, work / "BASE.SAV")
    (work / "flight-deck.version").touch()
    (work / "FDVIEW.conf").write_text(
        "[dosbox]\nmemsize=16\nmachine=svga_s3\n[cpu]\ncore=auto\ncycles=fixed 26500\n"
        "[sblaster]\nirq=5\n[midi]\nmpu401=intelligent\n[joystick]\njoysticktype=none\n"
        "timed=false\n[autoexec]\n@echo off\nmixer master 70 > nul\nmount c .\n"
        f'imgmount d "{args.profile / "CD.ISO"}" -t iso -fs iso\nc:\nsccd.exe\nexit\n',
        encoding="ascii")
    (work / "smoke.txt").write_text(flight(), encoding="ascii")
    env = dict(os.environ, FD_ROLAND=str(args.roms), SDL_AUDIODRIVER="dummy")
    env.pop("FD_MT32_PARTIALS", None)
    if limit:
        env["FD_MT32_PARTIALS"] = str(limit)
    run = subprocess.run([temp / "Air.exe", "--verify", "--verify-intro", "--original",
                          "--deck", "--profile", work, "--mt32"], env=env, cwd=work,
                         capture_output=True, timeout=180)
    for name in ("SC.CFG", "SCTO1.CFG"):
        assert (work / name).read_bytes() == (args.profile / name).read_bytes()
    assert (work / "BASE.SAV").read_bytes() == args.save.read_bytes()
    assert run.returncode == 0 and b"clipped=0" in run.stdout, run.stdout[-600:]
    match = re.search(rb"Meter (\d+) (\d+) (\d+) (\d+)", run.stderr)
    assert match, run.stderr[-600:]
    partials, starts, ignored, cuts = map(int, match.groups())
    print(f"{partials} partials, {starts} starts, {ignored} ignored, {cuts} forced cuts")
    assert partials == (limit or 96) and not ignored
    return starts, cuts


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("engine", "profile", "save", "roms"):
        parser.add_argument(field, type=lambda arg: Path(arg).resolve(strict=True))
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as folder:
        temp = Path(folder)
        for file in [args.engine / "Air.exe", *args.engine.glob("*.dll")]:
            if file.name.lower() != "libmt32emu-2.dll":
                shutil.copyfile(file, temp / file.name)
        meter(temp)
        old, cuts = check(temp, args, 32)
        new, remaining = check(temp, args, None)
        assert cuts > 0, "No pressure on the synth. Check the save and the route to Fly Mission."
        assert new >= old and remaining == 0
