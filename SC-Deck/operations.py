"""Offline desktop companions for the portable DOS menu. Python standard library."""
import base64,hashlib,json,os,re,shutil,struct,subprocess,sys,webbrowser
from pathlib import Path
ROOT=Path(__file__).resolve().parent
PROFILE=ROOT/'profile'
BOOK='bed059d0dceaa96af0d9a7fa62417f49d6cb5193061a42d630bd35fac7b3cf62'

def device():
    try:
        if os.name=='nt':
            text=subprocess.check_output(['powershell.exe','-NoProfile','-Command',
                'Get-CimInstance Win32_PnPEntity -Filter "ConfigManagerErrorCode=0" | ForEach-Object {$_.PNPDeviceID+" "+$_.Name}'],
                timeout=6,creationflags=subprocess.CREATE_NO_WINDOW).decode(errors='ignore')
        else:
            devices=Path('/proc/bus/input/devices').read_text(errors='ignore')
            # Steam Input may add a virtual Xbox pad on top of the real device.
            text='\n'.join(d for d in devices.split('\n\n')
                           if 'steam virtual' not in d.lower() and '/devices/virtual/input/' not in d)
        for name,pattern in [('triton',r'(?:28de.*?)(?:pid_|product=)(?:130[0-9a-f]|12d[0-9a-f])|triton'),
            ('steamcontroller_gordon',r'28de.*?(?:pid_|product=)(?:1102|1106|1142)|gordon'),
            ('xbox360',r'045e.*?(?:pid_|product=)(?:028e|028f|0719)|xbox 360'),
            ('xboxone',r'xbox|x-box|xinput|045e.*?(?:pid_|product=)(?:02d1|02dd|02e[03a]|02f[df]|0b[012][0-9a-f])'),
            ('neptune',r'steam deck|neptune|28de.*?(?:pid_|product=)120[5-9]')]:
            if re.search(pattern,text,re.I):return name
    except (OSError,subprocess.SubprocessError):pass
    return 'triton' if os.name=='nt' else 'neptune'

def create_pilot(folder,label,first,last,call,values,base=None):
    if not folder.is_dir() or folder.is_symlink() or not (folder/'BUILD.TXT').is_file():
        raise ValueError("Run Setup.sh first.")
    if not label.strip() or len(label)>80: raise ValueError('Choose a save name up to 80 characters.')
    if base is None:
        buf=bytearray(597)
        buf[:11]=b'SCB1.22\x00\x01\xff\x14'
        for k in (386,388,390,392,592):buf[k]=1
        buf[391]=4
        struct.pack_into('<H',buf,393,3350)
        struct.pack_into('<I',buf,397,1500)
        struct.pack_into('<22H',buf,413,1,30,6,1,11,27,1,12,18,1,22,13,1,16,17,1,19,16,1,33,48,1)
        buf[580:587]=b'\1'*7
    else:
        if base.is_symlink() or base.parent!=folder or base.suffix.lower()!='.sav':raise ValueError('Invalid base pilot.')
        buf=bytearray(base.read_bytes())
        if len(buf)!=597 or buf[:7]!=b'SCB1.22':raise ValueError('Unsupported save format.')
    for pos,name in zip((457,477,497),(last,first,call)):
        if not re.fullmatch(r"[ A-Za-z0-9.'_-]{1,19}",name.strip()):raise ValueError('Use 1 to 19 ASCII letters, digits or simple punctuation per pilot field.')
        buf[pos:pos+20]=name.strip().encode().ljust(20,b'\0')
    if len(values)!=6 or not all(0<=v<=999 for v in values):raise ValueError('Set six inventory values from 0 to 999.')
    for pos,n in zip((367,373,375,377,379,381),values):struct.pack_into('<H',buf,pos,n)
    stem=re.sub('[^A-Z0-9_-]','',label.upper())
    if not stem or re.fullmatch('CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9]',stem):stem='PILOT'
    existing={f.name.upper() for f in folder.iterdir()}
    for i in range(10000):
        suffix=str(i) if i else ''
        filename=stem[:8-len(suffix)]+suffix+'.SAV'
        if filename not in existing:break
    else:raise ValueError('No free slot.')
    target=folder/filename
    with target.open('xb') as f:f.write(buf)
    if target.read_bytes()!=buf:raise IOError('Save verification failed.')
    try:
        with target.with_suffix('.fdname').open('x',encoding='utf8') as f:f.write(label)
    except OSError:pass  # DOS save is valid even if the display label could not be written.
    return target

