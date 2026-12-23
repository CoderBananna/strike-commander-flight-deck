// Read-only observer for Flight Deck's custom CD missions. No guest code or timing changes.
// Called between retro_run and the next emulation step, only on an opted-in sortie.
#pragma once
#include <array>
#include <algorithm>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <string>
namespace inspection {
struct Recorder {
 using B=std::uint8_t;
 using Systems=std::array<B,24>;
 Systems capacity{},peak{};
 unsigned player=0,body=0,observed=0;
 bool ambiguous=false;
 static unsigned word(const B* p){return p[0]+256u*p[1];}
 static unsigned farptr(const B* p){return 0x108000u+word(p)+16u*word(p+2);}
 void sample(const B* ram,size_t size){
  constexpr unsigned ds=0x6fc10;
  if(ambiguous||!ram||size<ds+65536)return;
  const unsigned a=word(ram+ds+0x5092);
  if(!a||a>65536-100)return;
  const B* obj=ram+ds+a;
  if(word(obj)!=0x25f6||obj[80]!=1)return;
  const unsigned model=farptr(obj+14),h=farptr(obj+94);
  if(model+51>size||h+120>size||std::memcmp(ram+model+43,"F-16DES",8))return;
  const B* state=ram+h;
  if(word(state+69)!=a||state[71]!=24)return;
  unsigned mask=0;
  Systems cap{},damage{};
  for(int j=0;j<24;j++){
   unsigned idx=state[72+j];
   if(idx>22&&idx!=96)return;
   unsigned k=idx==96?23:idx;
   if((mask&(1u<<k))||!state[idx]||state[idx]>100||state[idx+23]>state[idx])return;
   mask|=1u<<k;
   cap[k]=state[idx]; damage[k]=state[idx+23];
  }
  if(observed==0){
   if(std::any_of(damage.begin(),damage.end(),[](B v){return v!=0;})){ambiguous=true;return;}
   capacity=cap;player=a;body=h;
  }else if(player!=a||body!=h||capacity!=cap){
   ambiguous=true;return;
  }
  for(unsigned i=0;i<24;i++){
   // Damage is monotone in this build. A reset can indicate an in-game restart.
   if(damage[i]<peak[i]){ambiguous=true;return;}
   peak[i]=damage[i];
  }
  ++observed;
 }
 bool save(const std::string& id)const{
  if(id.size()!=32||id.find_first_not_of("0123456789abcdef")!=std::string::npos||ambiguous||observed<60)return false;
  const std::string name="FD-"+id+".dmg";
  auto fp=std::fopen(name.c_str(),"wbx");if(!fp)return false;
  const bool ok=std::fwrite("FDI1",1,4,fp)==4&&std::fwrite(capacity.data(),1,24,fp)==24&&std::fwrite(peak.data(),1,24,fp)==24;
  return std::fclose(fp)==0&&ok;
 }
};
}
