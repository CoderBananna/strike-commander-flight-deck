"""Drive the packaged real-mode menu with BIOS scan codes. Requires unicorn."""
from pathlib import Path
from unicorn import Uc, UC_ARCH_X86, UC_MODE_16, UC_HOOK_INTR, UC_HOOK_INSN
from unicorn.x86_const import (UC_X86_REG_AX, UC_X86_REG_CX, UC_X86_REG_DX,
    UC_X86_REG_EFLAGS, UC_X86_REG_SP, UC_X86_INS_IN)

image = (Path(__file__).resolve().parents[1]/'SC-Deck/DECK.COM').read_bytes()
B, A, L3, X, Y = 1, 0x1c, 0x30, 0x11, 0x22
up, down, left, right = 0x0d, 0x0c, 0x06, 0x0b

def check(keys, expected, code=1, analog=False, updates=None, prefs=0, stored=None, cm=False, was_cm=False, display=0, saved_display=None, highlights=None):
    if expected is not None:keys=keys+[A]
    cpu = Uc(UC_ARCH_X86, UC_MODE_16)
    cpu.mem_map(0, 0x100000)
    cpu.mem_write(0x100, image)
    cpu.reg_write(UC_X86_REG_SP, 0xfffc)
    result = []
    pending = iter(keys)
    requested = False
    ticks = 0
    feedback = bytearray((b"FCL" if was_cm else b"FCM")+bytes([prefs]))
    look=bytearray(b"FDG"+bytes([display]))
    read_look=False
    resets=[]
    seen=[]
    read_cm = False
    def bios(u, n, ctx):
        nonlocal requested, ticks, read_cm, read_look
        ax = u.reg_read(UC_X86_REG_AX)
        ah = ax >> 8
        flags = u.reg_read(UC_X86_REG_EFLAGS)
        if n == 0x1a:
            ticks += 4
            u.reg_write(UC_X86_REG_DX, ticks)
        elif n == 0x16:
            if ah == 1:
                u.reg_write(UC_X86_REG_EFLAGS, flags | 64 if (analog and len(samples)==135) or (requested and 0<ticks<8) else flags & ~64)
            else:
                if updates and ticks:
                    screen = bytes(u.mem_read(0xb8000,4000))[::2]
                    assert b"Latest on GitHub    1.10.0" in screen and b"Update available" in screen
                    ticks = 0
                if highlights is not None:
                    frame=bytes(u.mem_read(0xb8000,4000))
                    seen.append([row for row in range(6,23) if frame[row*160+14:row*160+16]==b">0"])
                    assert len(resets)==1 and b"PORTABLE" in frame[::2]
                scan = next(pending, None)
                assert scan is not None, (keys, result)
                u.reg_write(UC_X86_REG_AX, scan << 8)
        elif n == 0x21:
            u.reg_write(UC_X86_REG_EFLAGS, flags & ~1)
            if ah == 0x4c:
                result.append(ax & 255)
                u.emu_stop()
            elif ah == 0x3d:
                read_look=bytes(u.mem_read(u.reg_read(UC_X86_REG_DX),11))==b'FDLOOK.DAT\x00'
                if read_look:
                    u.reg_write(UC_X86_REG_AX,8)
                    return
                if bytes(u.mem_read(u.reg_read(UC_X86_REG_DX),11))==b'FDHINT.DAT\x00':
                    read_cm=True
                    u.reg_write(UC_X86_REG_AX,7)
                    return
                read_cm=False
                assert bytes(u.mem_read(u.reg_read(UC_X86_REG_DX),10))==b'FDUPD.DAT\x00'
                if updates is None:
                    u.reg_write(UC_X86_REG_EFLAGS, flags | 1)
                else:
                    u.reg_write(UC_X86_REG_AX, 6)
            elif ah == 0x3f:
                size = u.reg_read(UC_X86_REG_CX)
                data = bytes(look) if read_look else bytes(feedback) if read_cm else b"FDCHK162"
                if size>8:
                    assert requested and size==141
                    data += b"!" + b"Latest on GitHub    1.10.0".ljust(66) + b"Update available".ljust(66)
                u.mem_write(u.reg_read(UC_X86_REG_DX),data)
                u.reg_write(UC_X86_REG_AX,len(data))
            elif ah == 0x40 and u.reg_read(UC_X86_REG_CX)==4:
                (look if read_look else feedback)[:] = u.mem_read(u.reg_read(UC_X86_REG_DX),4)
                u.reg_write(UC_X86_REG_AX,4)
            elif ah == 0x40 and u.reg_read(UC_X86_REG_DX) and bytes(u.mem_read(u.reg_read(UC_X86_REG_DX),1))==b'?' and updates:
                assert not requested
                requested=True
                u.reg_write(UC_X86_REG_AX,1)
            elif ah == 0x40:
                result.append(u.mem_read(u.reg_read(UC_X86_REG_DX), 1)[0])
                u.reg_write(UC_X86_REG_AX, 1)
            elif ah == 0x3c:
                u.reg_write(UC_X86_REG_AX, 5)
            else:
                assert ah == 0x3e
        else:
            if n==0x10 and ax==3:resets.append(True)
            assert n in (0x10, 0x28, 0x33)
    def gameport(u, port, size, ctx):
        # First poll centred. Then deflect on the X axis only.
        cx = u.reg_read(UC_X86_REG_CX)
        x = 114 if analog and len(samples) >= 135 else 64
        samples.append(cx)
        return int(cx <= x) | (2 if cx <= 64 else 0)
    samples = []
    cpu.hook_add(UC_HOOK_INTR, bios)
    cpu.hook_add(UC_HOOK_INSN, gameport, None, 1, 0, UC_X86_INS_IN)
    cpu.emu_start(0x100, 0xffff, count=3_000_000)
    if saved_display is not None:assert look==b"FDG"+bytes([saved_display]),look
    if highlights is not None:assert seen==[[row] for row in highlights],seen
    if stored is not None:assert feedback==(b"FCL" if cm else b"FCM")+bytes([stored]),feedback
    assert requested == bool(updates)
    assert next(pending, None) is None
    assert result == ([] if expected is None else [expected]) + [code], (keys, result, expected, code)

