"""Read-only Strike Commander pilot test. Run with Python 3 and unicorn 2.1.
Example: python check_pilots.py path/to/STRIKE.EXE [path/to/another/STRIKE.EXE]
Only the two exact known builds run. No DOS, network or file services are installed.
"""
import csv
import hashlib
import struct
import sys
from pathlib import Path
from unicorn import Uc, UC_ARCH_X86, UC_MODE_16, UC_HOOK_CODE
from unicorn.x86_const import (UC_X86_REG_AX as AX, UC_X86_REG_DX as DX,
    UC_X86_REG_CS as CS, UC_X86_REG_IP as IP, UC_X86_REG_DS as DS,
    UC_X86_REG_SS as SS, UC_X86_REG_SP as SP, UC_X86_REG_SI as SI)

# File offsets, including MZ header. Order: DS, cast lookup, spawn, model table,
# prototype table, pilot constructor, two allocation sites, other initialisers.
VERSIONS = {
    '883270cd0038fe571376202233b8abf5efb77889e27f4f0caf97dfab7e529cb5':
        ('CD', 0x746c0, 0x56be5, 0x572e9, 0x769c2, 0x74a3a, 0x14052,
         (0x1414f,0x14096), (0x140c0,0x140da,0x14123,0x14179,0x14193,0x1425a)),
    '58bd96d70641ff894535125b48f4de8821d7a1f6367059227634adac4d68a22e':
        ('Floppy F1.4', 0x74eb0, 0x5aa5f, 0x5b163, 0x77378, 0x75240, 0x1a94e,
         (0x1aa4b,0x1a992), (0x1a9bc,0x1a9d6,0x1aa1f,0x1aa75,0x1aa8f,0x1ab58,0x1ab8d))
}
def word(x):
    return struct.pack('<H', x)
def pair(lo, hi):
    return word(lo) + word(hi)
def u(b, o):
    return struct.unpack_from('<H', b, o)[0]

