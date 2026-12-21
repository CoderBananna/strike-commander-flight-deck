from pathlib import Path
import sys,struct,hashlib
from keystone import Ks,KS_ARCH_X86,KS_MODE_16
from capstone import Cs,CS_ARCH_X86,CS_MODE_16
k=Ks(KS_ARCH_X86,KS_MODE_16);d=Cs(CS_ARCH_X86,CS_MODE_16)
if len(sys.argv)!=2: raise SystemExit("Supply a standard Flight Deck STRIKE.EXE")
base=Path(sys.argv[1]).read_bytes()
assert hashlib.sha256(base).hexdigest()=='a29d8fbcac61436eb4b67b430886122db74cb63568790f99aa4b49d0c05d7c7f'
def build():
 b=bytearray(base);rel=[]
 def part(a,end,t,org=0):
  x=bytes(k.asm(t,org)[0])
  print(hex(a),len(x),end-a)
  assert len(x)<=end-a
  if a<0x8200:assert not any(b[a:end])
  for j in d.disasm(x,a):
   if j.bytes[0]==0x9a:rel.append(j.address+3)
  b[a:end]=x.ljust(end-a,b'\x90')
 # Preserve CD target acquisition, target validity and active-manoeuvre updates.
 # Locals -0x16 mode, -0x18 limit, -0x1a last winning duration override.
 # Monitor the virtual ID16 entry at index 2; use the CD timed follow handler.
 part(0xe22a,0xe2c5,"""
 xor si,si
 les bx,[bp+6]
 mov ax,es:[bx+0x1b6]
 mov [bp-0x16],si
 mov [bp-0x1a],si
 cmp byte ptr [0x4e1c],6
 jne ready
 cmp ax,5
 jb ready
 mov dx,es:[bx+2]
 mov bx,dx
 cmp byte ptr [bx+0x50],0xff
 jne ready
 inc word ptr [bp-0x16]
 inc ax
 ready:
 mov [bp-0x18],ax
 again:
 cmp si,[bp-0x18]
 jge done
 lcall 0:0x174
 or al,al
 jz next
 xor ah,ah
 mov dx,ax
 les bx,[bp-8]
 movsx cx,byte ptr es:[bx+4]
 cmp word ptr [bp-0x16],0
 je value
 cmp si,2
 jne value
 xor cx,cx
 value:
 add dx,cx
 push dx
 lcall 0:0x200
 pop dx
 and ax,1
 shl ax,1
 dec ax
 add dx,ax
 cmp dx,di
 jle next
 mov di,dx
 les bx,[bp-8]
 mov eax,es:[bx]
 mov [bp-4],eax
 mov [bp-0x1a],si
 next:
 inc si
 jmp again
 done:
 cmp dword ptr [bp-4],0
 je 0xecc
 cmp word ptr [bp-0x16],0
 je launch
 cmp word ptr [bp-0x1a],2
 jne launch
 mov dword ptr [bp-0xc],0x180
 launch:
 """,0xe22a-0xd410)
 # ID order for the common CD slots: 14,15, fallback 16,7,19, profile entries, CD firing pass.
 part(0x7974,0x7a00,"""
 mov ax,si
 cmp word ptr [bp-0x16],0
 je resolve
 cmp si,5
 jae ext

 movzx ax,byte ptr cs:[si+0x1fb]
 jmp resolve
 ext:
 inc ax
 cmp ax,[bp-0x18]
 jne profile
 mov ax,1
 jmp resolve
 profile:
 mov ax,si
 resolve:
 imul ax,ax,5
 add ax,0x1b8
 add ax,[bp+6]
 mov [bp-8],ax
 mov dx,[bp+8]
 mov [bp-6],dx
 les bx,[bp-8]
 cmp dword ptr es:[bx],0
 je skip
 les bx,es:[bx]
 cmp byte ptr es:[bx+0xc],0x16
 jne check7
 les bx,[bp+6]
 cmp byte ptr es:[bx+0x19],0x16
 je skip
 jmp native
 check7:
 cmp word ptr [bp-0x16],0
 je native
 cmp byte ptr es:[bx+0xc],7
 jne native
 jmp 0x3ae
 native:
 lea ax,[bp-0x12]
 push ax
 les bx,[bp-8]
 push dword ptr es:[bx]
 les bx,es:[bx]
 mov bx,es:[bx]
 lcall [bx+4]
 add sp,6
 .byte 0xcb
 skip:
 xor ax,ax
 .byte 0xcb
 """,0x174)
 b[0x79fb:0x7a00]=bytes([2,3,4,4,0])
 part(0x7bae,0x7c00,"""
 les bx,[bp+6]
 mov al,es:[bx+0xb1]
 cmp si,2
 jne seven
 cmp al,12
 setl al
 .byte 0xcb
 seven:
 cmp al,7
 jg skilled
 .byte 0x6a,0xf9
 push dword ptr [bp+6]
 lcall 0x5c1:0x833
 add sp,6
 mov al,7
 cmp dword ptr [0x4e33],1800
 jg ret7
 mov ax,[0x4e2d]
 cwd
 xor ax,dx
 sub ax,dx
 cmp ax,60
 jge lower
 cmp word ptr [0x4e31],120
 jg high
 lower:
 mov al,3
 .byte 0xcb
 high:
 mov al,7
 ret7:
 .byte 0xcb
 skilled:
 mov al,5
 .byte 0xcb
 """,0x3ae)
 # Replace the previous selector RNG relocation with the new far calls.
 cnt=int.from_bytes(b[6:8],'little')
 old=[(x,y) for x,y in struct.iter_unpack('<HH',b[62:62+cnt*4])if 0x7800+x+16*y!=0xe27f]
 assert len(old)==cnt-1 and len(rel)==3,rel
 old.extend(((j-0x7800)%16,(j-0x7800)//16)for j in rel)
 assert not any(b[62+4*cnt:62+4*len(old)])
 struct.pack_into('<H',b,6,len(old))
 for i,r in enumerate(old):struct.pack_into('<HH',b,62+4*i,*r)
 return bytes(b)
if __name__=='__main__':
 body=build()
 assert hashlib.sha256(body).hexdigest()=='b7735d241116d87e3c46fe539faed4200a28e8f267e93e197db2869da8721cbe'
 data=(Path(__file__).resolve().parents[1]/'SC-Deck/moves.bin').read_bytes()
 restored=bytearray(base)
 i=0
 while i<len(data):
  start,n=struct.unpack_from('<IH',data,i)
  i+=6
  for j in range(n): restored[start+j]^=data[i+j]
  i+=n
 assert bytes(restored)==body
 print(hashlib.sha256(body).hexdigest())