check([B], None, 7)
check([0x50,0x48]+[up]*5+[A]+[down]*5+[A],0,33,prefs=123,stored=123,display=6,saved_display=10)
check([0x50,0x48]+[up]*5+[A]+[down]*5+[A],0,33,prefs=123,stored=123,display=10,saved_display=14)
check([0x50,0x48]+[up]*5+[A]+[down]*5+[A],0,33,prefs=123,stored=123,display=14,saved_display=2)
check([0x50,0x48,A],0,33,prefs=123,stored=123,display=14,saved_display=14)
check([down]*17+[up,B],None,7,highlights=list(range(6,23))+[6,22])
check([0x50,0x48,A],0,33,prefs=123,stored=123,display=2,saved_display=2)
check([0x50,0x48]+[up]*5+[A]+[down]*5+[0x33,A],0,17,prefs=123,stored=127,display=2,saved_display=4)
check([0x50,0x48,0x33,A],0,17,display=4,saved_display=5)
for analog in (False, True):
    # Arrow keys now move focus too. Return to Launch after detecting them.
    first = [] if analog else [0x50,0x48]
    code = 3 if analog else 1
    for moves, mission in [([down],1), ([up],76), ([right],7), ([left],70),
                           ([down,right,up,left],0), ([0x50,0x4d],8), ([X,Y],78)]:
        check(first+[L3]+moves+[A,A],mission,code,analog)
    check(first+[L3,down,Y,B,A],0,code,analog)
    check(first+[0x39,right,left,B,0x25,down,up,B,0x14,B,X,A],0,code+1,analog)
    check(first+[L3,down,A,0x34,B,A],1,code,analog,True)  # RB and back without losing selection
    check(first+[0x16,A,A],0,code,analog,True)            # keyboard U
    check(first+[0x34,B,A],0,code,analog)                 # direct DOSBox, no host
    check(first+[A,X,B,A],0,code,analog)
    check(first+[A,down],0,code+1,analog)
    for cycles in (1,2,3):
        check(first+[0x33]*cycles+[A],0,code+16*(cycles%3),analog)
        check(first+[0x33]*cycles+[X,L3,right,A,A],7,code+1+16*(cycles%3),analog)
    # Walk the home screen without any face-button shortcuts.
    check(first+[down,A,down,right,A,A],8,code,analog)
    check(first+[down,A,down,B,up,A],0,code,analog)
    check(first+[right,right,A,left,left,A],0,code+16,analog)
    check(first+[down]*3+[A]+[up]*3+[A],0,1 if analog else 3,analog)
    check(first+[up,A,B,down,A],0,code,analog,True)
    check(first+[up,up,A,left,right,B,down,down,A],0,code,analog)
    check(first+[up]*3+[A,down,B]+[down]*3+[A],0,code,analog)
    check(first+[up]*4+[A,right,left,B]+[down]*4+[A],0,code,analog)
    check(first+[A,right],0,code+1,analog)
    for mask in range(256):
        if mask&4:continue
        changes=[down]*5
        for i,bit in enumerate([1,2,8,16,32,64,128]):
            if i:changes.append(down)
            if mask&bit:changes.append(A)
        changes+=[up]*11
        check(first+changes+[A],0,code+(16 if mask else 0),analog,stored=(mask|4 if mask else 0))
        check(first+[0x33,0x33,L3,down,A,A],1,code+32,analog,prefs=(mask|4 if mask else 0),stored=mask)
        if mask&128:
            check(first+changes[:-11]+[A]+[up]*11+[A],0,code+16,analog,stored=mask|4,cm=True)
            check(first+changes+[A],0,code,analog,prefs=mask,stored=0,was_cm=True)
        else:check(first+changes+[A],0,code,analog,prefs=mask,stored=0)
check([down,A,down,A,A],1,3) # centred raw pad, no stick deflection
print("Verified DOS menu sequences, feedback choices and persistence, including D-pad-only menus, A/B, hotkeys, graphics and mission retention.")
