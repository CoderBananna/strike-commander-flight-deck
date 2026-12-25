"""Read-only historical checks for Strike Commander. Python 3.10+, standard library.
Run: python check_history.py "path/to/SC.dat" ["path/to/extracted-floppy-game"]
Accepts the exact CD build described in the report, as raw Mode 1 or ISO.
The optional folder must hold the four original unpacked floppy files below.
No extraction, game launch, writes to the installation, or network access.
The CSV printed on standard output contains only selected historical evidence.
"""
import argparse
from collections import Counter
import csv
from hashlib import sha256
from pathlib import Path
import re
from struct import unpack_from
import sys

RAW = 'f917f6b79a906fbf187155eaa906f5cb5818551bab2c50c771f2f3ebf3eeab5e'
ISO = 'bcdbf5aae1bf1cb29c84434b3fb5fa7f8f6304bc6c2a02293638938ef820852d'
FLOPPY = {
    'GAMEFLOW.TRE':'c31b3079c9a4427f66420b4a88bfe3558d722cac2ddbe73595b8c0e353a12da3',
    'MISSIONS.TRE':'3a955ffb159aef1d831895a84c9b080f7d296e4429a08492e942d67ffe986ccf',
    'MKTERR.EXE':'cb3f9b56cb513369f4b2b07f11284746cf4752ed0de95a87607a809351424454',
    'OPTTEST.EXE':'5097cfa5d0e24d20da967c7e7e8cd8c0bd4822a197a40878e4dde3abd6bef445'
}

def require(ok, note):
    if not ok:
        raise ValueError(note)

