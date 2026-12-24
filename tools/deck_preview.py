"""Build a reversible trial for 2.1.1. Run from the repo root with
python tools/deck_preview.py PORTABLE_DRIVER_BUILD_DIR [OUTPUT.sh]
The verified 2.1.1 release ZIP must be under dist.
"""
from pathlib import Path
import zipfile, io, hashlib, base64, sys
d=Path('SC-Deck')
source=Path('site/install.sh').read_text('utf8')
stable=Path('dist/Flight-Deck-2.1.1-Steam-Deck.zip')
def sha(b):return hashlib.sha256(b).hexdigest()
assert sha(stable.read_bytes())=='c52d27a5df560026f667dd9da98157c44585340b1c055687fd0e67472a6fef83'
parts={}
for key in ['DECK.COM','flight.py','steam_setup.py','Steering/SDL.dll','Steering/SDL-source.zip','Setup.sh']:
 p=(Path(sys.argv[1])/Path(key).name if key.startswith('Steering/') else d/key)
 parts[key]=p.read_bytes()
assert sha(parts['Steering/SDL.dll']).encode() in parts['flight.py']
with zipfile.ZipFile(stable) as kit:
 old={key:kit.read('SC-Deck/'+key) for key in parts}
def pack(items):
 b=io.BytesIO()
 with zipfile.ZipFile(b,'w') as z:
  for k,v in items.items():
   info=zipfile.ZipInfo('SC-Deck/'+k)
   info.create_system=3
   info.external_attr=(0o100755 if k.endswith('.sh') else 0o100644)<<16
   z.writestr(info,v,compress_type=zipfile.ZIP_DEFLATED)
 return b.getvalue()
# Re-use the stable installer's staged copy, Steam pause, integration, save
# verification and backup. Restrict the menu to installing or reversing this trial.
source='''#!/usr/bin/env bash
# Flight Deck 2.1.2 TEST 1. Offline, reversible update for 2.1.1 only.
# Finish your flight and leave Steam running. Run again to return to 2.1.1.
# Two ZIPs below contain just the changed kit files, source and Setup.sh.
# The normal SteamOS maintenance script remains in your SC-Deck folder.
'''+source[source.index('install_flight_deck() ('):]
source=source.replace('INSTALLER_SOURCE=sys.stdin.read(); exec(compile(INSTALLER_SOURCE,','PREVIEW_SOURCE=sys.stdin.read(); exec(compile(PREVIEW_SOURCE,')
source=source[:source.index('def download(path):')]+source[source.index('def unpack(archive, folder):'):]
a=source.index('def action_for(version):')
b=source.index('\ndef nothing_running():',a+10)
source=source[:a]+'''def action_for(version):
    require(version in (" v2.1.1"," v2.1.2"),"This trial needs Flight Deck 2.1.1 or its controls preview.")
    label="Try the Deck controls preview" if version==" v2.1.1" else "Return to stable 2.1.1"
    return choose("Flight Deck   /   Controller test 1\\nInstalled"+version+"   /   Your current folder will be backed up.",
                  [("update", label), ("exit","Exit without changes")])
'''+source[b:]
source=source.replace('action = action_for(version) if version is not None else "install"','action = action_for(version)')
source=source.replace('log("TASK", "Update Flight Deck"+version+" to the latest release from GitHub.", 33)','log("TASK", "Switch Flight Deck controls from"+version+" using the offline package.", 33)')
source=source.replace('            download(archive)','            prepare_preview(dest,archive)')
source=source.replace('                unpack(archive,staged)','''                unpack(archive,staged)
                # Replace only verified support files in the staged profile.
                # This allows the original 2.1.1 verifier to check a downgrade.
                for relative,part in replacements.items():
                    shutil.copyfile(staged/part,staged/"profile"/relative)''')
section='''
import base64
replacements={"DECK.COM":"DECK.COM","DOSBOX/SDL.dll":"Steering/SDL.dll"}
def prepare_preview(dest,archive):
    previous=installed_version(dest)
    require(previous in payloads,"Incompatible version.")
    known,digest,data=payloads[previous]
    for name,expected in known.items():
        path=dest/name
        require(path.is_file() and not path.is_symlink() and hashlib.sha256(path.read_bytes()).hexdigest()==expected,
                "This copy doesn't match the expected build. No changes made. Check "+name)
    for relative,part in replacements.items():
        path=dest/"profile"/relative
        require(path.is_file() and not path.is_symlink() and hashlib.sha256(path.read_bytes()).hexdigest()==known[part],
                "Unexpected profile file. No changes made. Check "+relative)
    buf=base64.b64decode(data)
    require(hashlib.sha256(buf).hexdigest()==digest, "The offline package is incomplete.")
    with archive.open("xb") as f:f.write(buf)
payloads={
'''
for v,src,dst in [(' v2.1.1',old,parts),(' v2.1.2',parts,old)]:
 blob=pack(dst)
 section+=repr(v)+': ('+repr({k:sha(b) for k,b in src.items()})+','+repr(sha(blob))+',b"""\n'+base64.encodebytes(blob).decode()+'"""),\n'
section+='}\n'
source=source.replace('if __name__ == "__main__":',section+'\nif __name__ == "__main__":')
# The preview builds on the system installer, not a custom profile copier.
output=Path(sys.argv[2]) if len(sys.argv)>2 else Path('dist/Flight-Deck-Controls-Test-1.sh')
compile(source.split("<<'FLIGHT_DECK_PYTHON'\n",1)[1].split('\nFLIGHT_DECK_PYTHON')[0],'preview','exec')
output.write_text(source,encoding='utf8',newline='\n')
print(output.resolve(),output.stat().st_size,sha(output.read_bytes()))
