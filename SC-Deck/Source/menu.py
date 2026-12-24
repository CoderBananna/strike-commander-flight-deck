"""Build original real-mode menu with Python + keystone-engine 0.9.2. No game data."""
from pathlib import Path
from keystone import Ks,KS_ARCH_X86,KS_MODE_16
import struct,json,textwrap
out=Path(__file__).resolve().parent.parent
ks=Ks(KS_ARCH_X86, KS_MODE_16)
data=bytearray()
def buf(v):
    addr=0x100+len(data)+3
    data.extend(v)
    return addr

def panel(mode):
    rows=[]
    def line(y,x,txt,c=0x1f):
        assert x+len(txt)<=80 and y<25,(x,txt)
        rows.append(struct.pack('<HBB',y*160+x*2,c,len(txt))+txt.encode('cp437'))
    line(1,4,'FLIGHT DECK',0x1f)
    line(1,18,'/   STRIKE COMMANDER',0x1b)
    line(1,55,'2.1.4 PREVIEW 1',0x17)
    line(2,4,'─'*72,0x19)
    line(24 if mode<2 else 4,7,'Stick only? Hold up/down to move, right to select, left to go back.' if mode<2 else 'LEFT STICK    /    FLIGHT CONTROL',0x1e)
    line(3 if mode<2 else 5,7,' '*66,0x30)
    line(4 if mode<2 else 7,7,'ROLL',0x1b)
    line(4 if mode<2 else 7,43,'PITCH',0x1b)
    line(4 if mode<2 else 7,14,'[                     ]',0x17)
    line(4 if mode<2 else 7,50,'[                     ]',0x17)
    if mode<2:
        line(6,7, '   Launch options               Prideaux   '+('CD / Standard' if not mode else 'Floppy / Harder'),0x1f)
        line(7,7,'   Jump to mission              L3 / keyboard B',0x1f)
        line(9,7,'   Flight input                 Switch joystick / keyboard',0x1f)
        line(19,7,'   Controller cards             R2 / Space',0x1f)
        line(20,7,'   Test controller              L2 / T',0x1f)
        line(21,7,'   Pilot handbook               R5 / K',0x1f)
        line(22,7,'   Check for updates            R1 / U',0x1f)
        line(23,4,'D-pad / Hat   Move      A / 1 / Enter   Select      B / 2 / Esc   Exit',0x1b)
    else:
        line(10,7,'INPUT TEST    /    LAST KEY RECEIVED',0x1e)
        line(11,7,'    Waiting for input ...'.ljust(66),0x30)
        line(13,7,'L2  T         Next target          R2  Space   Fire',0x1f)
        line(14,7,'X   W         Next weapon          Y   G       Guns',0x1f)
        line(15,7,"L4  '         Flare                R4  ;       Chaff",0x1f)
        line(16,7,'L5 + X        Previous weapon      R5  K       Radar track',0x1f)
        line(18,7,'Joystick moves the bars. Keyboard sends arrow keys.',0x17)
        line(19,7,'To switch, change the Steam layout and move the stick again.',0x17)
        line(20,7,'Xbox    View + A flare   View + B chaff   View + X previous',0x17)
        line(23,6,'B / Esc   Return to the launch screen',0x1b)
    if mode==2:line(22,4,'─'*72,0x19)
    return buf(b''.join(rows)+b'\xff\xff')
screens=[panel(i) for i in range(3)]
# Preflight reuses the renderer and preserves the selected route and stick type.
def options(selected):
    rows=[]
    def line(y,t,attr):
        assert len(t)<=66
        rows.append(struct.pack('<HBB',160*y+14,attr,66)+t.ljust(66).encode('ascii'))
    line(2,'FLIGHT DECK    /    LAUNCH OPTIONS',0x1e)
    line(4,'PRIDEAUX    /    FINAL DUEL',0x1b)
    for i,t in enumerate(['CD          Standard encounter','FLOPPY      Harder duel with flares and chaff']):
        line(6+i*2,('  >  ' if selected==i else '     ')+t,0x30 if selected==i else 0x1f)
    line(10,'This choice only affects the last duel. The fixes stay on.',0x17)
    line(13,'X or D-pad   Change difficulty         B / Esc   Back',0x1b)
    line(15,'SELECTED FLIGHT',0x1e)
    line(19,'  A / Enter     Start flight',0x30)
    line(21,'  Or centre the stick, then hold right to fly. Left goes back.',0x1b)
    return buf(b''.join(rows)+b'\xff\xff')
previews=buf(struct.pack('<HH',options(0),options(1)))
review=buf(b'\0')
pending=buf(b'\0')
records=json.loads((out/'Missions.json').read_text('ascii'))
def plain(t):
    return t.replace('’',"'").replace('·','/').encode('ascii','replace').decode()
missions=['Campaign  /  local saves']+[(m['code'].ljust(5)+m['world'].ljust(15)+plain(m['title'])) for m in records]
assert len(missions)==77
def page(title,rows,footer='X / W   Next     L5+X / View+X / Q   Previous     B / Esc   Back'):
    line=lambda y,x,t,c:struct.pack('<HBB',160*y+2*x,c,len(t))+t.encode('cp437')
    text=line(1,5,'FLIGHT DECK    /    '+title,0x1e)+line(2,5,'─'*70,0x19)
    for i,txt in enumerate(rows):
        assert len(txt)<=68
        text+=line(i+4,7,txt or " ",0x1b if txt.startswith('>') else 0x1f)
    return buf(text+line(22,5,'─'*70,0x19)+line(23,6,footer,0x1b)+b'\xff\xff')
upname=buf(b'FDUPD.DAT\x00')
upmagic=buf(b'FDCHK162')
uprequest=buf(b'?')
upbuf=buf(bytes(141))
uptime=buf(bytes(2))
upread=buf(bytes(2))
def uplines(a,b):
    assert max(len(a),len(b))<=66
    return buf((a.ljust(66)+b.ljust(66)).encode('ascii'))
