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
            ('ps4',r'054c.*?(?:pid_|product=)(?:05c4|09cc|0ba0)|dualshock'),
            ('ps5',r'054c.*?(?:pid_|product=)(?:0ce6|0df2)|dualsense'),
            ('switch_pro',r'057e.*?(?:pid_|product=)2009|switch pro'),
            ('extreme',r'046d.*?(?:pid_|product=)c215|extreme 3d'),
            ('t16000',r'044f.*?(?:pid_|product=)b10a|t.16000'),
            ('hotasx',r'044f.*?(?:pid_|product=)b108|hotas x'),
            ('xbox360',r'045e.*?(?:pid_|product=)(?:028e|028f|0719)|xbox 360'),
            ('xboxone',r'xbox|x-box|xinput|045e.*?(?:pid_|product=)(?:02d1|02dd|02e[03a]|02f[df]|0b[012][0-9a-f])'),
            ('neptune',r'steam deck|neptune|28de.*?(?:pid_|product=)120[5-9]')]:
            if re.search(pattern,text,re.I):return name
    except (OSError,subprocess.SubprocessError):pass
    return 'triton' if os.name=='nt' else 'neptune'

SLOTS=(367,373,375,377,379,381,369,371,383)
DEFAULTS=((44,16,36,44,2,10,0,0,0),(48,6,22,48,4,12,20,18,12))
EXT=('.SAV','.TO1')

def campaign(to):
    rows=json.loads((ROOT/'Missions.json').read_text('ascii'))
    return {m['code']:m for m in rows if (not m['page'])==to and m.get('checkpoint')}

def initial(to):
    if to:
        buf=bytearray(598)
        buf[:11]=b'SCB1.22\xff\x00\x01\x0e'
        for pos in range(385,392,2):buf[pos]=255
        struct.pack_into('<II',buf,393,23000,2000)
        struct.pack_into('<22H',buf,413,1,3,0,1,0,2,1,1,1,1,1,6,1,3,0,1,0,0,0,0,0,0)
        buf[580:588]=b'\1'*8
        buf[593]=2
    else:
        buf=bytearray(597)
        buf[:11]=b'SCB1.22\x00\x01\xff\x14'
        for k in (386,388,390,392,592):buf[k]=1
        buf[391]=4
        struct.pack_into('<H',buf,393,3350)
        struct.pack_into('<I',buf,397,1500)
        struct.pack_into('<22H',buf,413,1,30,6,1,11,27,1,12,18,1,22,13,1,16,17,1,19,16,1,33,48,1)
        buf[580:587]=b'\1'*7
    for pos,value in zip(SLOTS,DEFAULTS[to]):struct.pack_into('<H',buf,pos,value)
    return buf

def funds(value,old):
    s=str(value).strip()
    if s.startswith('$'):s=s[1:].strip()
    if s==f'{old*1000:,}':return old
    if re.fullmatch(r'(?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+)',s):
        n=int(s.replace(',',''))
        if 0<=n<=999999000 and n%1000==0:return n//1000
    raise ValueError('Enter $0 to $999,999,000 in steps of $1,000.')

