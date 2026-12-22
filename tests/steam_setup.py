"""Exercise Deck integration against temporary Steam data, without a Steam process."""
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'SC-Deck'))
import steam_setup as s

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
            (template/("SC_Flight_"+kind+"_controller_neptune.vdf")).write_text("fixture")
        pad=client/"steamapps/common/Steam Controller Configs"/uid/"config/configset_controller_neptune.vdf"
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
        apply("analogue")
        assert "SC_Flight_Joystick" in pad.read_text() and "%command%" in local.read_text()
        snapshot=files()
        apply("analogue")
        assert snapshot==files()
        apply("digital")
        assert "SC_Flight_Keyboard" in pad.read_text() and local.read_text().count("LaunchOptions")==1
        apply("remove")
        assert files()==initial
        local.write_bytes(base.replace(b'"MySetting"',b'"LaunchOptions" "my custom setup"\n"MySetting"'))
        try:
            apply("digital")
            raise AssertionError()
        except ValueError as e:
            assert "Custom Steam" in str(e)
        pad.write_text('"controller_config"\n{\n "3067110" { "workshop" "custom" }\n}\n')
        local.write_bytes(base.replace(b'"MySetting"',b'"LaunchOptions" ""\n"MySetting"'))
        custom=files()
        s.artwork=lambda key,i:(".png",b"test only")
        apply("digital",key="fixture")
        assert "custom" in pad.read_text()
        assert len(list((local.parent/"grid").glob('*.png')))==4
        apply("remove")
        assert files()==custom
    print("Verified Steam Deck presets, no duplicates, custom options, art, rollback and removal.")

if __name__=="__main__":
    run()