upnone=uplines('Direct DOSBox launch','Use Check for updates.sh from the SC-Deck folder in Desktop Mode.')
upslow=uplines('The check timed out.','Keep playing offline and try again later.')
uppage=page('SOFTWARE UPDATES',[
    '> FLIGHT DECK    /    STEAM DECK','','Installed           2.1.4 Preview 1','','',
    'Checking GitHub...','','','','',
    '> PROJECT WEBSITE','','coderbananna.github.io/strike-commander-flight-deck/','',
    'Check for updates.sh opens the website in Desktop Mode.',
    'Nothing downloads or installs automatically.'],
    'B / Esc   Back')
screens += [page('FLIGHT CONTROLS    1/4',[
'> STEAM DECK  /  FOUR-GRIP CONTROLLER','','Left stick     Pitch and roll        L3        Brakes',
'Right stick    Forward / side / rear R3        Forward (F1)',
'L1 / R1        Rudder left / right   D-pad     Power up / down',
'D-pad left     Military power        Right     Full afterburner','',
'L2             Next target           R2        Fire selected',
'X              Next weapon           Y         Guns',
'L4             Flare                 R4        Chaff',
'R5             Single target track   L5        Hold for more','',
'Left pad       Click menu for autopilot, radar, gear or flaps',
'Right pad      Track, weapon, HUD, chase   A / B  Confirm / back',
'Menu           Options               View      Pause',
'Controls.sh in Desktop Mode opens all 11 diagrams.',
'> A / Enter   Print via desktop launcher  (closes DOSBox)']),
page('HOLD L5    2/4',[
'> SECONDARY COMMANDS','','A              Radio                 B         Clear target',
'X              Previous weapon       Y         Closer target',
'D-pad          Radio choices 1 / 2 / 3 / 4 clockwise from up','',
'Right stick    Up chase              Right     External',
'               Down weapon view      Left      Player and target',
'R3             Forward (F1)','',
'Left pad       Up map                Right     Zoom out',
'               Down damage / fuel    Left      Zoom in','',
'L5 + right pad shows the shifted face-button commands.',
'Touch a pad for its radial menu. Click to select. L5 shifts.','',
'> A / Enter   Print via desktop launcher  (closes DOSBox)']),
page('ORIGINAL STEAM CONTROLLER    3/4',[
'> TWO GRIPS  /  KEYBOARD','','Left stick     Pitch / roll          Click     Brakes',
'Left pad       Power up / down       Left      Military power',
'               Right afterburner     Right pad Views menu',
'L2 / R2        Next target / fire    LB / RB   Rudder',
'Left grip      Flare                 Right     Chaff',
'A / B          Select / Esc          X / Y     Weapon / guns','',
'> HOLD VIEW','A              Radio                 B         Damage and fuel',
'X              Previous weapon       Y         Single target track',
'Left pad       Click menu for autopilot, radar, gear or flaps','',
'Open Controls.html in Desktop Mode to choose a print layout.',
'Direct DOSBox shortcuts cannot open the OS print dialogue.','',
'> A / Enter   Print via desktop launcher  (closes DOSBox)']),
page('XBOX    4/4',[
'> XBOX ONE, SERIES AND 360','','Left stick     Pitch and roll       Press     Brakes',
'Right stick    Forward / side / rear   Press  Forward (F1)',
'LT / RT        Next target / fire     LB / RB Rudder',
'D-pad          Up / down power   Left military   Right afterburner',
'A / B          Select / Esc           X / Y   Next weapon / guns',
'Menu           Options','',
'> HOLD VIEW (BACK ON 360)',
'A / B          Flare / chaff          X / Y   Previous / track',
'Right stick    Up autopilot        Right radar     Down gear',
'               Left radio          Press forward',
'D-pad          Radio choices 1 / 2 / 3 / 4 clockwise from up','',
'Controls.sh has the PlayStation, Switch Pro and stick diagrams.',
'> A / Enter   Print via desktop launcher  (closes DOSBox)']),
page('JUMP TO MISSION',[
'> D-PAD OR ARROWS    /    UP & DOWN ONE    /    LEFT & RIGHT SEVEN',
'','','','','','','','','','','','','','','',
'Y / G   Toggle experimental AI. Leave off for campaign play.',
'A / Enter   Select     B / Esc   Cancel     X / W   Next'])]
# Each page lives in the DOS menu and works offline, including direct shortcuts.
book=[
("FIRST FLIGHT", """> GET AIRBORNE
D-pad or hat moves. A / 1 selects. B / 2 goes back.
Joystick uses the DOS gameport. Keyboard sends arrow keys.
Use L2 / T to test input and B / Esc to return.
Y changes roll sensitivity. Pitch keeps full travel.
Steady roll filters drift. Full roll needs a clean centre.

> CHOOSE YOUR FLIGHT
Choose Launch options. X switches the final duel.
L3 click or keyboard B opens all 76 missions. A selects.
Choose Launch options, then A to fly. Menu / Alt+O
and End Game. Practice uses a separate pilot and preset weapons.

> IN THE COCKPIT
X selects a weapon, L2 cycles targets and R2 fires.
Check the target name. T can select a friendly aircraft.
The AIM-9J needs a rear view of the target and its own lock."""),
("WHAT THE PATCH CHANGES", """> WHY DID SO MANY MISSILES MISS?
A pilot noticing a launch, a decoy being ready and the missile
following that decoy are separate events. The CD and floppy
versions differ in several of these steps.

> FLIGHT AND COUNTERMEASURES
Flight Deck adjusts threat awareness, decoy timing and evasion.
It also changes flight timing, the order of selected updates
and random draws. The clock runs live at 26,500 DOSBox cycles.
The launcher never plays back a list of successful shots.

> PROXIMITY AND TRACKING
The impact test accounts for both aircraft and missile motion.
Fuse size and blast strength stay unchanged. Infrared tracking
also depends on the target's engine state. A radar box alone
does not guarantee a Sidewinder lock. Flares can still work."""),
("DAMAGE AND ENCOUNTERS", """> TWO SYSTEMS HAD ONE SLOT
The CD loader put ENGINE and FLCS in the same damage slot.
Flight Deck separates the engine from the flight controls.
Damage follows aircraft component order within the struck zone.

> WHY THAT MATTERS
An F-16 engine now has 15 points in the fuselage. The F-22
engine has 20. Their flight controls have 5 in the cockpit.
The same repair applies to enemy and friendly aircraft.

> FINAL DUEL   /   SPOILERS
Both modes restore eight Su-27 weapon entries. X / W changes
only Prideaux's final loadout. Floppy restores the YF-23's
countermeasures. CD keeps the original CD loadout.
Enemy Intelligence in Alt+O is a separate setting."""),
("HOW WE TESTED", """> TWO GAMES, MATCHED INPUTS
We compared an original F1.4 floppy installation at 25,000
cycles with the CD patch at 26,500. Each used a live clock.
The scripts held the mission, weapon and key presses constant.

> WHAT COUNTS AS A MATCH?
We checked the initial target, decoys and final kill credit.
Two zero-credit shots count as one outcome match. A missile
can damage a target without earning a kill.
Training agreed on 29 of 32 credits. The first campaign
escort agreed on 11 of 17. These are controlled test cases.

> A SECOND CHECK
With identical inputs, 1,560 F-16 and F-22 component damage
calculations agreed. In a live flight, differences in position
can still send the same shot into a different part of the jet."""),
("THE AI EXPERIMENT", """> KEEP STANDARD AI FOR CAMPAIGN PLAY
The floppy MiGs use 13 manoeuvre entries. The CD list has 8.
The optional test reorders shared choices and uses a timed
substitute for one missing move. It is a partial reconstruction.

> OPENING ESCORT   /   17 AIM-9J SHOTS PER BUILD AND DIFFICULTY
                      Kills      Credit matches      Target matches
Floppy F1.4                 8          reference           reference
Standard                    6            11 / 17              9 / 17
Experiment                  1             8 / 17              2 / 17

Each build repeated its results at Ace, Veteran and Rookie.
All eight experimental matches were zero-credit outcomes.
The angle to the MiG improved but 13 launches had no target.

Use Y / G inside the mission menu to try it. Restarting the
launcher returns to standard AI. See Manual.html for the data."""),
("PILOTS AND RECOVERY", """> KEEP YOUR PROGRESS
The portable pilot lives in SC-Deck/profile. Setup imports
available saves once. Later progress stays on this device.
Back up the entire profile with the game closed.

> RETURN TO THE ORIGINAL
Choose Strike Commander in Steam for the original game.
Choose Strike Commander - Flight Deck under Non-Steam for this menu.
Keep the profile if you want to continue your Flight Deck pilot.

> IF SOMETHING GOES WRONG
After a forced exit leave FDJOY.BAK intact. The launcher tries
to restore your control settings on the next start.
For a missing game folder, rerun Setup.sh with --game and the
folder containing STRIKE.EXE. Only matching CD files work.
Open Manual.html in Desktop Mode for more help and printing."""),
("GRAPHICS AND CHANGES", """> 2.1.4 PREVIEW 1   /   ENHANCED SCENERY
Press L1 or comma on the launch screen before choosing a
mission. Cycle Original, Enhanced or Enhanced + far buildings.
Use the Flight Deck shortcut and 64-bit Proton. Start full screen.
Alt+Enter switches between full screen and a window.
Use Ctrl+F12 in flight to compare. The cockpit stays original.
Far buildings can include targets already destroyed. This option
does not extend weapon range. Confirm a flight to save choices.

> 1.6   /   BOTH CAMPAIGNS
Use Save Game Generator.sh in Desktop Mode for SAV and TO1.
R1 / U checks GitHub only when requested.

> EARLIER WORK
Open Manual.html in Desktop Mode for instructions and Project
History for the missile investigation and earlier releases.""")]
for i,(title,body) in enumerate(book,1):
    rows=body.splitlines()
    assert len(rows)<=18 and max(map(len,rows))<=68,(title,len(rows),max(rows,key=len))
    screens.append(page(f'{title}    {i}/{len(book)}',rows))


