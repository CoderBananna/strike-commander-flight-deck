"""Draw the hardware callouts and the reference tables from Steam Input bindings."""
from pathlib import Path
from html import escape
import json, sys
ROOT = Path(__file__).resolve().parents[1]
deck = ROOT/'SC-Deck'
maps = json.loads((deck/'Source/map.json').read_text('ascii'))
titles = {'triton':'Steam Controller', 'neptune':'Steam Deck', 'xboxone':'Xbox controller', 'steamcontroller_gordon':'Original Steam Controller'}
out = []
emit = out.append
ink, cyan, gold, muted, edge, base, face = '#f0f6fc','#66e0dc','#ffbe67','#a6bcca','#7792a4','#0a141f','#182936'
def text(x,y,s,size=20,col=ink,weight=500,anc='start',mono=False):
    font='Consolas, DejaVu Sans Mono, monospace' if mono else 'Arial, Helvetica, sans-serif'
    emit(f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}" font-weight="{weight}" text-anchor="{anc}" fill="{col}">{escape(s).replace("  ",chr(160)*2)}</text>')
def path(d,stroke=edge,width=2,fill='none'):
    emit(f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round"/>')
def rect(x,y,w,h,r=0,fill=face,stroke='none',width=2):
    emit(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{width}"/>')
def circle(x,y,r,stroke=edge,fill=base,width=2):
    emit(f'<circle cx="{x}" cy="{y}" r="{r}" stroke="{stroke}" stroke-width="{width}" fill="{fill}"/>')
def stick(x,y):
    for r,co,b in [(29,edge,base),(22,muted,face),(16,'#476072',base)]:circle(x,y,r,co,b)
    path(f'M{x-6} {y}h12m-6 -6v12',cyan,1.5)
def dpad(x,y):
    path(f'M{x-10} {y-29}h20v19h19v20h-19v19h-20v-19h-19v-20h19Z',muted,2,base)
    circle(x,y,5,edge,face)
def buttons(x,y,r=24):
    for l,i,j,c in [('Y',0,-r,gold),('X',-r,0,'#87caff'),('A',0,r,'#8ede9f'),('B',r,0,'#ff948a')]:
        circle(x+i,y+j,r*.45,c)
        text(x+i,y+j+5,l,14,c,700,'middle')
def pad(x,y,a):
    emit(f'<g transform="translate({x} {y}) rotate({a})">')
    rect(-44,-43,88,86,11,base,muted)
    path('M-9 0h18M0 -9v18',edge,1)
    emit('</g>')
def call(x,y,left,hint,action,top,anchor=False):
    # x & y are local to the device, with the middle of the upper edge at (0,0).
    sign=-1 if left else 1
    tx=sign*367
    if anchor:
        path(f'M{x} {y}V{top+35}H{tx}',cyan,1.6)
    else:
        path(f'M{x} {y}H{sign*max(187,abs(x))}L{sign*217} {top+35}H{tx}',cyan,1.6)
    circle(x,y,4,base,cyan,1)
    align='start' if left else 'end'
    text(tx,top,hint,17,gold,700,align,True)
    text(tx,top+25,action,21,ink,700,align)
def device(model,rear):
    xb=model=='xboxone'
    portable=model=='neptune'
    old='gordon' in model
    emit(f'<g transform="translate({1190 if rear else 410} 237)">')
    if portable:
        rect(-216,22,432,203,36,face,muted,2.5)
        for i in [-1,1]:
            emit(f'<g transform="scale({i},1)">')
            path('M135 23H176Q201 20 207 37L200 43L135 36Z',edge,2,base)
            path('M145 32V213',edge,1)
            if rear:
                path('M147 35L186 40Q205 44 199 66L149 61Z',muted,2,base)
                for y in [105,160]:rect(149,y,34,41,10,base,muted)
                path('M141 78H178Q205 80 206 115V190Q206 213 184 217L141 214',edge,1.5)
            else:
                rect(143,183,30,13,6,base,edge)
                rect(180,32,17,9,3,base,muted)
                rect(150,115,49,50,6,base,muted)
            emit('</g>')
        if rear:
            for i in range(12):rect(-101+i*9,144,4,38,2,base)
            for x in [-120,120]:
                for y in [46,199]:circle(x,y,3)
            rect(-39,93,78,36,5,face,edge)
        else:
            rect(-117,41,234,162,9,base,edge)
            rect(-109,50,218,144,3,'#10232f')
            path('M-78 122h56m44 0h56M0 105v34M-36 88H36M-36 156H36',edge,1.5)
            circle(0,122,23,cyan,'none',1.5)
            stick(-131,71);stick(131,71)
            dpad(-185,79);buttons(182,77,20)
    else:
        if xb:
            shell='M0 14Q70 9 121 14Q165 18 183 86Q213 177 210 238C209 290 183 303 155 274L92 206Q78 194 58 194H-58Q-78 194 -92 206L-155 274C-183 303 -209 290 -210 238Q-213 177 -183 86Q-165 18 -121 14Q-70 9 0 14Z'
        else:
            shell='M0 9Q63 7 115 4Q160 2 178 63C204 142 224 221 198 260C178 288 125 290 114 253L106 233Q101 217 76 217H-76Q-101 217 -106 233L-114 253C-125 290 -178 288 -198 260C-224 221 -204 142 -178 63Q-160 2 -115 4Q-63 7 0 9Z'
        for i in [-1,1]:
            emit(f'<g transform="scale({i},1)">')
            path('M88 21V-1C107 -10 151 -10 154 22L150 38Z',edge,2,base)
            emit('</g>')
        path(shell,muted,2.5,face)
        for i in [-1,1]:
            emit(f'<g transform="scale({i},1)">')
            if rear:
                path('M85 7Q123 -3 153 22L155 36Q115 20 88 36Z',muted,2,base)
                path('M83 33Q130 18 155 39Q164 65 132 66L99 64Q81 58 83 33Z',muted,2,base)
                if not xb:
                    if old:path('M78 103Q118 80 124 115L140 184Q103 207 90 166Z',muted,2,base)
                    else:
                        path('M91 102Q114 91 118 123L109 145Q91 145 85 115Z',muted,2,base)
                        path('M105 169Q127 156 131 183L123 207Q105 203 101 178Z',muted,2,base)
                path('M93 77Q150 53 166 111Q196 210 157 269',edge,1.4)
                circle(157,99,3);circle(166,234,3)
            elif not xb and not old:
                path('M137 118C193 124 157 242 165 277',edge,1.4)
            emit('</g>')
        if rear:
            if xb:
                rect(-78,65,156,89,8,base,edge)
                path('M-13 134H13M-13 140H13',edge)
            else:
                rect(-25,45,50,14,6,base,edge)
                for x in [-14,0,14]:circle(x,52,2)
        else:
            circle(0,36 if xb else 58,15,muted)
            rect(-83 if not xb else -49,47 if xb else 23,24,12,6,base,muted)
            rect(25 if xb else 59,47 if xb else 23,24,12,6,base,muted)
            if xb:
                stick(-119,77);dpad(-67,146);stick(67,146);buttons(119,76,27)
            elif old:
                for x in [-123,123]:
                    circle(x,85,56,muted);circle(x,85,48,edge)
                stick(-57,168);buttons(56,164,26)
            else:
                dpad(-128,66);buttons(128,66)
                stick(-58,96);stick(58,96)
                pad(-83,163,9);pad(83,163,-9)
                rect(-16,164,32,15,7,base,edge)
    for left in (True,False):
        sign=-1 if left else 1
        if rear:
            side='R' if left else 'L'
            call(sign*(161 if portable else 102),27 if portable else 13,left,side+('B' if xb else '1'),'Right rudder' if left else 'Left rudder',-56,True)
            call(sign*(188 if portable else 145),50 if portable else 48,left,side+('T' if xb else '2'),'Fire weapon' if left else 'Next target',34)
            if not xb:
                call(sign*(172 if portable else 104),125 if portable else 122,left,('RIGHT GRIP' if left else 'LEFT GRIP') if old else side+'4','Chaff' if left else 'Flare',113)
                if not old:
                    call(sign*(172 if portable else 117),179 if portable else 186,left,side+'5','Target track' if left else 'Hold for more',202)
        else:
            call(sign*(188 if portable else 37 if xb else 71),37 if portable else 53 if xb else 29,left,
                 ('VIEW / BACK' if xb else 'VIEW') if left else ('MENU / START' if xb else 'MENU'),
                 ('Hold for more' if xb or old else 'Pause') if left else 'Options',-56,True)
            if old:
                call(sign*158,86,left,'LEFT PAD' if left else 'RIGHT PAD','Power' if left else 'Views',38)
                call((-79 if left else 100),165,left,'STICK' if left else 'A B X Y','Pitch / roll' if left else 'Weapons',155)
            elif xb:
                call((-145 if left else 164),77,left,'LEFT STICK' if left else 'A B X Y','Pitch / roll' if left else 'Weapons',41)
                call(sign*90,146,left,'D-PAD' if left else 'RIGHT STICK','Power' if left else 'Views',132)
            else:
                call((sign*(197 if portable else 145) if left else (217 if portable else 170)),78 if portable else 66,left,'D-PAD' if left else 'A B X Y','Power' if left else 'Weapons',41)
                call(sign*(139 if portable else 77),110 if portable else 103,left,'LEFT STICK' if left else 'RIGHT STICK','Pitch / roll' if left else 'Views',121)
                call(sign*(170 if portable else 99),152 if portable else 169,left,'LEFT PAD' if left else 'RIGHT PAD','Systems' if left else 'Cameras',202)
    if xb:
        text(0,227,'HOLD VIEW' if rear else 'STICK PRESS',18,gold,700,'middle',True)
        text(0,254,'A  Flare   B  Chaff' if rear else 'L  Brakes   R  Forward',18,ink,700,'middle')
    emit('</g>')
def chart(model,number):
    out.clear()
    xb=model=='xboxone'
    old='gordon' in model
    name=titles[model]
    sub=['FOUR GRIPS','BUILT-IN CONTROLS','ONE  /  SERIES  /  360','TWO GRIPS'][number-1]
    emit(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1600 1100" role="img" aria-label="Strike Commander flight controls for {name}">')
    rect(0,0,1600,1100,0,base)
    path('M40 50L58 25H70L57 43H70L65 50ZM70 50L88 25H100L82 50Z','none',0,gold)
    path('M87 50L93 42H104L98 50Z','none',0,cyan)
    text(120,46,'FLIGHT DECK   /   STRIKE COMMANDER',21,gold,700,mono=True)
    text(39,105,name,51,ink,700)
    text(1560,47,f'PILOT REFERENCE     /     0{number}',19,cyan,700,'end',True)
    text(1560,100,sub,23,muted,700,'end',True)
    path('M40 129H1560M800 155V530M40 551H1560','#334b5e')
    for i in range(2):
        text(410+i*780,175,['FRONT','REAR'][i],18,muted,700,'middle',True)
        device(model,i)
    groups=maps[model]
    def table(src,alt=False):
        labels={'dpad_north':'↑','dpad_east':'→','dpad_south':'↓','dpad_west':'←','click':'Press'}
        buttons={'touch_menu_button_'+str(i+1):d for i,d in enumerate('↑→↓←')}
        values={'Back':'Back / Esc','Full afterburner':'Afterburner','Pitch forward':'Nose down','Single target track':'Target track',
                'Player and target':'You + target','Damage and fuel':'Damage / fuel'}
        lines=[]
        for control,button,key,desc,shift in groups:
            if control==src and shift==alt:
                lab=labels.get(button,buttons.get(button,button[-1].upper()))
                if ' - ' in desc:desc=desc.split(' - ')[1]
                lines.append((lab,values.get(desc,desc)))
        return lines
    def panel(x,y,heading,entries,alt=False):
        accent=gold if alt else cyan
        text(x,y,heading,19,accent,700,mono=True)
        path(f'M{x} {y+14}h344','#314658',1.6)
        for j,(btn,act) in enumerate(entries):
            pos=y+48+j*32
            text(x,pos,btn,23 if btn in '↑→↓←' else 20,accent,700)
            text(x+88,pos,act,22,ink,500)
    layer='VIEW' if xb or old else 'L5'
    if xb:
        a=[('LEFT STICK',table('joystick')),('RIGHT STICK',table('right_joystick')),('POWER  /  D-PAD',table('dpad')),('FACE BUTTONS',table('button_diamond'))]
        b=[('VIEW + FACE BUTTONS',table('button_diamond',True)),('VIEW + RIGHT STICK',table('right_joystick',True)),('VIEW + D-PAD',table('dpad',True)),('FIRST INTERCEPT',[('X','Select a missile'),('LT','Cycle targets'),('Check','Lock and range'),('RT','Fire')])]
    elif old:
        a=[('STICK',table('joystick')),('LEFT PAD',table('left_trackpad')),('RIGHT PAD',table('right_trackpad')),('FACE BUTTONS',table('button_diamond'))]
        b=[('VIEW + FACE BUTTONS',table('button_diamond',True)),('VIEW + LEFT PAD',table('left_trackpad',True)),('VIEW + RIGHT PAD',table('right_trackpad',True)),('FIRST INTERCEPT',[('X','Select a missile'),('L2','Cycle targets'),('Check','Lock and range'),('R2','Fire')])]
    else:
        a=[('D-PAD',table('dpad')),('LEFT PAD',table('left_trackpad')),('RIGHT PAD',table('right_trackpad')),('FACE BUTTONS',table('button_diamond'))]
        b=[('L5 + D-PAD',table('dpad',True)),('L5 + LEFT PAD',table('left_trackpad',True)),('L5 + RIGHT STICK',table('right_joystick',True)),('L5 + FACE OR RIGHT PAD',[(k+'   '+d,v) for (k,v),d in zip(table('button_diamond',True),'↓→←↑')])]
        text(42,591,'L3',22,cyan,700)
        text(89,591,'Brakes',22)
        text(253,591,'LEFT STICK',20,cyan,700)
        text(399,591,'↑  Nose down     ↓  Pull up     ↔  Roll',22)
        text(825,591,'RIGHT STICK',20,cyan,700)
        text(991,591,'↑  Forward     ↓  Rear     ↔  Look     R3  Forward',22)
    for i,info in enumerate(a):panel(42+390*i,600 if xb or old else 650,*info)
    for i,info in enumerate(b):panel(42+390*i,836 if xb or old else 855,*info,True)
    path('M40 1048H1560','#334b5e',1.5)
    hint='Hold View (Back on 360) first. Release it after the command. Press the right stick for forward view.' if xb else 'Touch a pad to preview the radial menu. Slide to a command and click. Hold '+layer+' first for alternate commands.'
    hint+='  Deck home screen  /  '+('RB' if xb else 'R1')+' checks for updates.'
    text(42,1081,hint,17,muted)
    text(1558,1081,'FD   /   1.6.2',18,gold,700,'end',True)
    emit('</svg>')
    return '\n'.join(out)
charts={k:chart(k,i) for i,k in enumerate(titles,1)}
docs=ROOT/'docs'
docs.mkdir(exist_ok=True)
for model,svg in charts.items():
    (docs/(model+'.svg')).write_text(svg+'\n',encoding='utf8',newline='\n')
html=deck/'Controls.html'
s=html.read_text('utf8')
a=s.index('/*ART*/')+7
b=s.index('/*ENDART*/',a)
html.write_text(s[:a]+'const charts='+json.dumps(charts,separators=(',',':'))+';'+s[b:],encoding='utf8',newline='\n')
if len(sys.argv)==2:
    pdf='''<!doctype html><meta charset=utf-8><title>Strike Commander | Flight Deck controller reference</title>
    <style>@page{size:A4 landscape;margin:0}body{margin:0}section{box-sizing:border-box;width:296mm;height:209mm;padding:5mm;display:flex;align-items:center;break-after:page}section:last-child{break-after:auto}svg{width:100%;height:auto;print-color-adjust:exact;-webkit-print-color-adjust:exact}</style>'''
    Path(sys.argv[1]).write_text(pdf+''.join('<section>'+svg+'</section>' for svg in charts.values()),encoding='utf8')
