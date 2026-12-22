"""Drive the packaged real-mode menu with BIOS scan codes. Requires unicorn."""
from pathlib import Path
from unicorn import Uc, UC_ARCH_X86, UC_MODE_16, UC_HOOK_INTR, UC_HOOK_INSN
from unicorn.x86_const import (UC_X86_REG_AX, UC_X86_REG_CX, UC_X86_REG_DX,
    UC_X86_REG_EFLAGS, UC_X86_REG_SP, UC_X86_INS_IN)

image = (Path(__file__).resolve().parents[1]/'SC-Deck/DECK.COM').read_bytes()
B, A, L3, X, Y = 1, 0x1c, 0x30, 0x11, 0x22
up, down, left, right = 0x0d, 0x0c, 0x06, 0x0b

def check(keys, expected, code=1, analog=False):
    cpu = Uc(UC_ARCH_X86, UC_MODE_16)
    cpu.mem_map(0, 0x100000)
    cpu.mem_write(0x100, image)
    cpu.reg_write(UC_X86_REG_SP, 0xfffc)
    result = []
    pending = iter(keys)
    def bios(u, n, ctx):
        ax = u.reg_read(UC_X86_REG_AX)
        ah = ax >> 8
        flags = u.reg_read(UC_X86_REG_EFLAGS)
        if n == 0x16:
            if ah == 1:
                u.reg_write(UC_X86_REG_EFLAGS, flags | 64 if analog and len(samples)==135 else flags & ~64)
            else:
                scan = next(pending, None)
                assert scan is not None, (keys, result)
                u.reg_write(UC_X86_REG_AX, scan << 8)
        elif n == 0x21:
            u.reg_write(UC_X86_REG_EFLAGS, flags & ~1)
            if ah == 0x4c:
                result.append(ax & 255)
                u.emu_stop()
            elif ah == 0x40:
                result.append(u.mem_read(u.reg_read(UC_X86_REG_DX), 1)[0])
                u.reg_write(UC_X86_REG_AX, 1)
            elif ah == 0x3c:
                u.reg_write(UC_X86_REG_AX, 5)
            else:
                assert ah == 0x3e
        else:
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
    assert next(pending, None) is None
    assert result == ([] if expected is None else [expected]) + [code], (keys, result, expected, code)

check([B], None, 7)
for analog in (False, True):
    first = [] if analog else [0x48]
    code = 3 if analog else 1
    for moves, mission in [([down],1), ([up],76), ([right],7), ([left],70),
                           ([down,right,up,left],0), ([0x50,0x4d],8), ([X,Y],78)]:
        check(first+[L3]+moves+[A,A],mission,code,analog)
    check(first+[L3,down,Y,B,A],0,code,analog)
    check(first+[0x39,right,left,B,0x25,down,up,B,0x14,B,X,A],0,code+1,analog)
print("Verified 19 DOS menu sequences including both input modes, mission paging, confirm and Escape.")