missiontexts=buf(b''.join(('   '+name).ljust(62).encode() for name in missions))
routes=buf(b''.join((' '+name[:47].ljust(48)+('Experimental AI' if flag else 'Standard AI')).ljust(66).encode() for flag in (0,1) for name in missions))
def describe(m):
    head=('Strike Commander' if m['page'] else 'Tactical Operations')+'   /   '+m['jet']+'   /   '+m['load']
    lines=[head]+textwrap.wrap(plain(m['brief']),66)[:3]
    return ''.join(t[:66].ljust(66) for t in lines).ljust(264).encode()
summary=buf(b'Use your local campaign and pilot. Other entries start in flight.'.ljust(264)+b''.join(describe(m) for m in records))
pick=buf(b'\0')
variant=buf(b'\0')
savepick=buf(b'\0')
savevar=buf(b'\0')
route=buf(b'\0')
fn=buf(b'FD12.SEL\0')

labels={0x1c:"ENTER     Confirm",0x39:"SPACE     Fire selected weapon",0x48:"UP        Push forward",0x50:"DOWN      Pull back",
        0x4b:"LEFT      Roll left",0x4d:"RIGHT     Roll right",0x33:",         Left rudder",0x34:".         Right rudder",
        0x28:"'         Flare",0x27:";         Chaff",0xc:"-         Power down",0xd:"=         Power up",
        0x1a:"[         Zoom in",0x1b:"]         Zoom out",0x0b:"0         Full afterburner",0x0f:"TAB       Time burst",
        0x68:"ALT+P     Pause",0x69:"ALT+O     Options",0x6a:"CTRL+T    Clear target",0x6b:"SHIFT+T   Closer target",
        0xfc:"MOUSE     Movement",0xfd:"MOUSE     Left click",0xfe:"KEY       No assigned action"}
for i in range(1,6):
    labels[i+1]=str(i)+"         "+("Military power" if i==5 else "Power / radio choice")
for i,(k,desc) in enumerate(zip([0x1e,0x30,0x2e,0x20,0x21,0x22,0x23,0x25,0x26,0x31,0x10,0x13,0x14,0x11,0x15],
        ["Autopilot","Brakes","Communications","Damage / fuel","Flaps","Guns","HUD","Single target track","Landing gear","Map","Previous weapon","Radar","Next target","Next weapon","Track target"])):
    labels[k]='ABCDFGHKLNQRTWY'[i].ljust(10)+desc
