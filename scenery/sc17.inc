// Opt-in Strike Commander CD test for DOSBox-core d38fcb5, dynamic x86 core only.
// File offsets are specific to the tested 1.6.2 DOS drive layout.
// 0-3 entered, returned, eligible block cycles, refunded cycles
// 4-7 interrupt pauses, resumes, forced stops, wrong map/clock
// 8-11 seen, last grid, residual, outstanding pass
// 12-15 pass last/min/max, eligible total of finished passes
namespace sc17 {
static unsigned long long sc_stats[16];
static unsigned rate=0, frac=0, count=0, irq_ip=0, irq_ss=0, irq_sp=0, entry_ss=0, entry_sp=0, elapsed=0;
static bool running=false, suspended=false, armed=false;
static const PhysPt enter=0x35c05, leave=0x35c0a, data=0x6fc10;
static PhysPt grid_at=0;
static bool grid_here(PhysPt p) {
 return mem_readd(p+2)==0x177003e8 && mem_readd(p+6)==0x00080000 && mem_readw(p+10)==0;
}
static bool match() {
 if(SegPhys(ds)!=data || CPU_CycleMax!=26500 || mem_readd(enter-11)!=0x5882a366 ||
    mem_readd(enter-7)!=0x05c68b57 || mem_readw(enter-3)!=10 || mem_readb(enter-1)!=0x50 ||
    mem_readb(enter)!=0x9a || mem_readw(enter+1)!=0x8af ||
    (mem_readw(enter+3)*16u+0x8af)!=0x3131f ||
    mem_readd(leave)!=0x9a04c483 || mem_readd(leave+12)!=0x5886a366)return false;
 if (!grid_at || !grid_here(grid_at)) {
  grid_at=0;
  for (PhysPt p=data+0xb000;p<data+0xc800;p+=2)
   if(grid_here(p) && (mem_readw(p)==15 || mem_readw(p)==17)){grid_at=p;break;}
 }
 sc_stats[9]=grid_at?mem_readw(grid_at):0;
 return sc_stats[9]==17;
}
static void start() {
 ++sc_stats[8];
 if(!match()){++sc_stats[7];return;}
 ++sc_stats[0];running=true;suspended=false;entry_ss=SegPhys(ss);entry_sp=reg_sp;elapsed=0;count=0;
}
static inline bool begin_block(PhysPt addr) {
 if(!running) {
  if(addr!=0x3131f || !armed)return false;
  start();
  if(!running)return false;
 }
 if(addr==leave && SegPhys(ss)==entry_ss && reg_sp==Bit16u(entry_sp+4)) {
  ++sc_stats[1];sc_stats[12]=count;
  if(!sc_stats[13]||count<sc_stats[13])sc_stats[13]=count;
  if(count>sc_stats[14])sc_stats[14]=count;
  sc_stats[15]+=count;
  running=false;suspended=false;return false;
 }
 if(++elapsed>120000 || count>1600000 || CPU_CycleMax!=26500) {
  running=false;suspended=false;++sc_stats[6];return false;
 }
 if(suspended) {
  if(addr!=irq_ip || SegPhys(ss)!=irq_ss || reg_sp!=irq_sp)return false;
  ++sc_stats[5];suspended=false;
 }
 return true;
}
static inline void finish_block(Bit32s before) {
 // IRQ setup can transfer the remaining slice to CPU_CycleLeft.
 // Count only consumed cycles, never the transfer.
 const Bit32s n=before-(CPU_Cycles+CPU_CycleLeft);
 if(n<=0 || n>200000)return;
 count+=n;sc_stats[2]+=n;
 frac+=rate*n;
 const unsigned refund=frac/289u;
 frac-=refund*289u;
 if(CPU_Cycles<=0)CPU_CycleLeft+=refund;
 else CPU_Cycles+=refund;
 sc_stats[3]+=refund;
}
}
void sc17_pause(Bitu ip) {
 using namespace sc17;
 if(running&&!suspended) {
  irq_ip=SegPhys(cs)+ip;irq_ss=SegPhys(ss);irq_sp=reg_sp;suspended=true;++sc_stats[4];
 }
}
extern "C" __declspec(dllexport) void retro_sc_set(unsigned credit) {
 using namespace sc17;
 if(!running && credit<=128){armed=true;rate=credit;frac=0;}
}
extern "C" __declspec(dllexport) void retro_sc_read(unsigned long long *out) {
 using namespace sc17;
 sc_stats[10]=frac;sc_stats[11]=running;
 for(unsigned i=0;i<16;i++)out[i]=sc_stats[i];
}

