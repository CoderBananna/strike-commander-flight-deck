"""Exercise Desktop Mode imports and deletion using dummy data, never real ROMs."""
import hashlib
import importlib.util
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import zipfile

base = Path(__file__).resolve().parents[1]/"SC-Deck"
spec = importlib.util.spec_from_file_location("helper",base/"roland_helper.py")
helper = importlib.util.module_from_spec(spec)
spec.loader.exec_module(helper)
flight = helper.flight
rom = [bytes([n])*size for n,size in enumerate((65536,524288,131072,1048576))]
keys = [hashlib.sha256(data).hexdigest() for data in rom]
flight.ROLAND_PAIRS = (("mt32","test",*keys[:2]), ("cm32l","test",*keys[2:]))


def run(profile, src, answer):
    prompts=[]
    def reply(kind, text):
        prompts.append((kind, text))
        if kind=="source":return "folder"
        if kind=="folder":return str(src)
        if kind=="choose":
            assert "Copied and verified" in text
            return "delete" if answer else "keep"
        if kind=="confirm":
            assert "loose.rom" in text and "ignored.rom" not in text and "test.zip" not in text
            assert str(profile/"Roland") not in text
            return "delete" if answer=="delete" else ""
        return ""
    with patch.object(helper,"dialog",reply):
        helper.run(profile)
    return [kind for kind,_ in prompts]


for action in ("","cancel","delete"):
    with TemporaryDirectory() as tmp:
        src=Path(tmp)/"Originals & archives"
        folder=src/"my MT-32"
        folder.mkdir(parents=True)
        profile=Path(tmp)/"SC-Deck/profile"
        profile.mkdir(parents=True)
        loose=folder/"loose.rom"
        pcm=folder/"SAMPLE v1.ROM"
        loose.write_bytes(rom[0])
        pcm.write_bytes(rom[1])
        (folder/"ignored.rom").write_bytes(b"B"*65536)
        (folder/"duplicate.ROM").write_bytes(rom[1])
        with zipfile.ZipFile(src/"test.zip","w") as z:
            z.writestr("CM/c.rom",rom[2])
            z.writestr("CM/p.rom",rom[3])
            z.writestr("notes.txt","Do not delete")
        zip_profile=Path(tmp)/"single"
        zip_profile.mkdir()
        with patch.object(helper,"dialog",side_effect=["files",str(src/"test.zip"),""]):
            helper.run(zip_profile)
        assert flight.roland_files(zip_profile,"cm32l") and not flight.roland_files(zip_profile,"mt32")
        prompts=run(profile,src,action)
        assert ("confirm" in prompts)==bool(action)
        assert all(helper.installed(profile).values())
        assert (src/"test.zip").exists() and (folder/"ignored.rom").exists()
        assert loose.exists()==(action!="delete") and pcm.exists()==loose.exists()
        assert (folder/"duplicate.ROM").exists()
        assert run(profile,src,"delete")==["source","folder","info"]
        assert loose.exists()==(action!="delete")

for changed in ("source","destination"):
    with TemporaryDirectory() as tmp:
        profile=Path(tmp)/"profile"
        profile.mkdir()
        src=Path(tmp)/"original"
        src.mkdir()
        control=src/"first.rom"
        pcm=src/"second.rom"
        control.write_bytes(rom[0])
        assert helper.copy_pairs(src,profile)==([],[])
        pcm.write_bytes(rom[1])
        added, files=helper.copy_pairs(src,profile)
        assert added==["mt32"] and len(files)==2
        (pcm if changed=="source" else profile/"Roland/MT32_PCM.ROM").write_bytes(b"changed")
        try:helper.remove_originals(profile,files)
        except flight.Issue:pass
        else:raise AssertionError("Changed file accepted")
        assert control.exists() and pcm.exists()
print("Verified loose pairs, versioned names, mixed ZIP, keep, cancel, delete, duplicates and changed files.")