for i,n in enumerate(["Forward","Chase","Look left","Look right","Look back","External","Player / target","Gun","Victim","Weapon"]):
    labels[59+i]=('F'+str(i+1)).ljust(10)+n
names=buf(b''.join(bytes([k])+('    '+v).ljust(66).encode() for k,v in sorted(labels.items()))+b'\x00')
sel=buf(b'\x00')
last=buf(b'\x00')

screenptr=buf(struct.pack('<'+str(len(screens))+'H',*screens))
graphics=buf(b'\0')
# The host creates the four-byte FCM + flags slot. Only the DOS menu
# updates its final byte. Bits 0 and 1 persist, bit 2 asks for native video.
lookfile=buf(b'FDLOOK.DAT\0')
lookslot=buf(bytes(4))
strength=buf(bytes(1))
strengthtext=buf(b''.join(('   Rumble strength'.ljust(32)+value).ljust(66).encode('ascii')
 for value in ['Strong         A / change','Standard       A / change','Deck pads      Built-in only','Auto           Deck if solo']))
cmfile=buf(b'FDHINT.DAT\0')
cmslot=buf(bytes(4))
cmready=buf(bytes(1))
cmflags=buf(bytes(1))
cmtext=buf(b''.join(('   '+name.ljust(29)+state).ljust(66).encode('ascii')
 for name in ['Flares / chaff on HUD','Flare / chaff rumble','Weapon rumble','Damage rumble','Afterburner rumble','Wheels and landing gear']
 for state in ['Off','On','Use Flight Deck.sh']))
# The fourth label is selected by the header byte in FDHINT.DAT.
cmtext_music=buf(b''.join(('   Music'.ljust(32)+state).ljust(66).encode('ascii') for state in
  ('AdLib          A / change','Roland MT-32   A / change','AdLib          Use Flight Deck.sh','Roland CM-32L  A / change')))
viewtips=buf(b''.join(x.ljust(66).encode() for x in [
 '   Graphics                     Original                 L1 / ,',
 '   Graphics                     Enhanced scenery         L1 / ,',
 '   Graphics                     Enhanced + buildings     L1 / ,']))
response=buf(b'\x00')
focus=buf(b'\x00')
locked=buf(b'\x00')
# Menu fallback for a controller with axes but no keyboard events.
portbtn=buf(bytes(1))
armed=buf(bytes(1))
candidate=buf(bytes(1))
started=buf(bytes(2))
# Home row order. Existing single-key shortcuts still reach the same handlers.
commands=buf(bytes([0x1c,0x30,0x33,0x17,0x22,0xe0,0xe1,0xe3,0xe4,0xe5,0xe6,0xe7,0xe2,0x39,0x14,0x25,0x16]))
tip=buf(b''.join(v.ljust(66).encode('ascii') for v in [
 '   Roll response                Joystick only',
 '   Roll response                Steady                   Y / G',
 '   Roll response                Full                     Y / G']))
choice=buf(b'\x00')
style=buf(b'\x00')
latch=buf(b'\x00')
xraw=buf(b'\x40')
yraw=buf(b'\x40')
info=buf(b''.join(('   '+txt).ljust(66).encode('ascii') for txt in [
 'AUTO   Move stick to detect input or select Flight input',
 'KEYBOARD      Controller to arrow keys',
 'JOYSTICK      Controller to proportional pitch and roll',
 'MOVE STICK    Move past halfway or press an arrow key first']))
# VGA text mode maps bright colours to DAC 56-63. INT 10h mode set restores the default on exit.
palette = ""
for index,rr,gg,bb in [(0,3,5,8),(1,3,6,10),(3,63,42,14),(7,38,44,50),(57,15,22,28),(59,19,55,54),(62,63,46,19),(63,58,60,61)]:
    palette+=f"mov ax,0x1010\n mov bx,{index}\n mov dh,{rr}\n mov cx,{gg*256+bb}\n int 0x10\n"