def create_pilot(folder,label,first,last,call,values,base=None,*,to=False,mission=None,cash=None):
    if not folder.is_dir() or folder.is_symlink() or not (folder/'BUILD.TXT').is_file():
        raise ValueError("Run Setup.sh first.")
    if not label.strip() or len(label)>80:raise ValueError('Choose a save name up to 80 characters.')
    buf=initial(to)
    if base is not None:
        if base.is_symlink() or base.parent!=folder or base.suffix.upper()!=EXT[to] or base.stat().st_size!=len(buf):
            raise ValueError('Choose a save from the same campaign.')
        buf=bytearray(base.read_bytes())
        if len(buf)!=597+int(to) or buf[:7]!=b'SCB1.22':raise ValueError('Unsupported save format.')
    old=struct.unpack_from('<i',buf,393)[0]
    if mission is not None:
        row=campaign(to).get(mission)
        if not row:raise ValueError('Choose an available mission in this campaign.')
        p=row['checkpoint']
        fresh=initial(to)
        fresh[367:385]=buf[367:385]
        buf=fresh
        buf[7:11]=bytes([255,p['stage'],p['after'],p['room']])
        for flag in p['flags']:buf[11+flag]=1
        for win in p['wins']:buf[267+win]=1
        buf[592+int(to)]=p['days']
    struct.pack_into('<i',buf,393,old if cash is None else funds(cash,old))
    for pos,name in zip((457,477,497),(last,first,call)):
        if not re.fullmatch(r"[ A-Za-z0-9.'_-]{1,19}",name.strip()):raise ValueError('Use 1 to 19 ASCII letters, digits or simple punctuation per pilot field.')
        buf[pos:pos+20]=name.strip().encode().ljust(20,b'\0')
    if len(values) not in (6,9) or not all(0<=v<=999 for v in values):raise ValueError('Set inventory values from 0 to 999.')
    for pos,n in zip(SLOTS,values):struct.pack_into('<H',buf,pos,n)
    stem=re.sub('[^A-Z0-9_-]','',label.upper())
    if not stem or re.fullmatch('CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9]',stem):stem='PILOT'
    existing={f.name.upper() for f in folder.iterdir()}
    for i in range(10000):
        suffix=str(i) if i else ''
        alias=stem[:8-len(suffix)]+suffix
        filename=alias+EXT[to]
        if not any(alias+ext in existing for ext in ('.SAV','.TO1','.FDNAME')):break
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
    to=dialog('--menu','Choose a campaign.','sc','Strike Commander   /   .SAV','to','Tactical Operations   /   .TO1')=='to'
    items=['new','New pilot']
    sources={}
    for f in sorted(PROFILE.iterdir()):
        if f.suffix.upper()!=EXT[to] or not f.is_file() or f.is_symlink() or f.stat().st_size!=597+int(to) or f.read_bytes()[:7]!=b'SCB1.22':continue
        key=str(len(sources))
        sources[key]=f
        alias=f.with_suffix('.fdname')
        label=alias.read_text('utf8') if alias.is_file() and not alias.is_symlink() and alias.stat().st_size<512 else ''
        items.extend([key,f.name+'   '+label])
    src=sources.get(dialog('--menu','Choose a starting point. Existing files stay unchanged.',*items))
    b=src.read_bytes() if src else initial(to)
    name=dialog('--inputbox','Name the new save. DOS displays a short alias.','Wildcats')
    points=['keep','Keep saved progress and choices'] if src else []
    for code,m in campaign(to).items():
        points.extend([code,code+'   /   '+m['world']+'   /   '+m['title']])
    hint='Choose a mission to start with fresh story and roster data.'
    if not to:hint+='\n14B follows a successful 14A. For 14B alone, use Jump to Mission.'
    point=dialog('--menu',hint,*points)
    old=struct.unpack_from('<i',b,393)[0]
    cash=dialog('--inputbox','Campaign cash in dollars. Enter $0 to $999,999,000 in steps of $1,000.',f'{old*1000:,}')
    amount=funds(cash,old)
    pilot=[dialog('--inputbox',field,b[pos:pos+20].split(b'\0')[0].decode('ascii','replace') if src else value)
           for field,pos,value in [('First name',477,'Alex'),('Surname',457,'West'),('Callsign',497,'Echo')]]
    amounts=[struct.unpack_from('<H',b,p)[0] for p in SLOTS]
    raw=dialog('--inputbox','AIM-9J, Durandal, Mk 20, Mk 82, GBU-15, pods, AIM-9M, AGM-65D, AMRAAM\nEnter nine counts from 0 to 999.',', '.join(map(str,amounts)))
    values=[int(x) for x in re.split('[, ]+',raw)]
    if len(values)!=9:raise ValueError('Enter all nine counts.')
    game='Tactical Operations' if to else 'Strike Commander'
    status='Keep saved progress' if point=='keep' else 'Fresh checkpoint   /   '+point
    dialog('--yesno',f'{game}   /   {status}\nCreate {name} for {pilot[2]} with USD {amount*1000:,}?\nStores   /   {raw}')
    file=create_pilot(PROFILE,name,*pilot,values,src,to=to,mission=None if point=='keep' else point,cash=cash)
    message='Created '+file.name+'. Choose Load Game in '+game+'.'
    if point=='5A':message+='\nSelect the truck to travel to the strike base.'
    dialog('--msgbox',message)

def briefings(game=None,show=True,as_html=False):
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
    if as_html:return page.encode('utf8')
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
