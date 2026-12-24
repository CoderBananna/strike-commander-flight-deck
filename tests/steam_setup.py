"""Exercise Deck integration against temporary Steam data, without a Steam process."""
import sys, json, os
from unittest.mock import patch
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'SC-Deck'))
import steam_setup as s
import shortcuts, flight

def run():
    with TemporaryDirectory() as tmp:
        root=Path(tmp)
        client=root/"Steam"
        uid="12"
        local=client/"userdata"/uid/"config/localconfig.vdf"
        local.parent.mkdir(parents=True)
        base=(("".join('"'+name+'"\n{\n' for name in s.GAME)+
            '"MySetting"  "keep {this} intact"\n'+'}\n'*len(s.GAME))).encode()
        local.write_bytes(base)
        template=client/"controller_base/templates"
        template.mkdir(parents=True)
        for kind in ("Keyboard","Joystick"):
            for model in ("neptune","ps4","ps5","switch_pro"):
                (template/("SC_Flight_"+kind+"_controller_"+model+".vdf")).write_text("fixture")
        pad=client/"steamapps/common/Steam Controller Configs"/uid/"config/configset_controller_neptune.vdf"
        external=[pad.with_name("configset_controller_"+device+".vdf") for device in ("ps4","ps5","switch_pro")]
        def files():
            return {f:f.read_bytes() for f in client.rglob('*') if f.is_file()}
        def apply(choice,guard=lambda:None,key=""):
            return s.configure(client,uid,root/"state",choice,key=key,guard=guard)
        def blocked():
            raise ValueError("Steam active")
        initial=files()
        for n in [1,3]:
            step=[0]
            def guard():
                step[0]+=1
                if step[0]==n:
                    blocked()
            try:
                apply("digital",guard)
                raise AssertionError()
            except ValueError as e:
                assert 'Steam active' in str(e)
            assert files()==initial
        vdf=local.parent/'shortcuts.vdf'
        marker=root/"state"/uid/"installed.json"
        guide=apply("analogue")
        assert shortcuts.TITLE in guide and "without the Flight Deck fixes" in guide
        assert "SC_Flight_Joystick" in pad.read_text() and local.read_bytes()==base
        rows=shortcuts.parse(vdf.read_bytes())
        assert len(rows)==2 and shortcuts.fields(rows[0][1])[b'appname']==shortcuts.TITLE.encode()
        assert all("SC_Flight_Joystick" in path.read_text() for path in external)
        assert shortcuts.fields(rows[1][1])[b'appname']==shortcuts.STUDIO.encode()
        for i,app in enumerate(("flight","studio")):
            row=shortcuts.fields(rows[i][1])
            assert row[b"icon"].decode()==str(s.ROOT/"Library"/(app+"-icon.png"))
            uid_art=str(int.from_bytes(row[b"appid"],'little'))
            for suffix in s.SUFFIXES:
                ext=".jpg" if (app,suffix)==("flight","_hero") else ".png"
                assert (local.parent/"grid"/(uid_art+suffix+ext)).read_bytes().startswith(b"\xff\xd8" if ext==".jpg" else b"\x89PNG")
        snapshot=files()
        apply("analogue")
        assert snapshot==files()
        apply("digital")
        assert "SC_Flight_Keyboard" in pad.read_text() and local.read_bytes()==base
        assert all("SC_Flight_Keyboard" in path.read_text() for path in external)
        assert len(shortcuts.parse(vdf.read_bytes()))==2
        apply("remove")
        assert files()==initial
        # Another PC's Steam Cloud state may arrive after the first launch.
        apply("analogue")
        for p,device in [(pad,"neptune"),(external[0],"ps4")]:
            p.write_bytes(p.read_bytes().replace(b"SC_Flight_Joystick_",b"SC_Flight_10_"))
            assert "SC_Flight_10_controller_"+device in p.read_text()
        previous={p:p.read_bytes() for p in (pad,external[0])}
        assert "Repaired a legacy" in apply("analogue")
        for p in previous:assert "SC_Flight_Joystick_" in p.read_text()
        apply("digital")
        for p in previous:assert "SC_Flight_Keyboard_" in p.read_text()
        apply("remove")
        for p in previous:
            assert p.read_bytes()==previous[p]
            p.unlink()
        assert files()==initial
        name=shortcuts.TITLE.lower()
        for custom in ['"workshop" "personal"', '"template" "personal.vdf"',
                       '"template" "SC_Flight_10_controller_neptune.vdf" "group" { "a" "b" }']:
            data='"controller_config" { "'+name+'" { '+custom+' } }'
            assert s.cloud_layout(data,name,"neptune","test")== (data,None)
            assert s.controller(data,"SC_Flight_10_controller_neptune.vdf",True,name)==(data,False)
        local.write_bytes(base.replace(b'"MySetting"',b'"LaunchOptions" "my custom setup"\n"MySetting"'))
        pad.write_text('"controller_config"\n{\n "3067110" { "workshop" "custom" }\n}\n')
        foreign=b'\x00shortcuts\x00'+b'\x000\x00'+shortcuts.encode(b'appname',b'Other game')+b'\x00tags\x00\x08\x08\x08\x08'
        vdf.write_bytes(foreign)
        custom=files()
        s.artwork=lambda key,i:(".png",b"test only")
        apply("digital",key="fixture")
        assert "custom" in pad.read_text() and local.read_bytes()==custom[local]
        assert len(list((local.parent/"grid").glob('*.png')))==8
        assert len(shortcuts.parse(vdf.read_bytes()))==3
        apply("remove")
        assert files()==custom
        value=json.dumps("python3 -I /test/flight.py play %command%")
        old,original=s.put_setting(base.decode(),s.GAME,"LaunchOptions",value)
        for edited in (False,True):
            current=old.replace(value,'"personal"') if edited else old
            local.write_bytes(current.encode())
            marker.write_text(json.dumps(dict(value=value,original=original,template='prior.vdf',managed=True,padCreated=True,artwork={})))
            pad.write_bytes(s.controller('"controller_config"\n{\n}\n','prior.vdf',False)[0].encode())
            apply('analogue')
            assert local.read_bytes()==(current.encode() if edited else base)
            assert '3067110' not in pad.read_text()
            apply('remove')
            assert vdf.read_bytes()==foreign
        vdf.write_bytes(b'bad')
        try:
            apply("digital")
            raise AssertionError("Bad shortcut file accepted")
        except ValueError:
            assert vdf.read_bytes()==b'bad'
        proton=client/'steamapps/common/Proton 10.0/proton'
        proton.parent.mkdir(parents=True)
        proton.write_text("fixture")
        proton.chmod(0o755)
        with patch.dict(os.environ,{}):
            cmd=flight.shortcut_command([client],root/'prefix')
            assert os.environ['STEAM_COMPAT_DATA_PATH']==str((root/'prefix').resolve())
            assert flight.rewritten(cmd,root)[0]==str(proton)
    print("Verified shortcut, migration, controller modes, Proton command, other games, art, rollback and removal.")

if __name__=="__main__":
    run()