def dialog(*args):
    result=subprocess.run(['kdialog','--title','Flight Deck   /   Save Game Generator',*args],capture_output=True,text=True)
    if result.returncode:raise SystemExit(0)
    return result.stdout.strip()

def generator():
    if not shutil.which('kdialog'):raise ValueError('Run this tool from Steam Deck Desktop Mode with kdialog.')
    if not PROFILE.is_dir() or PROFILE.is_symlink() or not (PROFILE/'BUILD.TXT').is_file():
        raise ValueError('Run Setup.sh before creating a save.')
    items=['new','New campaign   /   Mauritania']
    sources={}
    for f in sorted(PROFILE.iterdir()):
        if f.suffix.lower()!='.sav' or f.is_symlink() or f.stat().st_size!=597 or f.read_bytes()[:7]!=b'SCB1.22':continue
        key=str(len(sources))
        sources[key]=f
        alias=f.with_suffix('.fdname')
        label=alias.read_text('utf8') if alias.is_file() and not alias.is_symlink() and alias.stat().st_size<512 else ''
        items.extend([key,f.name+'   '+label])
    src=sources.get(dialog('--menu','Choose a starting point. Existing files stay unchanged.',*items))
    b=src.read_bytes() if src else None
    name=dialog('--inputbox','Name the new save. DOS displays a short alias.','Wildcats')
    pilot=[dialog('--inputbox',field,b[pos:pos+20].split(b'\0')[0].decode('ascii','replace') if b else value)
           for field,pos,value in [('First name',477,'Alex'),('Surname',457,'West'),('Callsign',497,'Echo')]]
    amounts=[struct.unpack_from('<H',b,p)[0] for p in (367,373,375,377,379,381)] if b else [44,16,36,44,2,10]
    raw=dialog('--inputbox','AIM-9J, Durandal, Mk 20, Mk 82, GBU-15, pods\nEnter six inventory counts from 0 to 999.',', '.join(map(str,amounts)))
    values=[int(x) for x in re.split('[, ]+',raw)]
    dialog('--yesno','Create '+name+' for '+pilot[2]+' with these stores?\n'+raw)
    file=create_pilot(PROFILE,name,*pilot,values,src)
    dialog('--msgbox','Created '+file.name+'. Choose Load Game in Strike Commander.')

def briefings(game=None,show=True):
    rows=json.loads((ROOT/'Missions.json').read_text('ascii'))
    if game is None:
        sys.path.insert(0,str(ROOT))
        import flight
        try:game=flight.detect()
        except (flight.Issue,OSError):pass
    raw=b''
    if game:
        folder=game/'Extras'
        if folder.is_dir():
            for f in folder.iterdir():
                if not f.is_symlink() and f.name.lower()=='strike_commander_playtesters_guide.pdf' and f.stat().st_size==27740682:
                    data=f.read_bytes()
                    if hashlib.sha256(data).hexdigest()==BOOK:raw=data
    for m in rows:
        del m['stores']
        if raw and m['scan']:
            a,n=m['scan'][:2]
            m['map']=base64.b64encode(raw[a:a+n]).decode()
    page=(ROOT/'Briefings.html').read_text('utf8').replace('/*DATA*/[]',json.dumps(rows,ensure_ascii=True).replace('</','<\\/'))
    path=ROOT/'Private briefings.html'
    if path.is_symlink():raise ValueError('Unexpected briefing link.')
    path.write_text(page,encoding='utf8')
    if show:
        if os.name=='posix':subprocess.run(['xdg-open',path.as_uri()],check=True)
        else:webbrowser.open(path.as_uri())
    return sum('map' in m for m in rows)

if __name__=='__main__':
    try:
        if sys.argv[1:] == ['save']:generator()
        else:briefings(Path(sys.argv[1]) if sys.argv[1:] else None)
    except (OSError,ValueError) as exc:
        if shutil.which('kdialog'):subprocess.run(['kdialog','--error',str(exc)])
        sys.exit(str(exc))
