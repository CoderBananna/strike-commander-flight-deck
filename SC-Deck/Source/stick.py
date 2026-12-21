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
bak=name('FDJOY.BAK')
tmp=name('FDJOY.NEW')
cal=add(struct.pack('<17H',0,0,64,64,127,127,32,32,2,2,2,2,64,64,63,63,139))
steady=add(struct.pack('<17H',0,0,64,64,127,127,32,32,2,2,2,2,71,71,56,56,139))
saved=add(b'FD11'+bytes(36))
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
 jmp ready
found:
 {read_close(saved+6,34)}
 mov byte ptr [{saved+5}],1
ready:
 {write_file(tmp,saved,40)}
 mov dx,{tmp}
 mov di,{bak}
 mov ah,0x56
 int 0x21
 jc fail
 {write_file(joy,cal,34)}
 {apply(value,'setmode')}
 jmp done
recover:
 {open_file(bak,'load')}
 cmp ax,2
 je done
 jmp fail
load:
 {read_close(saved,40)}
 cmp word ptr [{saved}],0x4446
 jne fail
 cmp word ptr [{saved+2}],0x3131
 jne fail
 cmp byte ptr [{saved+4}],3
 ja fail
 cmp byte ptr [{saved+5}],1
 ja fail
 {open_file(opt,'check')}
 jmp fail
check:
 {read_close(scratch,50)}
 {apply(saved+4,'resetmode')}
 cmp byte ptr [{saved+5}],0
 je clear
 {write_file(joy,saved+6,34)}
 jmp complete
clear:
 mov dx,{joy}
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
(out/'FLIGHT.BAT').write_bytes(r"""@echo off
stick.com R
if errorlevel 1 goto fail
deck.com
if errorlevel 7 goto done
if errorlevel 6 goto ff
if errorlevel 5 goto fc
if errorlevel 4 goto af
if errorlevel 3 goto ac
if errorlevel 2 goto df
if errorlevel 1 goto dc
goto fail
:ff
imgmount d -t iso -fs iso C:\FLOPPY.ISO
goto full
:fc
imgmount d -t iso -fs iso C:\CD.ISO
:full
if not exist d:\bigtre.tre goto disc
stick.com A
if errorlevel 1 goto undo
goto run
:af
imgmount d -t iso -fs iso C:\FLOPPY.ISO
goto analogue
:ac
imgmount d -t iso -fs iso C:\CD.ISO
:analogue
if not exist d:\bigtre.tre goto disc
stick.com S
if errorlevel 1 goto undo
goto run
:df
imgmount d -t iso -fs iso C:\FLOPPY.ISO
goto digital
:dc
imgmount d -t iso -fs iso C:\CD.ISO
:digital
if not exist d:\bigtre.tre goto disc
stick.com D
if errorlevel 1 goto undo
:run
sccd.exe
stick.com R
if errorlevel 1 goto fail
goto done
:disc
echo Disc did not mount. Run flight.py verify.
pause
goto done
:undo
stick.com R
:fail
echo Cannot prepare controls. Check OPTIONS.CFG and keep FDJOY.BAK for recovery.
pause
:done
exit
""".replace('\n','\r\n').encode('ascii'))
print('STICK.COM',len(data)+3+len(code))
