"""Build the Test 11 offline updater for stable and the ten earlier tests.
Run tools/package.py --zip-only first. Put the 2.1.1, Test 2, Test 3, Test 4, Test 5, Test 6, Test 7, Test 8, Test 9 and Test 10 Deck ZIPs in dist.
The two payloads only contain changed files, source and Setup.sh.
"""
from pathlib import Path
import zipfile, io, hashlib, base64, sys, subprocess
# Reproduce the archived Preview 11 installer with its original manager.
# Stable releases use site/install.sh and tools/package.py directly.
source=subprocess.check_output(['git','show','c7e73bee1f274cc2b7411a50492c2577bffcad35:site/install.sh']).decode('utf8')
# Both ZIP installs and web installs get the same offline manager. Previous
# one-line installs already have these files outside the stable ZIP, so
# regenerate them with install_manager rather than treating them as extras.
manager=source.split("<<'FLIGHT_DECK_PYTHON'\n")[1].split('\nFLIGHT_DECK_PYTHON')[0]
stable=Path('dist/Flight-Deck-2.1.1-Steam-Deck.zip')
preview=Path('dist/Flight-Deck-2.1.2-preview.11-Steam-Deck.zip')
def sha(b):return hashlib.sha256(b).hexdigest()
assert sha(stable.read_bytes())=='c52d27a5df560026f667dd9da98157c44585340b1c055687fd0e67472a6fef83'
with zipfile.ZipFile(stable) as base, zipfile.ZipFile(preview) as trial:
 assert set(base.namelist())<=set(trial.namelist())
 keys=sorted(k for k in trial.namelist() if k=='SC-Deck/Setup.sh' or k not in base.namelist() or base.read(k)!=trial.read(k))
 for name in ('Manage Flight Deck.sh','.flight-deck-manager.py'):
  keys.remove('SC-Deck/'+name)
 assert trial.read('SC-Deck/.flight-deck-manager.py')==manager.encode()
 assert set(keys)-set(base.namelist())=={'SC-Deck/Library/'+name+'-'+kind+('.jpg' if (name,kind)==('flight','hero') else '.png') for name in ('studio','flight') for kind in ('portrait','header','hero','icon','logo')}|{'SC-Deck/library.js','SC-Deck/deck_pads.py','SC-Deck/roland_helper.py','SC-Deck/Roland setup.sh','SC-Deck/exports.py','SC-Deck/Scenery/Source/countermeasures.h','SC-Deck/Scenery/Source/roland.h','SC-Deck/Scenery/Source/Cinema.cpp','SC-Deck/Scenery/Source/grip.h','SC-Deck/Scenery/Engine/Cinema.exe'}|{'SC-Deck/Studio/'+n for n in ('music.js','music.css','media.js','theatre.js','player.js','score.js','munt.wasm','opl.wasm','synth-source.zip')}
 old={k[8:]:base.read(k) for k in keys if k in base.namelist()}
 parts={k[8:]:trial.read(k) for k in keys}
 assert sha(parts['Steering/SDL.dll']).encode() in parts['flight.py']
# The first preview used the same driver. Check its exact source and menu.
first=old.copy()
for key in ('Steering/SDL.dll','Steering/SDL-source.zip'):
 first[key]=parts[key]
for key in ('flight.py','DECK.COM'):
 first[key]=subprocess.check_output(['git','show','41b1e55eb5142a0caba07f582d3db66b35e89ae2:SC-Deck/'+key])
previous=Path('dist/Flight-Deck-2.1.2-preview.2-Steam-Deck.zip')
assert sha(previous.read_bytes())=='f2bbaaad0bd85cf3ba1698c6bf434c6a8936142745429aa28e176ff11e006e68'
with zipfile.ZipFile(previous) as prior:
 second={k:prior.read('SC-Deck/'+k) for k in parts if 'SC-Deck/'+k in prior.namelist()}
previous3=Path('dist/Flight-Deck-2.1.2-preview.3-Steam-Deck.zip')
assert sha(previous3.read_bytes())=='a4723ba4afcccfe499d9a750ac255eae4b2aaee41182b77744979201fda95870'
with zipfile.ZipFile(previous3) as prior:
 third={k:prior.read('SC-Deck/'+k) for k in parts if 'SC-Deck/'+k in prior.namelist()}
previous4=Path('dist/Flight-Deck-2.1.2-preview.4-Steam-Deck.zip')
assert sha(previous4.read_bytes())=='714193b9c6a8b34db15418d84a5af2297819b4077c57176c476840c811d46a21'
with zipfile.ZipFile(previous4) as prior:
 fourth={k:prior.read('SC-Deck/'+k) for k in parts if 'SC-Deck/'+k in prior.namelist()}
previous5=Path('dist/Flight-Deck-2.1.2-preview.5-Steam-Deck.zip')
assert sha(previous5.read_bytes())=='f30999ff0f6c5696bdc780b82ada0a49fd59f000bc78a866a6462ca512befdb6'
with zipfile.ZipFile(previous5) as prior:
 fifth={k:prior.read('SC-Deck/'+k) for k in parts if 'SC-Deck/'+k in prior.namelist()}
previous6=Path('dist/Flight-Deck-2.1.2-preview.6-Steam-Deck.zip')
assert sha(previous6.read_bytes())=='bc848fa8f2c0ff03a385341ef0edff5251334042e83ac22386266355ab56a028'
with zipfile.ZipFile(previous6) as prior:
 sixth={k:prior.read('SC-Deck/'+k) for k in parts if 'SC-Deck/'+k in prior.namelist()}