def trial(b, label):
    (edition, ds, lookup, spawn, model_table, proto_table, factory,
     allocations, helpers) = VERSIONS[hashlib.sha256(b).hexdigest()]
    base = 16*u(b,8)
    def target(p):
        return base + u(b,p) + 16*u(b,p+2)
    def phys(p):
        return 0x10000 + p - base
    header = b.index(b'FBOV')
    # Relocate the resident image to 1000:0000 as a DOS loader would.
    raw = bytearray(b[:header])
    for p in range(u(b,24), u(b,24)+4*u(b,6), 4):
        q = target(p)
        raw[q:q+2] = word((u(raw,q)+0x1000) & 65535)
    mu = Uc(UC_ARCH_X86, UC_MODE_16)
    mu.mem_map(0,0x110000)
    put, get = mu.mem_write, mu.mem_read
    reg, val = mu.reg_write, mu.reg_read
    put(0x10000, bytes(raw[base:]))
    data = phys(ds)
    reg(DS,data//16)
    reg(SS,0x9000)
    def call(pc, arguments):
        reg(SP,0xf000)
        put(0x9f000, pair(0,0xe000) + arguments)
        reg(CS,pc//16)
    def run(pc, stop):
        mu.emu_start(pc, stop, count=2500)
        if val(CS)*16 + val(IP) != stop:
            raise RuntimeError('Unexpected stop at %04x:%04x' % (val(CS),val(IP)))

    # Synthetic participant, three 9-byte cast slots. Index 2 avoids accidental
    # success from an empty / zero index. The original lookup runs to RETF.
    put(data+u(b,lookup+27), word(0xb000))
    put(data+0xb02e,word(3)+pair(0x100,0xa000))
    put(0xa0100,b'PLAYER'.ljust(9,b'\0')+b'SAMPLE'.ljust(9,b'\0')+label.ljust(9,b'\0'))
    put(0xa021b,b'\2')
    call(phys(lookup),pair(0x200,0xa000))
    run(phys(lookup),0xe0000)
    if (val(AX),val(DX)) != (0x112,0xa000):
        raise RuntimeError('Cast lookup failed')
    # Supply a cached jet, with a real prototype vtable. Look up the jet's
    # overlay via the real model table. Use its final aircraft vtable.
    stub = target(model_table+4)
    jet = header+16+struct.unpack_from('<I',b,stub-32+4)[0]+u(b,stub+2)
    getter = target(ds+u(b,jet+0x64))
    if target(proto_table) != factory:
        raise RuntimeError('Different pilot table')
    put(0xa0300,word(model_table-ds))
    put(0xa0346,pair(0x400,0xa000))
    put(0xa0400,word(proto_table-ds))
    put(data+0xc000,word(u(b,jet+0x64)))
    put(data+0xc00e,pair(0x300,0xa000))
    put(data+0xc055,b'\xaa'*4)  # distinguish an explicit NULL from no store
    obj = target(spawn + 0x7d + 1)
    call(phys(spawn),word(0xb000)+pair(0x500,0xa000)+pair(val(AX),val(DX)))
    # Use original strncmp calls, argument passing and model write. Stand in
    # for just the cached-model search (PUSH CS + CALL), returning our jet.
    run(phys(spawn),phys(obj+15))
    reg(AX,0x300)
    reg(DX,0xa000)
    run(phys(obj+19),phys(stub))
    selector = get(0xa0334,1)[0]
    # Stand in for Borland overlay loading and object allocation. This slice
    # has no external far literals to relocate. Its indirect calls use the
    # actual relocated tables, including the getter and the pilot factory.
    put(0xc0000,b[jet:jet+0xcf])
    reg(CS,0xc000)
    run(0xc0000,0xc000f)
    reg(SI,0xc000)
    visits = []
    sizes = []
    def step(m,pc,size,unused):
        addr = pc-0x10000+base
        if addr in (factory,getter,factory+28):
            visits.append(addr)
        if addr in allocations or addr in helpers:
            # Let local cases use scratch memory. Do not start real aircraft
            # subsystems. The NETWORK path never reaches these boundaries.
            if addr in allocations:
                sizes.append(struct.unpack('<I',get(0x90000+val(SP)+2,4))[0])
                reg(AX,0x600)
                reg(DX,0xa000)
            reg(IP,val(IP)+5)
    mu.hook_add(UC_HOOK_CODE,step)
    run(0xc00a4,0xc00cf)
    pilot = struct.unpack('<HH',get(data+0xc055,4))
    if visits != [factory,getter,factory+28]:
        raise RuntimeError('Dispatch trace mismatch: '+str(visits))
    wanted = {b'PLAYER':2,b'NETWORK':3}.get(label.split(b'\0')[0],1)
    if selector != wanted or (pilot==(0,0)) != (selector==3) or len(sizes)!=int(selector!=3):
        raise RuntimeError('Unexpected outcome '+repr((label,selector,pilot,sizes)))
    table = 'none' if pilot==(0,0) else hex(ds+u(get(pilot[1]*16+pilot[0],2),0))
    return [edition,label.decode('ascii').replace('\0',r'\0'),selector,
            sizes[0] if sizes else 'none',table,'NULL' if pilot==(0,0) else 'populated (fixture heap)']

if __name__ == '__main__':
    if len(sys.argv)<2:
        sys.exit(__doc__)
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow(['build','synthetic name','type','allocation request (bytes)',
                     'pilot method table (file offset)','aircraft +0x55'])
    for filename in sys.argv[1:]:
        source = Path(filename).read_bytes()
        if hashlib.sha256(source).hexdigest() not in VERSIONS:
            sys.exit('Unrecognised build. Nothing executed.')
        for name in (b'JACKAL1', b'PLAYER', b'NETWORK', b'network', b'NETWORKX',
                     b'PLAYER2', b'NETWORK\0X', b'TEAM0', b'NULL'):
            writer.writerow(trial(source,name))
