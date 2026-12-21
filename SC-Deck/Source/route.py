from pathlib import Path
from keystone import Ks,KS_ARCH_X86,KS_MODE_16
dst=Path(__file__).resolve().parent.parent
ks=Ks(KS_ARCH_X86,KS_MODE_16)
route=bytes(ks.asm('''
mov dx,0x140
mov ax,0x3d00
int 0x21
jc err
mov bx,ax
mov cx,1
mov dx,0x150
mov ah,0x3f
int 0x21
jc err
cmp ax,1
jne err
mov al,[0x150]
cmp al,13
ja err
inc al
mov ah,0x4c
int 0x21
err:
mov ax,0x4c00
int 0x21
''',addr=0x100)[0])
(dst/'ROUTE.COM').write_bytes(route.ljust(64,b'\0')+b'FD12.SEL\0')