def disc(file):
    require(file.stat().st_size in (197502144,171974656), 'Expected an original raw CD track or matching ISO')
    d = file.read_bytes()
    if len(d) == 197502144:
        require(sha256(d).hexdigest() == RAW, 'Different raw CD build')
        d = b''.join(d[i+16:i+2064] for i in range(0,len(d),2352))
    require(sha256(d).hexdigest() == ISO, 'Different ISO build')
    # The verified ISO has the game containers in the root directory.
    sector, = unpack_from('<I',d,16*2048+158)
    size, = unpack_from('<I',d,16*2048+166)
    i = sector*2048
    end = i+size
    files = {}
    while i < end:
        if not d[i]:
            i = (i//2048+1)*2048
            continue
        name = d[i+33:i+33+d[i+32]].split(b';')[0].decode('ascii')
        if name.endswith(('.EXE','.TRE','.PAK')):
            start = unpack_from('<I',d,i+2)[0]*2048
            n = unpack_from('<I',d,i+10)[0]
            files[name] = memoryview(d)[start:start+n]
        i += d[i]
    return files

def archive(d):
    # Directory records are 74 bytes, with little-endian offsets and sizes.
    n = unpack_from('<I',d)[0]
    members = {}
    for i in range(8,8+74*n,74):
        name = bytes(d[i+1:i+66]).split(b'\0')[0].decode('ascii').split('DATA\\')[-1]
        start,size = unpack_from('<II',d,i+66)
        require(start+size<=len(d) and name not in members, name)
        members[name] = (start,bytes(d[start:start+size]))
    return members

def chunks(d,i=0,end=None,prefix=''):
    # A file can contain several sibling FORM records. Report payload offsets.
    end = len(d) if end is None else end
    while i+8 <= end:
        tag = d[i:i+4].decode('ascii')
        n = unpack_from('>I',d,i+4)[0]
        p = i+8
        require(p+n<=end,'Truncated '+tag)
        if tag=='FORM':
            yield from chunks(d,p+4,p+n,prefix+d[p:p+4].decode('ascii')+'/')
        else:
            yield prefix+tag,p,d[p:p+n]
        i = p+n+(n&1)

def field(data,key):
    return next((p,v) for path,p,v in chunks(data) if path==key)

def text(d):
    return d.split(b'\0')[0].decode('ascii')

def check(path,floppy):
    rows = []
    def row(src,member,offset,finding):
        rows.append((src,member,hex(offset),finding))
    def hit(src,d,s):
        pos = d.index(s.encode('ascii'))
        row(src,'file',pos,s)
    files = disc(path)
    main,extra = 'BIGTRE.TRE','TOBIGTRE.TRE'
    sets = {name:archive(files[name]) for name in (main,extra)}
    if floppy:
        local = {p.name.upper():p for p in floppy.iterdir() if p.name.upper() in FLOPPY}
        for name,expected in FLOPPY.items():
            require(name in local,'Missing unpacked floppy file '+name)
            d = local[name].read_bytes()
            require(sha256(d).hexdigest()==expected,'Different floppy build of '+name)
            if name.endswith('.TRE'):
                sets[name]=archive(d)
            else:
                files['Floppy '+name]=d

    for src,entries in sets.items():
        for key,(off,d) in entries.items():
            if key in ('MIDGAMES\\MIDGAMES.IFF','MISSIONS\\TEMPLATE.IFF'):
                require(sets[main][key][1]==d,key+' differs')
                row(src,key,0,'Identical member, archive offset '+hex(off)+' / SHA-256 '+sha256(d).hexdigest())
    film = r'MIDGAMES\MIDGAMES.IFF'
    for key,pos,v in chunks(sets[main][film][1]):
        if key=='MG01/DATA/TEXT' and pos>=0x244:
            row(main,film,pos,key+' / '+text(v).strip())
    for src in ['OPTTEST.EXE','TOPTTST1.EXE']+(['Floppy OPTTEST.EXE'] if floppy else []):
        d = bytes(files[src])
        line = b'Back off, almost got tone. Blah blah blah'
        require(d.count(line)==2,'Expected two matching strings')
        for pos in (d.index(line),d.rindex(line)):
            row(src,'file',pos,'Placeholder dialogue / Blah blah blah')
        for phrase in ('thanks guys!','brakngupizardtodo','OPTHANDL.CPP'):
            hit(src,d,phrase)
    for pos in [0x74750,0x747ef]:
        opt = bytes(files['OPTTEST.EXE'])
        target = 0x51e50 + unpack_from('<H',opt,pos+1)[0]
        require(opt[pos]==0x68 and opt[target:].startswith(line),'Unexpected reference to rough dialogue')
        row('OPTTEST.EXE','file',pos,'Pushes data offset of rough line at '+hex(target))
    hit('OPTTEST.EXE',bytes(files['OPTTEST.EXE']),'btthzazbznsimsorry')
    row(main,film,0x2b2,'Finished line / '+text(sets[main][film][1][0x2b2:]))
    for phrase in ('PLAYFLIC','Serve chilled.  Enjoy!'):
        hit('MENU.EXE',bytes(files['MENU.EXE']),phrase)
    for key in ('MENU.EXE','STRIKE.EXE','OPTTEST.EXE','TOPTTST1.EXE','Floppy MKTERR.EXE','Floppy OPTTEST.EXE'):
        if key in files:
            hit(key,bytes(files[key]),"Couldn't install josytick polling interrupt.")
    cdtool=bytes(files['MKTERR.EXE'])
    hit('MKTERR.EXE',cdtool,'copy %s > NUL')
    row('MKTERR.EXE','file',0,f'{len(cdtool)} bytes / {sum(k.endswith(".PAK") for k in files)} PAK files in CD root')
    if floppy:
        mk = bytes(files['Floppy MKTERR.EXE'])
        s = b'Stupid, try allocating memory first!'
        require(mk.count(s)==2,'Unexpected terrain diagnostic count')
        for pos in (mk.index(s),mk.rindex(s)):
            row('Floppy MKTERR.EXE','file',pos,s.decode('ascii'))
        row('Floppy MKTERR.EXE','file',0,f'{len(mk)} bytes')
        for phrase in ('.DIF','.MED','.LOW','RealSpacePalette::depth_hazed_shade','EMSPacket::make_disk_file','UnCollate::write_file'):
            hit('Floppy MKTERR.EXE',mk,phrase)
    exe = bytes(files['STRIKE.EXE'])
    for s in ('MAPGRI-I.CPP','DrawTerrainTriangles','FPS =','RND:%ld','NETWORK'):
        hit('STRIKE.EXE',exe,s)
    for begin,name,result in [(0x57304,0x77da2,2),(0x57329,0x77daa,3)]:
        # Two length-eight comparisons with the same routine, followed by different assignments.
        require(exe[begin:begin+4]==bytes.fromhex('6a081e68') and
                unpack_from('<H',exe,begin+4)[0]+0x746c0==name and
                exe[begin+10:begin+15]==bytes.fromhex('9a99300000') and
                exe[begin+33:begin+37]==bytes([0xc6,0x46,0xfe,result]), 'Different comparison')
        row('STRIKE.EXE','file',begin,text(exe[name:name+8])+' / local value '+str(result))
    require(not any(b'NETWORK' in d.upper() for src in (main,extra) for _,d in sets[src].values()),'Additional network reference')

    for name in ['TEMPLATE','ARENAMIS']:
        key='MISSIONS\\'+name+'.IFF'
        off,v=field(sets[main][key][1],'MISN/AREA')
        require(len(v)==13*49,'Unexpected area record count')
        for i in range(0,len(v),49):
            x,y=unpack_from('<ii',v,i+33)
            row(main,key,off+i,text(v[i+1:i+33])+f' / X {x/256:g} Y {y/256:g}')
    credits = r'MIDGAMES\CREDITS.IFF'
    for name in ['Jason Yenawine','Scott Biggs','Jason Templeman','Frank Savage','Paul Isaac','Chris Roberts',
                 'Paul Steed','Bruce Lemons','Arthur DiBianca','Craig Halverson','Tim Ray','Prem Krishnan',
                 'Dee Starns','Charles Angel','Perry Stokes','Jeff Shelton','Ben Potter','Starr Long','Bill LaCoste','Erin Roberts']:
        row(main,credits,sets[main][credits][1].index(name.encode()),name+' / first credit match')
    for src,member,positions in [(main,credits,[0x33af,0x33d1,0x33e7,0x33fd,0x341f,0x3f29]),
                                 (extra,r'MIDGAMES\TOCREDTS.IFF',[0x38a3,0x38b5,0x38c9,0x38df,0x38f7])]:
        for pos in positions:
            row(src,member,pos,text(sets[src][member][1][pos:]))

    # Trace the aircraft record through the mission's cast into the radio profile.
    wanted = set('ATRAINA ATRAINB ASTUDB EF-18C EF-18D EF-18H STOKER PRIMATE STYG TORN5 JACKAL1 FLAVOR JAVA'.split())
    wanted.update('F-117_'+str(i) for i in range(1,7))
    matched=set()
    for src,group,missions in [(main,sets[main],['GAUNTLET','MISN-1A','MISN-9A','MISN-10A']),
                                (extra,sets[extra],['MISN-'+c for c in 'A2 B2 B3 C1 C2 CW CY D1 E1 G1 G2'.split()])]:
        for code in missions:
            k='MISSIONS\\'+code+'.IFF'
            d=group[k][1]
            if code in ('MISN-CY','MISN-A2'):
                loc,name=field(d,'MISN/NAME')
                row(src,k,loc,'Location / '+text(name))
            co,c=field(d,'MISN/CAST')
            po,v=field(d,'MISN/PART')
            require(len(v)%62==len(c)%9==0,'Record width')
            for i in range(0,len(v),62):
                j=unpack_from('<H',v,i)[0]
                key=text(c[9*j:9*j+9]).upper()
                if key not in (wanted if src==extra else {'FUNKY','BRIT','PLAYER','F-18'}): continue
                if src==main and key=='PLAYER' and code!='MISN-1A': continue
                target='INTEL\\'+key+'.IFF'
                p,info=field(group[target][1],'PROF/RADI/INFO')
                person,call=info[2:].decode('ascii').split('\0')[:2]
                model=text(v[i+2:i+11])
                if key.startswith('F-117_'):require(model=='F-117','Model mismatch')
                matched.add(key)
                row(src,k,po+i,f'{model} / CAST[{j}] at {hex(co+9*j)} / {target} at {hex(p+2)} / {person} ({call})')
    require(wanted<=matched,'Unmatched aircraft')

    for name,tag in [('MISSION','MISN/INFO'),('MISSION','MISN/FLAG'),('BASIC','MISN/FLAG'),
                     ('GAME','MISN/INFO'),('LAND','MISN/INFO')]:
        k='MISSIONS\\'+name+'.IFF'
        p,data=field(sets[main][k][1],tag)
        for match in re.finditer(rb'[ -~]+',data):
            row(main,k,p+match.start(),tag+' / '+match.group().decode('ascii'))
    for name in ('MISSION','BASIC','GAME','LAND'):
        k='MISSIONS\\'+name+'.IFF'
        at,d=sets[main][k]
        version=next((v.hex() for t,_,v in chunks(d) if t=='MISN/VERS'),'absent')
        pos,program=field(d,'MISN/PROG')
        row(main,k,pos,f'{len(program)} PROG bytes / VERS {version} / {len(d)} bytes at archive offset {hex(at)}')
    for src in (main,extra):
        missions=[d for k,(_,d) in sets[src].items() if k.startswith('MISSIONS\\MISN-')]
        for mission in missions:
            require(field(mission,'MISN/VERS')[1]==b'\x00\x05','Different mission version')
            require(not re.search(rb'[ -~]{5}',field(mission,'MISN/FLAG')[1]),'Found readable flag')
        key=r'MISSIONS\MISN-1A.IFF' if src==main else r'MISSIONS\MISN-A2.IFF'
        pos,flags=field(sets[src][key][1],'MISN/FLAG')
        row(src,key,pos,f'{len(flags)} FLAG bytes here / all {len(missions)} numbered missions have VERS 0005 and no 5 consecutive printable ASCII bytes in FLAG')
    for s in (b'WILDCAT BASE, CONGO.',b'ENEMY WATCH TOWER, CONGO.'):
        k=r'MISSIONS\FLYTEST.IFF'
        row(main,k,sets[main][k][1].index(s),s.decode())

    # Tie each fixed-width table entry to an archive member independently of story reachability.
    routes=[(main,main,'GAMEFLOW'),(extra,extra,'GAMEFLO2')]
    if floppy:routes.append(('GAMEFLOW.TRE','MISSIONS.TRE','GAMEFLOW'))
    for src,mission_src,key in routes:
        k='GAMEFLOW\\'+key+'.IFF'
        d=sets[src][k][1]
        p,table=field(d,'MLST/DATA')
        names=[text(table[i:i+8]).upper() for i in range(0,len(table),8)]
        assets={n[9:-4] for n in sets[mission_src] if n.startswith('MISSIONS\\MISN-')}
        row(src,k,p,f'{len(names)} slots / {len(assets)} numbered files in {mission_src}')
        for i,n in enumerate(names):
            if n not in assets:
                row(src,k,p+8*i,n+' / listed but absent from '+mission_src)
        for n in sorted(assets-set(names)):
            row(mission_src,'MISSIONS\\'+n+'.IFF',0,'File present without a slot in '+src)
        if mission_src=='MISSIONS.TRE':
            for n in ('MISN-3B','MISN-3X','MISN-9X'):
                m='MISSIONS\\'+n+'.IFF'
                d=sets[mission_src][m][1]
                j,actors=field(d,'MISN/PART')
                length=len(field(d,'MISN/PROG')[1])
                row(mission_src,m,j,f'{len(actors)//62} PART records / {length} PROG bytes')
                pos,name=field(d,'MISN/INFO')
                row(mission_src,m,pos,text(name)+f' / {len(d)} bytes in file')
                models=Counter(text(actors[i+2:i+11]) for i in range(0,len(actors),62))
                row(mission_src,m,j,'Models / '+', '.join(f'{k} x {v}' for k,v in sorted(models.items())))
                if n=='MISN-9X':
                    pos,cast=field(d,'MISN/CAST')
                    count=sum(text(cast[i:i+9])=='JANET' for i in range(0,len(cast),9))
                    row(mission_src,m,pos,f'JANET in {count} CAST slots')
                    row(mission_src,m,d.index(b'Castle'),'Castle')
                else:
                    pos,msg=field(d,'MISN/MSGS')
                    row(mission_src,m,pos,'MSGS / SHA-256 '+sha256(msg).hexdigest())
    return rows

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('disc',type=Path)
    parser.add_argument('floppy',type=Path,nargs='?')
    args=parser.parse_args()
    try:
        rows=check(args.disc,args.floppy)
    except (OSError,ValueError,StopIteration,KeyError) as error:
        parser.exit(1,'Check failed: '+str(error)+'\n')
    writer=csv.writer(sys.stdout,lineterminator='\n')
    writer.writerow(['Container','Member','Offset in member or file (hex)','Observation'])
    writer.writerows(rows)
