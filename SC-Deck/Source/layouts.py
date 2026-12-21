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
    fields=[('version','3'),('revision','1'),('game','Strike Commander'),
            ('title',('SC Flight Analogue - ' if analog else 'SC Flight 1.0 - ')+name),
            ('description',('Analogue flight.' if analog else 'Arrows to fly.')+' LT target / RT fire. X weapons / Y guns. Hold '+('View' if old else 'L5')+' for more.'),
            ('controller_type','controller_'+model),('major_revision',1),('minor_revision',0)]
    routes=[]
    rows=[]
    shifts=[]
    def group(src,mode,buttons,options=(),alt=False):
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
                    event='mouse_button LEFT' if key=='MOUSE' else 'key_press '+key
                    cmds.append(('binding',event+', '+title))
                triggers=[('Soft_Press' if src=='right_trackpad' and not old else 'Full_Press',[('bindings',cmds)])]
                rows.append([src,button,code,title,alt])
            inp.append((button,[('activators',triggers)]))
        fields.append(('group',[('id',i),('mode',mode),('inputs',inp),('settings',list(options))]))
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
    diamond([('C','Radio'),('D','Damage and fuel') if old else ('LEFT_CONTROL+T','Clear target'),('Q','Previous weapon'),
             ('K','Single target track') if old else ('LEFT_SHIFT+T','Closer target')],True)
    if analog:
        group('joystick','joystick_move',{'click':('B','Brakes')},[('deadzone_inner_radius',2600),('deadzone_outer_radius',32000)])
    else:
        pad('joystick',[('UP_ARROW','Pitch forward'),('RIGHT_ARROW','Roll right'),('DOWN_ARROW','Pull up'),('LEFT_ARROW','Roll left'),('B','Brakes')],fly=True)
    group('right_trackpad','absolute_mouse',{'click':('MOUSE','Select')},[('sensitivity',115)])
    group('left_trigger','trigger',{'edge':('T','Next target')})
    group('right_trigger','trigger',{'edge':('SPACE','Fire selected weapon')})
    if not old:
        pad('dpad',throttle)
        pad('dpad',[(str(i),'Radio choice '+str(i)) for i in range(1,5)],True)
        pad('right_joystick',[('F1','Forward'),('F4','Look right'),('F5','Rear'),('F3','Look left'),('Y','Track target')])
        pad('right_joystick',[('F2','Chase'),('F6','External'),('F10','Weapon camera'),('F7','Player and target'),('H','HUD')],True)
        pad('left_trackpad',systems)
        pad('left_trackpad',[('N','Map'),('RIGHT_BRACKET','Zoom out'),('D','Damage and fuel'),('LEFT_BRACKET','Zoom in')],True)
    else:
        pad('left_trackpad',throttle)
        pad('left_trackpad',systems,True)
    sw={'button_escape':('LEFT_ALT+O','Options'),
        'button_menu':'shift' if old else ('LEFT_ALT+P','Pause'),
        'left_bumper':('COMMA','Left rudder'),'right_bumper':('PERIOD','Right rudder')}
    flare=('SINGLE_QUOTE','Flare')
    chaff=('SEMICOLON','Chaff')
    if old:
        sw.update(button_back_left=flare,button_back_right=chaff)
    else:
        sw.update(button_back_left_upper=flare,button_back_right_upper=chaff,
                  button_back_left='shift',button_back_right=('K','Single target track'))
    group('switch','switches',sw)
    fields += [('preset',[('id','0'),('name','Default'),('group_source_bindings',routes)]),
               ('settings',[('left_trackpad_mode','0'),('right_trackpad_mode','0')])]
    (out/'Layouts'/(('SC_Flight_Analogue_controller_' if analog else 'SC_Flight_10_controller_')+model+'.vdf')).write_text(kv([('controller_mappings',fields)]),encoding='ascii')
    if not analog:card[model]=rows
    print(model,len(routes),'groups,',len(rows),'commands plus shift')
emit('neptune','Steam Deck')
emit('triton','Steam Controller')
emit('steamcontroller_gordon','Original Controller',True)
emit('neptune','Steam Deck',analog=True)
emit('triton','Steam Controller',analog=True)
assert card['neptune']==card['triton']
(out/'Source'/'map.json').write_text(json.dumps(card,indent=1),encoding='ascii')