previous7=Path('dist/Flight-Deck-2.1.2-preview.7-Steam-Deck.zip')
assert sha(previous7.read_bytes())=='96f198b82dd187e3b0e159b68e1bdbcb8cbc07f38617bac736bb57a5eb974a69'
with zipfile.ZipFile(previous7) as prior:
 seventh={k:prior.read('SC-Deck/'+k) for k in parts if 'SC-Deck/'+k in prior.namelist()}
previous8=Path('dist/Flight-Deck-2.1.2-preview.8-Steam-Deck.zip')
assert sha(previous8.read_bytes())=='ae3811948c3cbd42d398e078e9c1333e1f7c5f8b1cd7de9dc50851e584797667'
with zipfile.ZipFile(previous8) as prior:
 eighth={k:prior.read('SC-Deck/'+k) for k in parts if 'SC-Deck/'+k in prior.namelist()}
previous9=Path('dist/Flight-Deck-2.1.2-preview.9-Steam-Deck.zip')
assert sha(previous9.read_bytes())=='84dc7b09ee0f9e8ef0cecf444ef981da503500981634d8cb7ca30ccda016159d'
with zipfile.ZipFile(previous9) as prior:
 ninth={k:prior.read('SC-Deck/'+k) for k in parts if 'SC-Deck/'+k in prior.namelist()}
previous10=Path('dist/Flight-Deck-2.1.2-preview.10-Steam-Deck.zip')
assert sha(previous10.read_bytes())=='c9a33a95be3f798e11343e7c3d175d66c513e396869dd7bcd22cea912fbb5f5d'
with zipfile.ZipFile(previous10) as prior:
 tenth={k:prior.read('SC-Deck/'+k) for k in parts if 'SC-Deck/'+k in prior.namelist()}
first['steam_setup.py']=tenth['steam_setup.py']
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
# Flight Deck 2.1.2 TEST 11. Reversible update for 2.1.1 and all ten previous tests.
# Finish your flight and leave Steam running. Run again to return to 2.1.1.
# Two ZIPs below contain just the changed kit files, source and Setup.sh.
# The normal SteamOS maintenance script remains in your SC-Deck folder.
'''+source[source.index('install_flight_deck() ('):]
source=source.replace('INSTALLER_SOURCE=sys.stdin.read(); exec(compile(INSTALLER_SOURCE,','PREVIEW_SOURCE=sys.stdin.read(); exec(compile(PREVIEW_SOURCE,')
source=source[:source.index('def download(path):')]+source[source.index('def unpack(archive, folder):'):]
a=source.index('def action_for(version, dest=None):')
b=source.index('\ndef offer_exports(',a+10)
source=source[:a]+'''def action_for(version,dest):
    name=preview_version(dest)
    label="Return to stable 2.1.1" if name=="2.1.2 TEST 11" else "Install Preview 11"
    options=[("update",label)]
    if name=="2.1.2 TEST 11":
        options.append(("exports","Enable MP3 and MP4 exports"))
    options.extend([("uninstall","Uninstall Flight Deck..."),("exit","Exit without changes")])
    return choose("Flight Deck   /   Preview 11\\nInstalled "+name+"   /   Updates keep a dated backup.",options)
'''+source[b:]
source=source.replace('action = action_for(version,dest) if version is not None else "install"', 'action = action_for(version,dest)')
source=source.replace('log("TASK", "Update Flight Deck"+version+" to the latest release from GitHub.", 33)','log("TASK", "Switch Flight Deck builds from"+version+" using the offline package.", 33)')
source=source.replace('            download(archive)','            rollback=prepare_preview(dest,archive)')
source=source.replace('                unpack(archive,staged)','''                unpack(archive,staged)
                if rollback:
                    # Remove only verified preview files in the staged copy.
                    for relative,stable_hash in known_files["2.1.1"].items():
                        if stable_hash is not None:continue
                        extra=staged/relative
                        require(hashlib.sha256(extra.read_bytes()).hexdigest()==known_files["2.1.2 TEST 11"][relative], "Source changed.")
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
    rollback=previous=="2.1.2 TEST 11"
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
section+='INSTALLER_SOURCE='+repr(manager)+'\n'
section+='known_files='+repr({'2.1.1':hashes(old),'2.1.2 TEST 1':hashes(first),'2.1.2 TEST 2':hashes(second),'2.1.2 TEST 3':hashes(third),'2.1.2 TEST 4':hashes(fourth),'2.1.2 TEST 5':hashes(fifth),'2.1.2 TEST 6':hashes(sixth),'2.1.2 TEST 7':hashes(seventh),'2.1.2 TEST 8':hashes(eighth),'2.1.2 TEST 9':hashes(ninth),'2.1.2 TEST 10':hashes(tenth),'2.1.2 TEST 11':hashes(parts)})+'\npayloads={\n'
for rollback,dst in [(False,parts),(True,old)]:
 blob=pack(dst)
 section+=repr(rollback)+': ('+repr(sha(blob))+',b"""\n'+base64.encodebytes(blob).decode()+'"""),\n'
section+='}\n'
source=source.replace('if __name__ == "__main__":',section+'\nif __name__ == "__main__":')
# The preview builds on the system installer, not a custom profile copier.
output=Path(sys.argv[1]) if len(sys.argv)>1 else Path('dist/Flight-Deck-Preview-11.sh')
compile(source.split("<<'FLIGHT_DECK_PYTHON'\n",1)[1].split('\nFLIGHT_DECK_PYTHON')[0],'preview','exec')
assert 'def action_for(version,dest)' in source and 'def preview_version' in source
output.write_text(source,encoding='utf8',newline='\n')
print(output.resolve(),output.stat().st_size,sha(output.read_bytes()))
