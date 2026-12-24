"""Build the per-user setup wizard from the exact verified Windows ZIP."""
from pathlib import Path
from zipfile import ZipFile
import hashlib, os, re, subprocess

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'windows' / 'setup'
OBJ = ROOT / 'Build' / 'Setup'

def build(package, version, tests=False):
    fx = Path(os.environ['WINDIR']) / 'Microsoft.NET/Framework64/v4.0.30319'
    OBJ.mkdir(exist_ok=True, parents=True)
    def resource(name, data):
        (OBJ/name).write_bytes(data.encode('utf-8'))
    def digest(data):
        return hashlib.sha256(data).hexdigest()
    match=re.fullmatch(r'(\d+\.\d+\.\d+)(?:-preview\.(\d+))?',version)
    if not match:
        raise ValueError('Invalid release version')
    preview=match[2]
    prefix="Flight Deck Preview "+preview+"/" if preview else "Flight Deck/"
    resource("prefix",prefix)
    # Keep the terminal art identical to the SteamOS installer. Do not run it.
    source = (ROOT/'site/install.sh').read_text('utf-8')
    for key in ('jet','title'):
        art = re.search(key+r' = r"""\n(.*?)"""', source, re.S)[1].rstrip()
        if len(art.splitlines())!=10:
            raise ValueError('Check the Konsole artwork')
        resource('logo' if key=='title' else key, art)
    resource('version.cs', '[assembly:System.Reflection.AssemblyVersion("'+match[1]+'.'+(preview or '0')+'")]\n'
        '[assembly:System.Reflection.AssemblyProduct("Strike Commander - Flight Deck")]\n'
        '[assembly:System.Reflection.AssemblyTitle("Flight Deck Setup")]\n')
    resource('sha',digest(package.read_bytes()))
    with ZipFile(package) as z:
        names = z.namelist()
        if prefix+'Flight Deck.exe' not in names or any(not p.startswith(prefix) or '..' in p.split('/') for p in names):
            raise ValueError('Unexpected Windows package')
        resource('files',''.join(digest(z.read(f))+' '+f[len(prefix):]+'\n' for f in names))
    args = [fx/'csc.exe','/nologo','/optimize+','/codepage:65001','/platform:anycpu',
            '/win32icon:'+str(ROOT/'windows/Badge.ico'), '/r:Microsoft.CSharp.dll',
            '/r:System.IO.Compression.dll','/r:System.Xaml.dll',
            *['/r:'+str(fx/'WPF'/(f+'.dll')) for f in ['PresentationCore','PresentationFramework','WindowsBase']],
            '/resource:'+str(OBJ/'files')+',files']
    args.append('/resource:'+str(ROOT/'Build/Fixer/report.html')+',fixer-report')
    if preview:args.append('/define:PREVIEW')
    sources=[SOURCE/'Kit.cs',ROOT/'windows/Diagnostics.cs',ROOT/'windows/ExportTools.cs',OBJ/'version.cs']
    remove = OBJ/'Uninstall Flight Deck.exe'
    subprocess.run(args+['/target:winexe','/define:REMOVE','/out:'+str(remove)]+sources,check=True)
    output = package.with_name('Flight-Deck-'+version+'-Windows-Setup.exe')
    wizard = args+['/resource:'+str(file)+','+key for key,file in [
        ('prefix',OBJ/'prefix'),('jet',OBJ/'jet'),('logo',OBJ/'logo'),('sha',OBJ/'sha'),('ui',SOURCE/'Setup.xaml'),
        ('uninstall',remove),('kit',package)]]
    sources.append(SOURCE/'Setup.cs')
    if tests:
        probe=OBJ/'Test.exe'
        subprocess.run(wizard+['/target:exe','/main:Test','/out:'+str(probe),ROOT/'tests/Setup.cs']+sources,check=True)
        subprocess.run([probe,OBJ],check=True)
    subprocess.run(wizard+['/target:winexe','/out:'+str(output)]+sources,check=True)
    print(digest(output.read_bytes()),output.name)
    return output
