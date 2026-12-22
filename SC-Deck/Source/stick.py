"""Build a 16-bit DOS helper that selects flight input for this session only."""
from pathlib import Path
from keystone import Ks,KS_ARCH_X86,KS_MODE_16
import struct
out=Path(__file__).resolve().parent.parent
data=bytearray()
def add(block):
    pos=0x103+len(data)
    data.extend(block)
    return pos
def name(f):
    return add(f.encode('ascii')+b'\0')
opt=name('OPTIONS.CFG')
joy=name('JOYA.DAT')
second=name('JOYB.DAT')
bak=name('FDJOY.BAK')
tmp=name('FDJOY.NEW')
cal=add(struct.pack('<17H',0,0,64,64,127,127,32,32,2,2,2,2,64,64,63,63,139))
steady=add(struct.pack('<17H',0,0,64,64,127,127,32,32,2,2,2,2,71,64,56,63,139))
saved=add(b'FD14'+bytes(71))
scratch=add(bytes(60))
value=add(b'\x00')
def open_file(path,label,write=False):
    return f"""
 mov dx,{path}
 mov ax,{0x3d02 if write else 0x3d00}
 int 0x21
 jnc {label}
"""
def read_close(dst,n):
    return f"""
 mov bx,ax
 mov ah,0x3f
 mov cx,{n+1}
 mov dx,{dst}
 int 0x21
 jc fail
 cmp ax,{n}
 jne fail
 mov ah,0x3e
 int 0x21
 jc fail
"""
def write_file(path,src,n):
    return f"""
 mov dx,{path}
 mov ah,0x3c
 xor cx,cx
 int 0x21
 jc fail
 mov bx,ax
 mov dx,{src}
 mov cx,{n}
 mov ah,0x40
 int 0x21
 jc fail
 cmp ax,{n}
 jne fail
 mov ah,0x3e
 int 0x21
 jc fail
"""
def apply(src,label):
    return open_file(opt,label,True)+f"""
 jmp fail
{label}:
 mov bx,ax
 mov ax,0x4200
 xor cx,cx
 mov dx,15
 int 0x21
 jc fail
 mov dx,{src}
 mov cx,1
 mov ah,0x40
 int 0x21
 jc fail
 cmp ax,1
 jne fail
 mov ah,0x3e
 int 0x21
 jc fail
"""
asm=f"""
 cld
 push ds
 pop es
 cmp byte ptr [0x80],2
 jb fail
 mov al,byte ptr [0x82]
 and al,0xdf
 cmp al,0x52
 je recover
 cmp al,0x44
 je setup
 cmp al,0x53
 jne full
 mov si,{steady}
 mov di,{cal}
 mov cx,34
 rep movsb
 jmp enable
full:
 cmp al,0x41
 jne fail
enable:
 mov byte ptr [{value}],2
setup:
 {open_file(bak,'fail')}
 cmp ax,2
 jne fail
 {open_file(opt,'cfg')}
 jmp fail
cfg:
 {read_close(scratch,50)}
 mov al,byte ptr [{scratch+15}]
 cmp al,3
 ja fail
 mov byte ptr [{saved+4}],al
 {open_file(joy,'found')}
 cmp ax,2
 jne fail
 jmp portb
found:
 {read_close(saved+6,34)}
 mov byte ptr [{saved+5}],1
portb:
 {open_file(second,'both')}
 cmp ax,2
 jne fail
 jmp ready
both:
 {read_close(saved+41,34)}
 mov byte ptr [{saved+40}],1
ready:
 {write_file(tmp,saved,75)}
 mov dx,{tmp}
 mov di,{bak}
 mov ah,0x56
 int 0x21
 jc fail
 {write_file(joy,cal,34)}
 {write_file(second,cal,34)}
 {apply(value,'setmode')}
 jmp done
recover:
 {open_file(bak,'load')}
 cmp ax,2
 je done
 jmp fail
load:
 {read_close(saved,75)}
 cmp word ptr [{saved}],0x4446
 jne fail
 cmp word ptr [{saved+2}],0x3431
 jne fail
 cmp byte ptr [{saved+4}],3
 ja fail
 cmp byte ptr [{saved+5}],1
 ja fail
 cmp byte ptr [{saved+40}],1
 ja fail
 {open_file(opt,'check')}
 jmp fail
check:
 {read_close(scratch,50)}
 {apply(saved+4,'resetmode')}
 cmp byte ptr [{saved+5}],0
 je clear
 {write_file(joy,saved+6,34)}
 jmp restoreb
clear:
 mov dx,{joy}
 mov ah,0x41
 int 0x21
 jnc restoreb
 cmp ax,2
 jne fail
restoreb:
 cmp byte ptr [{saved+40}],0
 je clearb
 {write_file(second,saved+41,34)}
 jmp complete
clearb:
 mov dx,{second}
 mov ah,0x41
 int 0x21
 jnc complete
 cmp ax,2
 jne fail
complete:
 mov dx,{bak}
 mov ah,0x41
 int 0x21
 jc fail
done:
 mov ax,0x4c00
 int 0x21
fail:
 mov ax,0x4c01
 int 0x21
"""
code=bytes(Ks(KS_ARCH_X86,KS_MODE_16).asm(asm,addr=0x103+len(data))[0])
(out/'STICK.COM').write_bytes(b'\xe9'+struct.pack('<H',len(data))+data+code)
print('STICK.COM',len(data)+3+len(code))
