"""Build the Test 4 offline updater for stable and the three earlier tests.
Run tools/package.py --zip-only first. Put the 2.1.1, Test 2 and Test 3 Deck ZIPs in dist.
The two payloads only contain changed files, source and Setup.sh.
"""
from pathlib import Path
import zipfile, io, hashlib, base64, sys, subprocess
source=Path('site/install.sh').read_text('utf8')
stable=Path('dist/Flight-Deck-2.1.1-Steam-Deck.zip')
preview=Path('dist/Flight-Deck-2.1.2-preview.4-Steam-Deck.zip')
def sha(b):return hashlib.sha256(b).hexdigest()
assert sha(stable.read_bytes())=='c52d27a5df560026f667dd9da98157c44585340b1c055687fd0e67472a6fef83'
with zipfile.ZipFile(stable) as base, zipfile.ZipFile(preview) as trial:
 assert set(base.namelist())<=set(trial.namelist())
 keys=sorted(k for k in trial.namelist() if k=='SC-Deck/Setup.sh' or k not in base.namelist() or base.read(k)!=trial.read(k))
 assert set(keys)-set(base.namelist())=={'SC-Deck/Scenery/Source/countermeasures.h'}
 old={k[8:]:base.read(k) for k in keys if k in base.namelist()}
 parts={k[8:]:trial.read(k) for k in keys}
 assert sha(parts['Steering/SDL.dll']).encode() in parts['flight.py']
# The first preview used the same driver. Check its exact source and menu.
first=old.copy()
for key in ('Steering/SDL.dll','Steering/SDL-source.zip','steam_setup.py'):
 first[key]=parts[key]
for key in ('flight.py','DECK.COM'):
 first[key]=subprocess.check_output(['git','show','41b1e55eb5142a0caba07f582d3db66b35e89ae2:SC-Deck/'+key])
previous=Path('dist/Flight-Deck-2.1.2-preview.2-Steam-Deck.zip')
assert sha(previous.read_bytes())=='f2bbaaad0bd85cf3ba1698c6bf434c6a8936142745429aa28e176ff11e006e68'
with zipfile.ZipFile(previous) as prior:
 second={k:prior.read('SC-Deck/'+k) for k in parts}
previous3=Path('dist/Flight-Deck-2.1.2-preview.3-Steam-Deck.zip')
assert sha(previous3.read_bytes())=='a4723ba4afcccfe499d9a750ac255eae4b2aaee41182b77744979201fda95870'
with zipfile.ZipFile(previous3) as prior:
 third={k:prior.read('SC-Deck/'+k) for k in parts}
def hashes(files):
 return {k:sha(files[k]) if k in files else None for k in parts}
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
# Flight Deck 2.1.2 TEST 4. Reversible update for 2.1.1 and all three previous tests.
# Finish your flight and leave Steam running. Run again to return to 2.1.1.
# Two ZIPs below contain just the changed kit files, source and Setup.sh.
# The normal SteamOS maintenance script remains in your SC-Deck folder.
'''+source[source.index('install_flight_deck() ('):]
source=source.replace('INSTALLER_SOURCE=sys.stdin.read(); exec(compile(INSTALLER_SOURCE,','PREVIEW_SOURCE=sys.stdin.read(); exec(compile(PREVIEW_SOURCE,')
source=source[:source.index('def download(path):')]+source[source.index('def unpack(archive, folder):'):]
a=source.index('def action_for(version):')
b=source.index('\ndef nothing_running():',a+10)
source=source[:a]+'''def action_for(version,dest):
    name=preview_version(dest)
    label="Return to stable 2.1.1" if name=="2.1.2 TEST 4" else "Try damage rumble (Preview 4)"
    return choose("Flight Deck   /   Damage rumble\\nInstalled "+name+"   /   Your current folder will be backed up.",
                  [("update", label), ("exit","Exit without changes")])
'''+source[b:]
source=source.replace('action = action_for(version) if version is not None else "install"','action = action_for(version,dest)')
source=source.replace('log("TASK", "Update Flight Deck"+version+" to the latest release from GitHub.", 33)','log("TASK", "Switch Flight Deck builds from"+version+" using the offline package.", 33)')
source=source.replace('            download(archive)','            rollback=prepare_preview(dest,archive)')
source=source.replace('                unpack(archive,staged)','''                unpack(archive,staged)
                if rollback:
                    # Only present from Test 2 onwards. Remove it in the staged copy.
                    extra=staged/"Scenery/Source/countermeasures.h"
                    require(hashlib.sha256(extra.read_bytes()).hexdigest()==known_files["2.1.2 TEST 4"]["Scenery/Source/countermeasures.h"], "Source changed.")
                    extra.unlink()
                # Replace only verified support files in the staged profile.
                # This allows the original 2.1.1 verifier to check a downgrade.
                for relative,part in replacements.items():
                    shutil.copyfile(staged/part,staged/"profile"/relative)''')
section='''
import base64
replacements={"DECK.COM":"DECK.COM","DOSBOX/SDL.dll":"Steering/SDL.dll"}
def preview_version(dest):
    script=dest/"flight.py"
    require(script.is_file() and not script.is_symlink(), "Install Flight Deck 2.1.1 first.")
    digest=hashlib.sha256(script.read_bytes()).hexdigest()
    for version,files in known_files.items():
        if files["flight.py"]==digest:return version
    raise RuntimeError("Use a verified 2.1.1 installation or an earlier 2.1.2 preview. No changes made.")
def prepare_preview(dest,archive):
    previous=preview_version(dest)
    known=known_files[previous]
    rollback=previous=="2.1.2 TEST 4"
    digest,data=payloads[rollback]
    for name,expected in known.items():
        path=dest/name
        if expected is None:
            require(not path.exists() and not path.is_symlink(),"Unexpected extra file: "+name)
            continue
        require(path.is_file() and not path.is_symlink() and hashlib.sha256(path.read_bytes()).hexdigest()==expected,
                "This copy doesn't match the expected build. No changes made. Check "+name)
    for relative,part in replacements.items():
        path=dest/"profile"/relative
        require(path.is_file() and not path.is_symlink() and hashlib.sha256(path.read_bytes()).hexdigest()==known[part],
                "Unexpected profile file. No changes made. Check "+relative)
    buf=base64.b64decode(data)
    require(hashlib.sha256(buf).hexdigest()==digest, "The offline package is incomplete.")
    with archive.open("xb") as f:f.write(buf)
    return rollback
'''
section+='known_files='+repr({'2.1.1':hashes(old),'2.1.2 TEST 1':hashes(first),'2.1.2 TEST 2':hashes(second),'2.1.2 TEST 3':hashes(third),'2.1.2 TEST 4':hashes(parts)})+'\npayloads={\n'
for rollback,dst in [(False,parts),(True,old)]:
 blob=pack(dst)
 section+=repr(rollback)+': ('+repr(sha(blob))+',b"""\n'+base64.encodebytes(blob).decode()+'"""),\n'
section+='}\n'
source=source.replace('if __name__ == "__main__":',section+'\nif __name__ == "__main__":')
# The preview builds on the system installer, not a custom profile copier.
output=Path(sys.argv[1]) if len(sys.argv)>1 else Path('dist/Flight-Deck-Preview-4.sh')
compile(source.split("<<'FLIGHT_DECK_PYTHON'\n",1)[1].split('\nFLIGHT_DECK_PYTHON')[0],'preview','exec')
assert 'def action_for(version,dest)' in source and 'def preview_version' in source
output.write_text(source,encoding='utf8',newline='\n')
print(output.resolve(),output.stat().st_size,sha(output.read_bytes()))