# Set VGA mode once. Compose the home and input pages on the hidden text
# page, then present all 2,000 cells together after drawing the selector.
asm=f"""
 mov ax,0x3d00
 mov dx,{cmfile}
 int 0x21
 jc boot
 mov bx,ax
 mov ah,0x3f
 mov cx,4
 mov dx,{cmslot}
 int 0x21
 jc cmclose
 cmp ax,4
 jne cmclose
 cmp word ptr [{cmslot}],0x4346
 jne cmclose
 cmp byte ptr [{cmslot+2}],0x4d
 je cmvalid
 cmp byte ptr [{cmslot+2}],0x4c
 jne cmclose
 test byte ptr [{cmslot+3}],128
 jz cmclose
cmvalid:
 mov al,[{cmslot+3}]
 and al,251
 mov [{cmflags}],al
 mov byte ptr [{cmready}],1
cmclose:
 mov ah,0x3e
 int 0x21
 cmp byte ptr [{cmready}],0
 je boot
 mov ax,0x3d00
 mov dx,{lookfile}
 int 0x21
 jc boot
 mov bx,ax
 mov dx,{lookslot}
 mov cx,4
 mov ah,0x3f
 int 0x21
 push ax
 mov ah,0x3e
 int 0x21
 pop ax
 cmp ax,4
 jne invalidlook
 cmp word ptr [{lookslot}],0x4446
 jne invalidlook
 cmp byte ptr [{lookslot+2}],0x47
 jne invalidlook
 mov al,[{lookslot+3}]
 cmp al,14
 ja invalidlook
 cmp al,11
 je invalidlook
 cmp al,3
 je invalidlook
 cmp al,7
 je invalidlook
 mov ah,al
 and al,3
 mov [{graphics}],al
 and ah,12
 mov [{strength}],ah
 jmp boot
invalidlook:
 mov byte ptr [{lookslot}],0
boot:
 mov ax,3
 int 0x10
 {palette}
 mov ah,1
 mov cx,0x2000
 int 0x10
start:
 mov ax,0xb800
 cmp byte ptr [{review}],0
 jne page_ready
 cmp byte ptr [{sel}],2
 ja page_ready
 mov ax,0xb900
page_ready:
 mov es,ax
 xor di,di
 mov ax,0x1120
 mov cx,2000
 cld
 rep stosw
 xor bx,bx
 cmp byte ptr [{review}],0
 je mainpage
 mov bl,byte ptr [{pending}]
 shl bx,1
 mov si,word ptr [bx+{previews}]
 jmp draw
mainpage:
 mov bl,byte ptr [{sel}]
 mov si,{uppage}
 cmp bl,255
 je draw
 shl bx,1
 mov si,word ptr [bx+{screenptr}]
draw:
 lodsw
 cmp ax,0xffff
 je drawn
 mov di,ax
 lodsb
 mov ah,al
 lodsb
 xor cx,cx
 mov cl,al
chars:
 lodsb
 stosw
 loop chars
 jmp draw

drawn:
 cmp byte ptr [{review}],0
 jne preflight
 cmp byte ptr [{sel}],255
 je checkversion
 cmp byte ptr [{sel}],3
 jb normalpage
 cmp byte ptr [{sel}],7
 je chooseflight
 ja bookkeys
 jmp guidekeys
bookkeys:
 call waitinput
 cmp ah,1
 je back
 cmp ah,0x10
 je bookprev
 cmp ah,0x06
 je bookprev
 cmp ah,0x4b
 je bookprev
 cmp ah,0x48
 je bookprev
 cmp ah,0x0d
 je bookprev
 cmp ah,0x11
 je booknext
 cmp ah,0x0b
 je booknext
 cmp ah,0x4d
 je booknext
 cmp ah,0x50
 je booknext
 cmp ah,0x1c
 je booknext
 cmp ah,0x0c
 jne bookkeys
booknext:
 inc byte ptr [{sel}]
 cmp byte ptr [{sel}],{len(screens)}
 jb start
 mov byte ptr [{sel}],8
 jmp start
bookprev:
 dec byte ptr [{sel}]
 cmp byte ptr [{sel}],8
 jae start
 mov byte ptr [{sel}],{len(screens)-1}
 jmp start
guidekeys:
 call waitinput
 cmp ah,1
 je back
 cmp ah,0x1c
 je printpage
 cmp ah,0x10
 je pgprev
 cmp ah,0x06
 je pgprev
 cmp ah,0x0d
 je pgprev
 cmp ah,0x4b
 je pgprev
 cmp ah,0x48
 je pgprev
 cmp ah,0x0b
 je pgnext
 cmp ah,0x0c
 je pgnext
 cmp ah,0x4d
 je pgnext
 cmp ah,0x50
 je pgnext
 cmp ah,0x11
 jne guidekeys
pgnext:
 inc byte ptr [{sel}]
 cmp byte ptr [{sel}],7
 jb start
 mov byte ptr [{sel}],3
 jmp start
pgprev:
 dec byte ptr [{sel}]
 cmp byte ptr [{sel}],3
 jae start
 mov byte ptr [{sel}],6
 jmp start
printpage:
 mov ax,3
 int 0x10
 mov al,[{sel}]
 cmp al,6
 jne steamcard
 mov al,14
 cmp byte ptr [{style}],1
 jne marker
 inc al
 jmp marker
steamcard:
 add al,5
 cmp byte ptr [{style}],1
 jne marker
 add al,3
marker:
 mov ah,0x4c
 int 0x21
chooseflight:
 xor ax,ax
 mov al,[{pick}]
 mov bl,7
 div bl
 mov bl,7
 mul bl
 mov bl,al
 mov ah,62
 mul ah
 mov si,{missiontexts}
 add si,ax
 mov byte ptr [{latch}],bl
 mov di,814
 xor bx,bx
row:
 mov ah,0x1f
 mov dl,bl
 add dl,byte ptr [{latch}]
 cmp dl,byte ptr [{pick}]
 jne unselected
 mov ah,0x30
unselected:
 mov cx,62
nextchar:
 lodsb
 stosw
 loop nextchar
 add di,36
 inc bl
 cmp bl,7
 jb row
 mov di,2094
 call status12
 xor ax,ax
 mov al,[{pick}]
 mov bx,264
 mul bx
 mov si,{summary}
 add si,ax
 mov di,2254
 mov bx,4
 mov ah,0x1b
briefrow:
 mov cx,66
briefchar:
 lodsb
 stosw
 loop briefchar
 add di,28
 dec bx
 jnz briefrow
waitkey:
 call waitinput
 cmp ah,1
 je cancel12
 cmp ah,0x1c
 je selected12
 cmp ah,0x22
 je toggleai
 cmp ah,0x4b
 je up7
 cmp ah,0x4d
 je down7
 cmp ah,0x10
 je prev12
 cmp ah,0x48
 je prev12
 cmp ah,0x0d
 je prev12
 cmp ah,0x11
 je next12
 cmp ah,0x50
 je next12
 cmp ah,0x0c
 je next12
 cmp ah,0x06
 je up7
 cmp ah,0x0b
 jne waitkey
down7:
 add byte ptr [{pick}],7
 cmp byte ptr [{pick}],77
 jb chooseflight
 sub byte ptr [{pick}],77
 jmp chooseflight
up7:
 cmp byte ptr [{pick}],7
 jae subtract
 add byte ptr [{pick}],77
subtract:
 sub byte ptr [{pick}],7
 jmp chooseflight
next12:
 inc byte ptr [{pick}]
 cmp byte ptr [{pick}],77
 jb chooseflight
 mov byte ptr [{pick}],0
 jmp chooseflight
prev12:
 dec byte ptr [{pick}]
 cmp byte ptr [{pick}],77
 jb chooseflight
 mov byte ptr [{pick}],76
 jmp chooseflight
toggleai:
 xor byte ptr [{variant}],1
 jmp chooseflight
selected12:
 mov byte ptr [{focus}],0
 jmp back
cancel12:
 mov al,[{savepick}]
 mov [{pick}],al
 mov al,[{savevar}]
 mov [{variant}],al
 jmp back
status12:
 mov al,[{variant}]
 mov ah,77
 mul ah
 add al,[{pick}]
 mov [{route}],al
 mov ah,66
 mul ah
 mov si,{routes}
 add si,ax
 mov ah,0x1e
 mov cx,66
show12:
 lodsb
 stosw
 loop show12
 .byte 0x66,0xc3
normalpage:
 cmp byte ptr [{sel}],2
 je regular
 mov di,814
 call status12
regular:
 mov byte ptr [{latch}],0
 cmp byte ptr [{sel}],2
 jne poll
 xor ax,ax
 int 0x33
poll:
 call readport
 cmp bl,128
 ja invalid
 cmp bh,128
 ja invalid
 mov byte ptr [{xraw}],bl
 mov byte ptr [{yraw}],bh
 cmp bl,40
 jb excursion
 cmp bl,88
 ja excursion
 cmp bh,40
 jb excursion
 cmp bh,88
 ja excursion
 cmp bl,54
 jb status
 cmp bl,74
 ja status
 cmp bh,54
 jb status
 cmp bh,74
 ja status
 mov byte ptr [{latch}],1
 jmp status
invalid:
 mov byte ptr [{portbtn}],0x30
 mov byte ptr [{xraw}],64
 mov byte ptr [{yraw}],64
 jmp status
excursion:
 cmp byte ptr [{locked}],0
 jne status
 cmp byte ptr [{latch}],1
 jne status
 mov byte ptr [{style}],2
status:
 mov ax,0xb900
 mov es,ax
 cld
 mov al,byte ptr [{style}]
 mov ah,66
 mul ah
 add ax,{info}
 mov si,ax
 mov di,814
 cmp byte ptr [{sel}],2
 je statuspos
 mov di,494
statuspos:
 mov ah,0x30
 cmp byte ptr [{style}],1
 je tint
 cmp byte ptr [{style}],2
 jne words
tint:
 mov ah,0x1b
words:
 mov cx,66
wordloop:
 lodsb
 stosw
 loop wordloop
 cmp byte ptr [{sel}],2
 je bars
 mov al,byte ptr [{graphics}]
 mov ah,66
 mul ah
 add ax,{viewtips}
 mov si,ax
 mov di,1294
 mov ah,0x1f
 mov cx,66
viewtext:
 lodsb
 stosw
 loop viewtext
 mov si,{tip}
 cmp byte ptr [{style}],2
 jne tipline
 add si,66
 cmp byte ptr [{response}],0
 je tipline
 add si,66
tipline:
 mov di,1614
 mov ah,0x1f
 mov cx,66
tiploop:
 lodsb
 stosw
 loop tiploop
 mov di,1774
 mov bl,1
 mov dx,{cmtext}
cmrow:
 mov si,dx
 cmp byte ptr [{cmready}],0
 je cmoffline
 test byte ptr [{cmflags}],bl
 jz cmshow
 add si,66
 cmp bl,128
 jne cmshow
 cmp byte ptr [{cmslot+2}],0x4c
 jne cmshow
 add si,132
 jmp cmshow
cmoffline:
 add si,132
cmshow:
 mov ah,0x1f
 mov cx,66
cmletter:
 lodsb
 stosw
 loop cmletter
 add di,28
 add dx,198
 shl bl,1
 cmp bl,4
 jne cmnext
 mov bl,8
cmnext:
 test bl,bl
 jnz cmrow
 mov si,{strengthtext}
 cmp byte ptr [{strength}],0
 je strengthline
 add si,66
 cmp byte ptr [{strength}],4
 je strengthline
 add si,66
 cmp byte ptr [{strength}],12
 jne strengthline
 add si,66
strengthline:
 mov cx,66
 mov ah,0x1f
strengthletter:
 lodsb
 stosw
 loop strengthletter
 mov al,[{focus}]
 mov ah,160
 mul ah
 mov di,ax
 add di,974
 mov byte ptr es:[di],0x3e
 inc di
 mov cx,66
focusline:
 mov byte ptr es:[di],0x30
 add di,2
 loop focusline
bars:
 mov si,{xraw}
 mov di,1150
 cmp byte ptr [{sel}],2
 je meterpos
 mov di,670
meterpos:
 mov bp,2
meter:
 push di
 mov cx,21
 mov ax,0x19c4
 rep stosw
 pop di
 mov word ptr es:[di+20],0x1bb3
 lodsb
 mov ah,20
 mul ah
 add ax,64
 shr ax,7
 shl ax,1
 mov bx,ax
 mov word ptr es:[bx+di],0x1edb
 add di,72
 dec bp
 jnz meter
 push ds
 push es
 mov ax,0xb900
 mov ds,ax
 mov ax,0xb800
 mov es,ax
 xor si,si
 xor di,di
 mov cx,2000
 rep movsw
 pop es
 pop ds
 mov ah,1
 int 0x16
 jnz getkey
 mov bl,[{xraw}]
 mov bh,[{yraw}]
 call axiskey
 test ah,ah
 jnz other
 cmp byte ptr [{sel}],2
 jne idle
 mov ax,3
 int 0x33
 test bl,1
 jnz mouse_click
 mov ax,11
 int 0x33
 or cx,dx
 jnz motion
idle:
 int 0x28
 jmp poll
mouse_click:
 mov ah,0xfd
 jmp show
motion:
 mov ah,0xfc
 jmp show
getkey:
 xor ah,ah
 int 0x16
 cmp ah,0x48
 je arrow
 cmp ah,0x4b
 je arrow
 cmp ah,0x50
 je arrow
 cmp ah,0x4d
 jne other
arrow:
 cmp byte ptr [{locked}],0
 jne other
 cmp byte ptr [{style}],2
 je other
 mov byte ptr [{style}],1
other:
 cmp byte ptr [{sel}],2
 je intest
 cmp ah,0x48
 je previtem
 cmp ah,0x0d
 je previtem
 cmp ah,0x4b
 je previtem
 cmp ah,0x06
 je previtem
 cmp ah,0x50
 je nextitem
 cmp ah,0x0c
 je nextitem
 cmp ah,0x4d
 je nextitem
 cmp ah,0x0b
 je nextitem
 cmp ah,0x1c
 jne dispatch
 xor bx,bx
 mov bl,[{focus}]
 mov ah,[bx+{commands}]
 cmp ah,0xe0
 jb dispatch
 cmp byte ptr [{cmready}],0
 je poll
 cmp ah,0xe2
 jne feedbackbutton
 add byte ptr [{strength}],4
 cmp byte ptr [{strength}],16
 jb poll
 mov byte ptr [{strength}],0
 jmp poll
feedbackbutton:
 mov cl,ah
 sub cl,0xe0
 mov ah,1
 shl ah,cl
 cmp ah,128
 jne cmtoggle
 test byte ptr [{cmflags}],128
 jz cmtoggle
 cmp byte ptr [{cmslot+2}],0x4c
 je fmselect
 mov byte ptr [{cmslot+2}],0x4c
 jmp poll
fmselect:
 mov byte ptr [{cmslot+2}],0x4d
cmtoggle:
 xor byte ptr [{cmflags}],ah
 jmp poll
previtem:
 dec byte ptr [{focus}]
 cmp byte ptr [{focus}],17
 jb start
 mov byte ptr [{focus}],16
 jmp start
nextitem:
 inc byte ptr [{focus}]
 cmp byte ptr [{focus}],17
 jb start
 mov byte ptr [{focus}],0
 jmp start
dispatch:
 cmp ah,0x17
 jne notinput
 mov byte ptr [{locked}],1
 cmp byte ptr [{style}],2
 je forcekeyboard
 mov byte ptr [{style}],2
 jmp poll
forcekeyboard:
 mov byte ptr [{style}],1
 jmp poll
notinput:
 cmp ah,0x33
 jne notgraphics
 inc byte ptr [{graphics}]
 cmp byte ptr [{graphics}],3
 jb poll
 mov byte ptr [{graphics}],0
 jmp poll
notgraphics:
 cmp ah,0x34
 je tryupdate
 cmp ah,0x16
 je tryupdate
 cmp ah,1
 je quit
 cmp ah,0x25
 je openbook
 cmp ah,0x39
 je opencards
 cmp ah,0x30
 je openmission
 cmp ah,0x22
 je shape
 cmp ah,0x11
 je cycle
 cmp ah,0x14
 je testpage
 cmp ah,0x1c
 jne poll
 cmp byte ptr [{style}],0
 jne optionscreen
 mov byte ptr [{style}],1
 cmp byte ptr [{latch}],1
 jne optionscreen
 mov byte ptr [{style}],2
 jmp optionscreen
tryupdate:
 mov byte ptr [{sel}],255
 jmp start
checkversion:
 mov ax,0x3d02
 mov dx,{upname}
 int 0x21
 jc nothosted
 mov bx,ax
 mov ah,0x3f
 mov dx,{upbuf}
 mov cx,8
 int 0x21
 jc invalidslot
 cmp ax,8
 jne invalidslot
 mov si,{upbuf}
 mov di,{upmagic}
 mov cx,8
checkmagic:
 lodsb
 cmp al,byte ptr [di]
 jne invalidslot
 inc di
 loop checkmagic
 mov ah,0x40
 mov dx,{uprequest}
 mov cx,1
 int 0x21
 jc invalidslot
 cmp ax,1
 jne invalidslot
 mov ah,0x3e
 int 0x21
 xor ah,ah
 int 0x1a
 mov word ptr [{uptime}],dx
 mov word ptr [{upread}],dx
upwait:
 int 0x28
 mov ah,1
 int 0x16
 jnz upkeyboard
 call readport
 call axiskey
 jmp cancelexit
upkeyboard:
 xor ah,ah
 int 0x16
cancelexit:
 cmp ah,1
 je back
upclock:
 xor ah,ah
 int 0x1a
 mov ax,dx
 sub ax,word ptr [{uptime}]
 cmp ax,220
 jae upslow
 mov ax,dx
 sub ax,word ptr [{upread}]
 cmp ax,3
 jb upwait
 mov word ptr [{upread}],dx
 mov ax,0x3d00
 mov dx,{upname}
 int 0x21
 jc upwait
 mov bx,ax
 mov ah,0x3f
 mov dx,{upbuf}
 mov cx,141
 int 0x21
 push ax
 mov ah,0x3e
 int 0x21
 pop ax
 cmp ax,141
 jne upwait
 cmp byte ptr [{upbuf+8}],33
 jne upwait
 mov si,{upbuf+9}
 jmp reportupdate
invalidslot:
 mov ah,0x3e
 int 0x21
nothosted:
 mov si,{upnone}
 jmp reportupdate
upslow:
 mov si,{upslow}
reportupdate:
 mov ax,0xb800
 mov es,ax
 cld
 mov di,1454
 mov cx,66
 mov ah,0x1e
upline:
 lodsb
 stosw
 loop upline
 mov di,1774
 mov cx,66
 mov ah,0x1f
updetails:
 lodsb
 stosw
 loop updetails
updclose:
 call waitinput
 cmp ah,1
 je back
 cmp ah,0x1c
 jne updclose
 jmp back
openbook:
 mov byte ptr [{sel}],8
 jmp start
opencards:
 mov byte ptr [{sel}],3
 jmp start
openmission:
 mov al,[{pick}]
 mov [{savepick}],al
 mov al,[{variant}]
 mov [{savevar}],al
 mov byte ptr [{sel}],7
 jmp start
shape:
 cmp byte ptr [{style}],2
 jne poll
 xor byte ptr [{response}],1
 jmp poll
cycle:
 xor byte ptr [{choice}],1
back:
 mov al,byte ptr [{choice}]
 mov byte ptr [{sel}],al
 jmp start
testpage:
 mov byte ptr [{sel}],2
 jmp start
quit:
 mov ax,3
 int 0x10
 mov ax,0x4c07
 int 0x21
optionscreen:
 mov al,byte ptr [{choice}]
 mov byte ptr [{pending}],al
 mov byte ptr [{review}],1
 jmp start
preflight:
 mov di,2574
 call status12
reviewkey:
 call waitinput
 cmp ah,1
 je dismiss
 cmp ah,0x1c
 je approve
 cmp ah,0x11
 je difficulty
 cmp ah,0x4b
 je difficulty
 cmp ah,0x4d
 je difficulty
 cmp ah,0x48
 je difficulty
 cmp ah,0x50
 je difficulty
 cmp ah,0x0d
 je difficulty
 cmp ah,0x0c
 je difficulty
 cmp ah,0x06
 je difficulty
 cmp ah,0x0b
 jne reviewkey
difficulty:
 xor byte ptr [{pending}],1
 jmp start
dismiss:
 mov byte ptr [{review}],0
 jmp back
approve:
 mov al,byte ptr [{pending}]
 mov byte ptr [{choice}],al
begin:
 cmp byte ptr [{cmready}],0
 je saveroute
 cmp byte ptr [{lookslot}],0
 je savefeedback
 mov al,[{graphics}]
 or al,[{strength}]
 mov [{lookslot+3}],al
 mov ax,0x3d02
 mov dx,{lookfile}
 int 0x21
 jc quit
 mov bx,ax
 mov dx,{lookslot}
 mov cx,4
 mov ah,0x40
 int 0x21
 jc quit
 cmp ax,4
 jne quit
 mov ah,0x3e
 int 0x21
 jc quit
savefeedback:
 mov al,[{cmflags}]
 cmp al,0
 je cmwrite
 cmp byte ptr [{graphics}],0
 jne cmwrite
 or al,4
cmwrite:
 mov [{cmslot+3}],al
 mov ax,0x3d02
 mov dx,{cmfile}
 int 0x21
 jc quit
 mov bx,ax
 mov dx,{cmslot}
 mov cx,4
 mov ah,0x40
 int 0x21
 jc quit
 cmp ax,4
 jne quit
 mov ah,0x3e
 int 0x21
 jc quit
saveroute:
 mov ah,0x3c
 xor cx,cx
 mov dx,{fn}
 int 0x21
 jc quit
 mov bx,ax
 mov dx,{route}
 mov cx,1
 mov ah,0x40
 int 0x21
 jc quit
 cmp ax,1
 jne quit
 mov ah,0x3e
 int 0x21
 jc quit
 mov ax,3
 int 0x10
 mov al,byte ptr [{style}]
 add al,al
 dec al
 cmp al,3
 jne addchoice
 cmp byte ptr [{response}],0
 je addchoice
 add al,2
addchoice:
 add al,byte ptr [{choice}]
 mov bl,byte ptr [{graphics}]
 test byte ptr [{cmslot+3}],4
 jz routegraphics
 cmp byte ptr [{cmready}],0
 je routegraphics
 mov bl,1
routegraphics:
 shl bl,4
 add al,bl
 mov ah,0x4c
 int 0x21
intest:
 cmp ah,1
 je back
special:
 cmp ah,0x19
 jne checko
 cmp al,0
 jne show
 mov ah,0x68
 jmp show
checko:
 cmp ah,0x18
 jne checkt
 cmp al,0
 jne show
 mov ah,0x69
 jmp show
checkt:
 cmp ah,0x14
 jne show
 cmp al,0x14
 jne cap
 mov ah,0x6a
 jmp show
cap:
 cmp al,0x54
 jne show
 mov ah,0x6b
show:
 mov byte ptr [{last}],ah
 mov si,{names}
scan:
 lodsb
 cmp al,byte ptr [{last}]
 je matched
 cmp al,0xfe
 je matched
 add si,66
 jmp scan
matched:
 mov ax,0xb900
 mov es,ax
 mov ah,0x30
 mov cx,66
 mov di,1774
print:
 lodsb
 stosw
 loop print
 jmp poll

waitinput:
 mov ah,1
 int 0x16
 jnz bioskey
 call readport
 call axiskey
 test ah,ah
 jnz returnkey
 int 0x28
 jmp waitinput
bioskey:
 xor ah,ah
 int 0x16
returnkey:
 .byte 0x66,0xc3
readport:
 mov dx,0x201
 xor bx,bx
 mov cx,135
 cli
 out dx,al
sample:
 in al,dx
 test al,1
 jz sy
 inc bl
sy:
 test al,2
 jz step
 inc bh
step:
 loop sample
 sti
 and al,0x30
 mov byte ptr [{portbtn}],al
 .byte 0x66,0xc3
axiskey:
 cmp bl,128
 ja disarm
 cmp bh,128
 ja disarm
 mov al,[{portbtn}]
 cmp al,0x20
 je buttonone
 cmp al,0x10
 je buttontwo
 cmp bl,48
 jb horizontal
 cmp bl,80
 ja horizontal
 cmp bh,15
 jb stickup
 cmp bh,113
 ja stickdown
 cmp bh,48
 jb resetaxis
 cmp bh,80
 ja resetaxis
 mov byte ptr [{armed}],1
 jmp resetaxis
horizontal:
 cmp bh,48
 jb resetaxis
 cmp bh,80
 ja resetaxis
 cmp bl,15
 jb stickleft
 cmp bl,113
 jbe resetaxis
 mov bl,28
 jmp holdaxis
stickleft:
 mov bl,1
 jmp holdaxis
stickup:
 mov bl,13
 jmp holdaxis
stickdown:
 mov bl,12
holdaxis:
 cmp byte ptr [{armed}],0
 je noaxis
 cmp byte ptr [{sel}],2
 jne tickaxis
 cmp bl,1
 jne resetaxis
tickaxis:
 xor ah,ah
 int 0x1a
 cmp [{candidate}],bl
 je compareaxis
 mov [{candidate}],bl
 mov [{started}],dx
 jmp noaxis
compareaxis:
 sub dx,[{started}]
 cmp bl,12
 je vertical
 cmp bl,13
 je vertical
 cmp dx,12
 jb noaxis
 jmp axispress
vertical:
 cmp dx,5
 jb noaxis
 jmp axispress
buttonone:
 mov bl,28
 jmp checkarm
buttontwo:
 mov bl,1
checkarm:
 cmp byte ptr [{armed}],0
 je noaxis
axispress:
 mov byte ptr [{armed}],0
 mov byte ptr [{candidate}],0
 mov ah,bl
 xor al,al
 .byte 0x66,0xc3
disarm:
 mov byte ptr [{armed}],0
resetaxis:
 mov byte ptr [{candidate}],0
noaxis:
 xor ah,ah
 .byte 0x66,0xc3
"""
code=bytes(ks.asm(asm,addr=0x103+len(data))[0])
assert len(data)+len(code)<62000
(out/'DECK.COM').write_bytes(b'\xe9'+struct.pack('<H',len(data))+data+code)
print('DECK.COM',len(data)+len(code)+3)
