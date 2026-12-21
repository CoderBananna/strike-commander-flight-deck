from pathlib import Path
import itertools,struct,collections,sys,hashlib
if len(sys.argv)!=3: raise SystemExit('Supply F1.4 and TURN12.EXE paths')
from unicorn import *
from unicorn.x86_const import *
def new(f):
 u=Uc(UC_ARCH_X86,UC_MODE_16)
 h=0x7e00 if f else 0x7800
 img=Path(sys.argv[1 if f else 2]).read_bytes()
 assert hashlib.sha256(img).hexdigest()==('58bd96d70641ff894535125b48f4de8821d7a1f6367059227634adac4d68a22e' if f else 'b7735d241116d87e3c46fe539faed4200a28e8f267e93e197db2869da8721cbe')
 u.mem_map(0,0x100000)
 u.mem_write(0,img[h:0x29000])
 def write(a,n,k=2):u.mem_write(a,n.to_bytes(k,'little'))
 # Separate manoeuvre objects, one pilot and one valid air target.
 s=0x80000;p=0x91200;bp=s+0xe000
 write(bp+6,0x90001200,4);write(p+2,0x6000);write(p+11,0x6400);write(s+0x6450,30,1);write(s+0x6050,255,1)
 write(s+0x4e1c,6,1)
 if f:
  start,end=0x11d39-h,0x11dd1-h
  write(p+0x200,2)
  for i,(id,vt,fn) in enumerate([(16,0x174,0xcccd),(7,0x228,0xc5d4)]):
   q=0x94000+i*0x100
   write(q,vt);write(q+0x22,0x90001200,4);write(q+0x13,0x6200)
   write(p+0x202+i*5,0x90000000+q-0x90000,4)
   write(s+vt+4,fn-h,4)
  # Supply the already computed geometry to both evaluators.
  u.mem_write(0x16a22-h,b'\xcb')
 else:
  start,end=0xe22a-h,0xe2c5-h
  write(p+0x1b6,5);write(p+0x1b8+20,0x90004100,4)
  write(0x9410c,7,1)
 draws=[]
 def take(uc,a,size,ctx):
  uc.reg_write(UC_X86_REG_AX,draws.pop(0))
 for a in ([0x850d-h] if f else [0x200,0x8a05-h]):
  u.mem_write(a,b'\xcb')
  u.hook_add(UC_HOOK_CODE,take,begin=a,end=a)
 def run(skill,r,a,b,r1,r2):
  draws[:]=[r1,11,r2]
  u.mem_write(bp-0x40,b'\0'*64)
  write(p+(0xb0 if f else 0xb1),skill,1)
  if f:
   write(bp-0x1a,0x90001402,4)
   write(s+0x4fe5,a);write(s+0x4fe7,b)
   write(s+0x4feb,r,4);write(s+0x4f6c,1800,4)
  else:
   write(bp-0xc,0x200,4)
   write(s+0x4e2d,a);write(s+0x4e31,180-b)
   write(s+0x4e33,r,4)
  for reg,v in [(UC_X86_REG_CS,0 if f else 0x5c1),(UC_X86_REG_DS,0x8000),(UC_X86_REG_SS,0x8000),(UC_X86_REG_SP,0xdfa0),(UC_X86_REG_BP,0xe000),(UC_X86_REG_SI,0),(UC_X86_REG_DI,0xfc18)]:
   u.reg_write(reg,v)
  u.emu_start(start,end,count=1100)
  assert u.reg_read(UC_X86_REG_CS)*16+u.reg_read(UC_X86_REG_IP)==end
  assert not draws and u.reg_read(UC_X86_REG_SP)==0xdfa0
  result=int.from_bytes(u.mem_read(bp-(0x16 if f else 4),2),'little')
  assert result in ((0x4000,0x4100)if f else (0x4100,))
  if f:return 16 if result==0x4000 else 7
  return 16 if int.from_bytes(u.mem_read(bp-12,4),'little')==384 else 7
 return run
left,right=new(True),new(False)
scores=collections.Counter()
for case in itertools.product([1,3,6,7],[1799,1800,1801],[0,59,60,61,135],[0,59,60,61,135],[0,1],[0,1]):
 x=left(*case);y=right(*case)
 scores[x,y]+=1
 assert x==y,(case,x,y)
print(scores)
