from pathlib import Path
import subprocess, sys, tempfile
src=Path(sys.argv[1]).resolve()/'mt32emu/src'
zig=sys.argv[2]
assert subprocess.check_output([zig,'version'],text=True).strip()=='0.14.1'
repo=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as work:
    config=(src/'config.h.in').read_text()
    for key,val in [('VERSION','2.8.6'),('VERSION_MAJOR','2'),('VERSION_MINOR','8'),('VERSION_PATCH','6'),('EXPORTS_TYPE','0'),('SHARED_DEFINITION',''),('RUNTIME_VERSION_CHECK','0')]:
        config=config.replace('@libmt32emu_'+key+'@',val)
    (Path(work)/'config.h').write_text(config)
    files=[p for p in sorted(src.glob('*.cpp')) if p.stem not in ('FileStream','SampleRateConverter','VersionTagging')]+[src/'sha1/sha1.cpp']
    subprocess.run([zig,'c++','-target','wasm32-wasi','-mexec-model=reactor','-std=c++17','-O3','-fno-exceptions','-fno-rtti','-fno-sanitize=undefined','-DNDEBUG','-Wl,--strip-all','-I'+work,'-I'+str(src),*files,repo/'tools/munt.cpp','-o',repo/'studio/munt.wasm'],check=True)

opl=Path(sys.argv[3]).resolve()
subprocess.run([zig,'cc','-target','wasm32-wasi','-mexec-model=reactor','-O3','-fno-sanitize=undefined','-DNDEBUG','-Wl,--strip-all','-I'+str(opl),opl/'opl3.c',repo/'tools/opl.c','-o',repo/'studio/opl.wasm'],check=True)
# Provide the exact LGPL library sources, notices, build script and wrappers beside the binaries.
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
with ZipFile(repo/'studio/synth-source.zip','w') as z:
    def include(file,name):
        if file.is_file():z.writestr(ZipInfo(name),file.read_bytes(),compress_type=ZIP_DEFLATED)
    for file in sorted(src.parent.rglob('*')):
        if file.suffix in ('.cpp','.h','.in','.txt','.md','.cmake'):include(file,'munt/'+file.relative_to(src.parent.parent).as_posix())
    for name in ['LICENSE','opl3.c','opl3.h']:include(opl/name,'opl/'+name)
    for name in ['munt.py','opl.c','munt.cpp']:include(repo/'tools'/name,'tools/'+name)
    z.writestr(ZipInfo("BUILD.txt"),"""Asset Studio synth engines. Source code and licences enclosed.
Munt libmt32emu 2.8.6 by the Munt team, LGPL 2.1 or later.
https://github.com/munt/munt/tree/91d2205eb8f2591d177b257b92e2c75f830508de
Nuked OPL3 by Nuke.YKT, LGPL 2.1 or later.
https://github.com/nukeykt/Nuked-OPL3/tree/267ec689abd2792469698a85bec1ebb4d57254ce
Wrappers and build script under LGPL 2.1 or later.
Use Python 3 and Zig 0.14.1. Create the studio directory before running
python tools/munt.py munt /path/to/zig opl
Replace the modules in studio/ and build Flight Deck, or copy both
modules into SC-Deck/Studio to use a modified build in Desktop Mode.
""")
