"""Select the private sortie inventory and the correct campaign loader."""
import json
from pathlib import Path
from keystone import Ks,KS_ARCH_X86,KS_MODE_16
dst=Path(__file__).resolve().parent.parent
data=json.loads((dst/'Missions.json').read_text('ascii'))
assert len(data)==76 and all(bool(m['page'])==(i<46) for i,m in enumerate(data))
names=b''.join(('DRILL12\\'+m['code']+'.INV').encode().ljust(16,b'\0') for m in data)
assert len(names)==16*76
code=bytes(Ks(KS_ARCH_X86,KS_MODE_16).asm('''
mov dx,0x200
mov ax,0x3d00
int 0x21
jc err
mov bx,ax
mov cx,1
mov dx,0x260
mov ah,0x3f
int 0x21
jc err
cmp ax,1
jne err
mov ah,0x3e
int 0x21
mov al,[0x260]
cmp al,153
ja err
mov byte ptr [0x262],1
cmp al,77
jb normal
sub al,77
inc byte ptr [0x262]
normal:
test al,al
jz done
add byte ptr [0x262],2
cmp al,46
jbe base
add byte ptr [0x262],2
base:
dec al
xor ah,ah
shl ax,4
add ax,0x300
mov dx,ax
mov ax,0x3d00
int 0x21
jc err
mov bx,ax
mov cx,513
mov dx,0x900
mov ah,0x3f
int 0x21
jc err
cmp ax,200
jb err
cmp ax,512
ja err
mov [0x264],ax
mov ah,0x3e
int 0x21
mov dx,0x220
xor cx,cx
mov ah,0x3c
int 0x21
jc err
mov bx,ax
mov cx,[0x264]
mov dx,0x900
mov ah,0x40
int 0x21
jc err
cmp ax,cx
jne err
mov ah,0x3e
int 0x21
jc err
done:
mov al,[0x262]
mov ah,0x4c
int 0x21
err:
mov ax,0x4c00
int 0x21
''',addr=0x100)[0])
assert len(code)<=256
(dst/'ROUTE.COM').write_bytes(code.ljust(256,b'\0')+b'FD12.SEL'.ljust(32,b'\0')+b'DRILL12\\OP2MISN.IFF'.ljust(224,b'\0')+names)
