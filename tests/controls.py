"""Check routing in all fifteen VDF templates and consistency with the offline guide."""
import json, re, xml.etree.ElementTree as ET
from pathlib import Path
base=Path(__file__).resolve().parents[1]
deck=base/'SC-Deck'
maps=json.loads((deck/'Source/map.json').read_text('ascii'))
guide=(deck/'Controls.html').read_text('utf8')
assert json.loads(guide.split('const controls=')[1].split(';')[0])==maps
charts=json.loads(guide.split('/*ART*/const charts=')[1].split(';/*ENDART*/')[0])
for name,svg in charts.items():
    assert (base/'docs'/(name+'.svg')).read_text('utf8').rstrip()==svg
    ET.fromstring(svg)
assert maps['xboxone']==maps['xbox360'] and maps['triton']==maps['neptune']
seen=0
for model,rows in maps.items():
    xbox=model.startswith('xbox') or model in ('ps4','ps5','switch_pro')
    old='gordon' in model
    assert ('xboxone' if model.startswith('xbox') else model) in charts
    base_keys={(s,b):k for s,b,k,title,shift in rows if not shift}
    assert [base_keys['button_diamond','button_'+b] for b in 'abxy']==['ENTER','ESCAPE','W','G']
    assert base_keys['joystick','click']=='B' and base_keys['switch','right_bumper']=='PERIOD'
    if not old:
        assert [base_keys['dpad','dpad_'+d] for d in ('north','east','south','west')]==['EQUALS','0','DASH','5']
    for mode in (['Keyboard'] if old else ['Keyboard','Joystick']):
        data=(deck/'Layouts'/f'SC_Flight_{mode}_controller_{model}.vdf').read_text('ascii')
        assert data.count('{')==data.count('}') and 'mouse' not in data.lower()
        assert '"controller_'+model+'"' in data
        assert data.count('"radial_menu"')==(0 if xbox else 4)
        groups=dict(re.findall(r'\t"group"\s+\{\s*"id"\s+"(\d+)"(.*?)\n\t\}',data,re.S))
        routes=re.findall(r'"(\d+)"\s+"(\w+) active( modeshift)?"',data)
        assert len(routes)==len(groups)
        assert len(groups)==(10 if xbox or old else 14)
        if xbox:
            assert not re.search(r'trackpad|button_back_|gyro',data)
            assert data.count('mode_shift ')==3
            assert all('mode_shift '+s+' '+k in data.split('"button_menu"')[1].split('"left_bumper"')[0] for k,s,alt in routes if alt)
        for k,s,alt in routes:
            g=groups[k]
            if s=='joystick':assert ('"joystick_move"' in g)==(mode=='Joystick')
            if s=='right_joystick':assert 'key_press F1, Forward' in g.split('"click"')[1]
            if alt:assert 'mode_shift '+s+' '+k+'"' in data
            for src,b,keys,title,shift in rows:
                if src!=s or bool(alt)!=shift:continue
                if mode=='Joystick' and s=='joystick' and b!='click':continue
                field=g.split('"'+b+'"')[1].split('\n\t\t\t}')[0]
                for key in keys.split('+'):
                    assert 'key_press '+key+', '+title in field,(s,b,keys,model)
        if xbox:
            buttons={(s,b):key for s,b,key,title,shift in rows if shift}
            assert [buttons['button_diamond','button_'+b] for b in 'abxy']==['SINGLE_QUOTE','SEMICOLON','Q','K']
            for group,keys in [('right_joystick','ARLC'),('dpad','1234')]:
                assert ''.join(buttons[group,'dpad_'+d] for d in ['north','east','south','west'])==keys
        seen+=1
assert seen==15
print('Verified all fifteen Steam Input layouts, shift groups, controller diagrams and guide bindings.')
