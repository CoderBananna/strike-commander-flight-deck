"""Emit Steam Input KeyValues. Preserve duplicate group / activator / binding keys."""
from pathlib import Path
import json
out=Path(__file__).resolve().parent.parent
def kv(pairs,n=0):
    s=''
    for k,v in pairs:
        pad='\t'*n
        s+=pad+'"'+k+'"'
        if isinstance(v,list):
            s+='\n'+pad+'{\n'+kv(v,n+1)+pad+'}\n'
        else:
            assert '"' not in str(v)
            s+='\t\t"'+str(v)+'"\n'
    return s
card={}
def emit(model,name,old=False,analog=False):
    xbox=model.startswith('xbox') or model in ('ps4','ps5','switch_pro')
    fields=[('version','3'),('revision','3'),('game','Strike Commander'),
            ('title','Strike Commander - Controller to '+('Joystick' if analog else 'Keyboard')+' - '+name),
            ('description',('Proportional stick.' if analog else 'Arrow keys.')+(' Hold View for flare, chaff and systems. Press RS for forward view.' if xbox else ' Both pads use radial menus. Click to select. Hold '+('View' if old else 'L5')+' for alternate menus.'+('' if old else ' Press R3 for forward view.'))),
            ('controller_type','controller_'+model),('major_revision',1),('minor_revision',2)]
    if model in ('ps4','ps5','switch_pro'):
        label={'ps4':'Share','ps5':'Create','switch_pro':'Minus'}[model]
        fields[4]=('description',fields[4][1].replace('Hold View','Hold '+label).replace('Press RS','Press right stick'))
    routes=[]
    rows=[]
    shifts=[]
    def group(src,mode,buttons,options=(),alt=False,menu=None):
        i=len(routes)
        routes.append((str(i),src+' active'+(' modeshift' if alt else '')))
        if alt:
            shifts.append('mode_shift '+src+' '+str(i))
        inp=[]
        for button,act in buttons.items():
            if act=='shift':
                triggers=[('Full_Press',[('bindings',[('binding',shift)]),('settings',[('interruptable','0')])]) for shift in shifts]
                assert triggers
            else:
                code,title=act
                cmds=[]
                for key in code.split('+'):
                    event='key_press '+key
                    cmds.append(('binding',event+', '+title+(', , ' if menu else '')))
                triggers=[('Full_Press',[('bindings',cmds)])]
                rows.append([src,button,code,title,alt])
            inp.append((button,[('activators',triggers)]))
        meta=[('name',menu),('description','')] if menu else []
        fields.append(('group',[('id',i),('mode',mode),*meta,('inputs',inp),('settings',list(options))]))
    def radial(src,title,acts,alt=False):
        # The centre (button 0) is intentionally unbound. Touch to preview, click to commit.
        buttons={'touch_menu_button_'+str(i):act for i,act in enumerate(acts,1)}
        group(src,'radial_menu',buttons,[('touchmenu_button_fire_type',0),
              ('touch_menu_show_labels',1),('touch_menu_opacity',84)],alt,title)
    def diamond(acts,alt=False):
        group('button_diamond','four_buttons',{'button_'+k:act for k,act in zip('abxy',acts)},alt=alt)
    def pad(src,acts,alt=False,fly=False):
        b=dict(zip(('dpad_north','dpad_east','dpad_south','dpad_west','click'),acts))
        opts=[('requires_click',int(src=='left_trackpad')),('layout',0 if fly else 1)]
        if 'joystick' in src:
            opts.append(('deadzone',7700 if fly else 15200))
        group(src,'dpad',b,opts,alt)
    throttle=[('EQUALS','Power up'),('0','Full afterburner'),('DASH','Power down'),('5','Military power')]
    systems=[('A','Autopilot'),('R','Radar mode'),('L','Gear'),('F','Flaps')]
    diamond([('ENTER','Confirm'),('ESCAPE','Back'),('W','Next weapon'),('G','Guns')])
    if xbox:
        diamond([('SINGLE_QUOTE','Flare'),('SEMICOLON','Chaff'),('Q','Previous weapon'),('K','Single target track')],True)
    else:
        diamond([('C','Radio'),('D','Damage and fuel') if old else ('LEFT_CONTROL+T','Clear target'),('Q','Previous weapon'),
                 ('K','Single target track') if old else ('LEFT_SHIFT+T','Closer target')],True)
    if analog:
        group('joystick','joystick_move',{'click':('B','Brakes')},[('deadzone_inner_radius',2600),('deadzone_outer_radius',32000)])
    else:
        pad('joystick',[('UP_ARROW','Pitch forward'),('RIGHT_ARROW','Roll right'),('DOWN_ARROW','Pull up'),('LEFT_ARROW','Roll left'),('B','Brakes')],fly=True)
    if not xbox:
        # Right pad never emits mouse motion or mouse buttons, even on a layer change.
        if old:
            radial('right_trackpad','Views',[('F1','Forward'),('F4','Look right'),('F5','Rear'),('F3','Look left')])
        else:
            radial('right_trackpad','Cameras',[('Y','Track target'),('F10','Weapon camera'),('H','HUD'),('F2','Chase')])
    group('left_trigger','trigger',{'edge':('T','Next target')})
    group('right_trigger','trigger',{'edge':('SPACE','Fire selected weapon')})
    if not old:
        pad('dpad',throttle)
        pad('dpad',[(str(i),'Radio choice '+str(i)) for i in range(1,5)],True)
        pad('right_joystick',[('F1','Forward'),('F4','Look right'),('F5','Rear'),('F3','Look left'),('F1','Forward')])
        if xbox:
            pad('right_joystick',[('A','Autopilot'),('R','Radar mode'),('L','Gear'),('C','Radio'),('F1','Forward')],True)
        else:
            pad('right_joystick',[('F2','Chase'),('F6','External'),('F10','Weapon camera'),('F7','Player and target'),('F1','Forward')],True)
            radial('left_trackpad','Flight systems',systems)
            radial('left_trackpad','L5 - Navigation',[('N','Map'),('RIGHT_BRACKET','Zoom out'),('D','Damage and fuel'),('LEFT_BRACKET','Zoom in')],True)
    else:
        radial('left_trackpad','Power',throttle)
        radial('left_trackpad','View - Flight systems',systems,True)
    if not xbox:
        # Shift + right pad is a visual alternative to shifted face buttons.
        radial('right_trackpad',('View' if old else 'L5')+' - Commands',[
            ('K','Y - Target track') if old else ('LEFT_SHIFT+T','Y - Closer target'),
            ('D','B - Damage and fuel') if old else ('LEFT_CONTROL+T','B - Clear target'),
            ('C','A - Radio'), ('Q','X - Previous weapon')],True)
    sw={'button_escape':('LEFT_ALT+O','Options'),
        'button_menu':'shift' if (old or xbox) else ('LEFT_ALT+P','Pause'),
        'left_bumper':('COMMA','Left rudder'),'right_bumper':('PERIOD','Right rudder')}
    flare=('SINGLE_QUOTE','Flare')
    chaff=('SEMICOLON','Chaff')
    if old:
        sw.update(button_back_left=flare,button_back_right=chaff)
    elif not xbox:
        sw.update(button_back_left_upper=flare,button_back_right_upper=chaff,
                  button_back_left='shift',button_back_right=('K','Single target track'))
    group('switch','switches',sw)
    fields += [('preset',[('id','0'),('name','Default'),('group_source_bindings',routes)]),
               ('settings',[] if xbox else [('left_trackpad_mode','0'),('right_trackpad_mode','0')])]
    (out/'Layouts'/(('SC_Flight_Joystick_controller_' if analog else 'SC_Flight_Keyboard_controller_')+model+'.vdf')).write_text(kv([('controller_mappings',fields)]),encoding='ascii',newline='\n')
    if not analog:card[model]=rows
    print(model,len(routes),'groups,',len(rows),'commands plus shift')
emit('neptune','Steam Deck')
emit('triton','Steam Controller')
emit('steamcontroller_gordon','Original Controller',True)
emit('neptune','Steam Deck',analog=True)
emit('triton','Steam Controller',analog=True)
for xbox,name in [('xboxone','Xbox One / Series'),('xbox360','Xbox 360'),('ps4','DualShock 4'),('ps5','DualSense'),('switch_pro','Switch Pro')]:
    for analog in (False,True):emit(xbox,name,analog=analog)
assert card['xboxone']==card['xbox360']
assert card['neptune']==card['triton']
(out/'Source'/'map.json').write_text(json.dumps(card,indent=1),encoding='ascii',newline='\n')
ref=out/'Controls.html'
html=ref.read_text('utf8')
a=html.index('const controls=')+len('const controls=')
b=html.index(';',a)
html=html[:a]+json.dumps(card,separators=(',',':'))+html[b:]
ref.write_text(html,encoding='utf8',newline='\n')
