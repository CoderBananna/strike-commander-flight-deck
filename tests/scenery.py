"""Check the map table and portable graphics hand-off without a game install."""
from pathlib import Path
import base64
import re
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "SC-Deck"))
import flight
import deck_pads
from unittest.mock import patch

table = (ROOT / "scenery/maps.inc").read_text(encoding="utf-8")
packs = {name: (int(start), int(size)) for name, start, size in
         re.findall(r'\{"([A-Z0-9]+\.PAK)",(\d+),(\d+)\}', table)}
assert len(packs) == 18
assert set(packs) == {"ARENA.PAK"} | {m["pack"] for m in flight.MISSIONS}
for m in flight.MISSIONS:
    assert packs[m["pack"]] == (m["offset"], m["length"])

batch = (flight.ROOT / "FLIGHT.BAT").read_text("ascii").lower()
with tempfile.TemporaryDirectory() as tmp:
    flight.ROOT = top = Path(tmp)
    profile = top / "Test Profile"
    drill = profile / "DRILL12"
    drill.mkdir(parents=True)
    (drill / "FD12.TAG").touch()
    for name in ("CD.ISO", "FLOPPY.ISO", "SC.CFG", "SCTO1.CFG"):
        (profile / name).write_bytes(name.encode())
    flight.CD = flight.digest(profile / "CD.ISO")
    flight.HARD = flight.digest(profile / "FLOPPY.ISO")
    engine = top / "Scenery/Engine"
    engine.mkdir(parents=True)
    exe = engine / "Air.exe"
    exe.write_bytes(b"stand-in")
    (engine.parent / "scenery.sha256").write_text(flight.digest(exe) + " Air.exe\n")
    cmd = ["steam", "proton", "run", "DOSBox.exe", "-conf", "portable.conf", "-exit"]
    hint=profile/"FDHINT.DAT"
    with patch.object(deck_pads,"is_deck",return_value=True):
        assert flight.feedback_flags(profile,True)==123 and flight.display_options(profile)==14
        (profile/"FDLOOK.DAT").unlink()
    with patch.object(deck_pads,"is_deck",return_value=False):
        assert flight.feedback_flags(profile,True)==123 and hint.read_bytes()==b"FCM\x7b"
    assert flight.display_options(profile)==2
    for old in (b"FCM\x00", b"FCM\x27", b"FCL\x81"):
        (profile/"FDLOOK.DAT").unlink()
        hint.write_bytes(old)
        assert flight.feedback_flags(profile,True)==(old[3]&128)|123
        assert hint.read_bytes()==old[:3]+bytes([(old[3]&128)|123])
        hint.write_bytes(old)
        assert flight.feedback_flags(profile,True)==old[3] and hint.read_bytes()==old
    for level in (0,1,2,4,5,6,8,9,10,12,13,14):
        (profile/"FDLOOK.DAT").write_bytes(b"FDG"+bytes([level]))
        with patch.object(deck_pads,"is_deck",return_value=True):
            flight.feedback_flags(profile,True)
        assert flight.display_options(profile)==level
    (profile/"FDLOOK.DAT").write_bytes(b"FDG\x02")
    for bad in (b"",b"BAD!",b"FCM\x04",b"FCM\x20\x00"):
        hint.write_bytes(bad)
        try:flight.feedback_flags(profile)
        except flight.Issue:pass
        else:raise AssertionError(bad)
        assert hint.read_bytes()==bad
    hint.write_bytes(b"FCM"+bytes(1))
    selection = profile / "FD12.SEL"
    hint.write_bytes(b"FCM\x80")
    selection.write_bytes(bytes(1))
    flight.choose_roms=lambda:[]
    try:flight.enhanced_command(cmd,profile,b"dc1")
    except flight.Issue as ex:assert "ROM ZIP" in str(ex)
    else:raise AssertionError("Missing ROMs")
    detect=flight.roland_pair
    for module,slot in [("mt32",0),("cm32l",1)]:
        hint.write_bytes((b"FCL" if module=="cm32l" else b"FCM")+bytes([128]))
        assert flight.sound_choice(profile)==module
        flight.roland_pair=lambda profile:module
        selection.write_bytes(bytes([slot]))
        args=flight.enhanced_command(cmd,profile,b"dc1")
        assert "--"+module in args and ("--sortie" in args)==bool(slot)
        cfg=(profile/"FDVIEW.conf").read_text()
        assert "mixer master 70" in cfg and "mpu401=intelligent" in cfg
    flight.roland_pair=detect
    hint.write_bytes(b"FCM\x7b")
    for option in (6,10,2,14):
        (profile/"FDLOOK.DAT").write_bytes(b"FDG"+bytes([option]))
        args=flight.enhanced_command(cmd,profile,b"ac2")
        assert ("--standard-rumble" in args)==(option==6)
        assert "--weapon-rumble" in args and "--gear-rumble" in args and "--buildings" in args
    hint.write_bytes(b"FCM"+bytes(1))
    for i, route in enumerate(("dc", "df", "ac", "af", "fc", "ff"), 1):
        for j in (1, 2):
            request = route + str(j)
            assert f"if errorlevel {j*16+i} goto send{request}" in batch
            assert f"echo {request}>fdgo.req" in batch
            for choice in (0, 1, 76, 77, 78, 153):
                selection.write_bytes(bytes([choice]))
                args = flight.enhanced_command(cmd, profile, request.encode()+b"\r\n")
                for mask in range(128):
                    if mask==4:continue
                    if mask&4 and j==2:continue
                    hint.write_bytes(b"FCM"+bytes([mask]))
                    test=flight.enhanced_command(cmd, profile, request.encode())
                    for bit,flag in [(1,"--cm-hud"),(2,"--cm-rumble"),(4,"--original"),(8,"--weapon-rumble"),(16,"--damage-rumble"),(32,"--burner-rumble"),(64,"--landing-rumble"),(64,"--gear-rumble")]:
                        assert (flag in test)==bool(mask&bit)
                hint.write_bytes(b"FCM"+bytes(1))
                assert args[:7] == cmd[:-4] + [str(exe), "--deck", "--profile", flight.winpath(profile)]
                assert ("--buildings" in args) == (j == 2)
                assert ("--floppy" in args) == (route[1] == "f")
                assert ("--stick" in args) == (route[0] != "d")
                assert ("--full-roll" in args) == (route[0] == "f")
                boot = (profile / "FDVIEW.conf").read_text("ascii")
                assert ("FLOPPY.ISO" in boot) == (route[1] == "f")
                assert ("joysticktype=2axis" in boot) == (route[0] != "d")
                assert "cycles=fixed 26500" in boot
                slot = choice % 77
                assert ("cd DRILL12" in boot) == bool(slot)
                assert ("ai12.exe" if choice >= 77 else "sortie.exe" if slot else "sccd.exe") in boot
                if slot:
                    m = flight.MISSIONS[slot-1]
                    assert (drill / "OP2MISN.IFF").read_bytes() == base64.b64decode(m["stores"])
                    assert (drill / "SC.CFG").read_bytes() == (b"SC.CFG" if m["page"] else b"SCTO1.CFG")

    def refused(data, request=b"dc1"):
        selection.write_bytes(data)
        try:
            flight.enhanced_command(cmd, profile, request)
        except flight.Issue:
            return
        raise AssertionError("Unexpected launch")
    for data in (b"", b"\x9a", b"01", b"\xff"):
        refused(data)
    for request in (b"ab1", b"dc0", b"df1\nexit"):
        refused(b"\0", request)
    exe.write_bytes(b"changed")
    refused(b"\0")
print("OK  18 maps, 72 portable launches, malformed choices and changed runtime")

