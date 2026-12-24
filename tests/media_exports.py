"""Offline Linux checks for the installer and Studio. Optional pinned tar.xz fixture."""
from pathlib import Path
import importlib.util, os, sys, tempfile, shutil, subprocess, json
from unittest.mock import patch
ROOT = Path(__file__).resolve().parents[1]
def module(name):
    spec=importlib.util.spec_from_file_location(name, ROOT/"SC-Deck"/(name+".py"))
    m=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m
tools=module("exports")
studio=module("asset_studio")
class Server:
    exports=tools
with tempfile.TemporaryDirectory() as tmp:
    root=tools.ROOT=Path(tmp)
    tools.FOLDER=root/"Media tools"
    # Make this independent of the system FFmpeg, even on a developer PC.
    with patch.dict(os.environ, PATH=""):
        assert not tools.find()
        with patch.object(tools,"supported",return_value=True), patch.object(tools,"fetch",lambda p:p.write_bytes(b"error")):
            try:tools.install()
            except ValueError:pass
            else:raise AssertionError("bad download accepted")
            assert not list(root.iterdir())
        with patch.object(tools,"probe",return_value={"mp3":"existing","mp4":"existing"}),patch.object(shutil,"which",return_value="/usr/bin/ffmpeg"),patch.object(tools,"fetch",side_effect=AssertionError()):
            tools.install()
            assert tools.status()["encoder"]
        with patch.object(subprocess,"run",return_value=subprocess.CompletedProcess([],0,b" A....D libmp3lame test\n V....D libx264 test\n")):
            assert tools.probe("partial")=={"mp3":"partial"}
        if sys.argv[1:]:
            with patch.object(tools,"fetch",lambda p:shutil.copyfile(sys.argv[1],p)):
                kind,data=studio.media(Server(),"enable-exports",root,b"")
            assert json.loads(data)["encoder"]
            assert os.access(tools.FOLDER/"ffmpeg",os.X_OK)
            with patch.object(tools,"fetch",side_effect=AssertionError()):
                tools.install()
            # Encode only silence and a black frame. No game files required.
            pcm=bytes(32000)
            import struct
            wav=struct.pack("<4sI8sIHHIIHH4sI",b"RIFF",len(pcm)+36,b"WAVEfmt ",16,1,2,32000,128000,4,16,b"data",len(pcm))+pcm
            mime,track=studio.media(Server(),"mp3",root,wav)
            assert mime=="audio/mpeg" and len(track)>128
            with (root/"silent.pcm").open("wb") as f:f.write(pcm)
            subprocess.run([tools.find()["mp4"],"-v","error","-f","rawvideo","-s","32x32","-pix_fmt","bgra","-i","pipe:0","-f","s16le","-ar","32000","-ac","2","-i","silent.pcm","-c:v","libx264","-c:a","aac","silent.mp4"],input=bytes(4096),cwd=root,check=True)
            assert b"ftyp" in (root/"silent.mp4").read_bytes()[:24]
            assert not any(p.name.startswith(".exports-") for p in root.iterdir())
            print("Verified private FFmpeg install, second launch, MP3 and H.264/AAC.")
print("Verified missing, partial and existing FFmpeg and corrupt download handling.")
