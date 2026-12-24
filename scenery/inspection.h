// Read-only observations from Flight Deck's CD simulator between emulation steps.
#pragma once
#include <array>
#include <algorithm>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <string>
namespace inspection {
using B=std::uint8_t;
using Systems=std::array<B,24>;
constexpr unsigned ds=0x6fc10;
inline unsigned word(const B* p){return p[0]+256u*p[1];}
inline unsigned farptr(const B* p){return 0x108000u+word(p)+16u*word(p+2);}

// The inspection report still accepts only the original 24-system F-16DES.
// Live feedback can also follow the 19 listed systems in the player's F-22.
struct Reading {
 Systems cap{},damage{};
 unsigned player=0,model=0,body=0;
 bool read(const B* ram,size_t size,bool report=false){
  if(!ram||size<ds+65536)return false;
  player=word(ram+ds+0x5092);
  if(!player||player>65536-113)return false;
  const B* obj=ram+ds+player;
  if(word(obj)!=0x25f6||obj[80]!=1)return false;
  model=farptr(obj+14);body=farptr(obj+94);
  if(model+51>size||body+120>size)return false;
  const B* name=ram+model+43;
  const bool f22=!std::memcmp(name,"F-22",4);
  if(report?std::memcmp(name,"F-16DES",8)!=0:(!f22&&std::memcmp(name,"F-16",4)))return false;
  const B* state=ram+body;
  if(word(state+69)!=player||state[71]!=(f22?19:24))return false;
  unsigned mask=0;
  for(unsigned j=0;j<state[71];j++){
   unsigned idx=state[72+j];
   if(idx>22&&idx!=96)return false;
   unsigned k=idx==96?23:idx;
   if((mask&(1u<<k))||!state[idx]||state[idx]>100||state[idx+23]>state[idx])return false;
   mask|=1u<<k;
   cap[k]=state[idx]; damage[k]=state[idx+23];
  }
  return !f22 || mask==((1u<<23)|0x7fbffu); // 0..18 except 10, plus 96
 }
};
struct Recorder {
 Systems capacity{},peak{};
 unsigned player=0,body=0,observed=0;
 bool ambiguous=false;
 void sample(const B* ram,size_t size){
  Reading r;
  if(ambiguous||!r.read(ram,size,true))return;
  const auto &cap=r.cap,&damage=r.damage;
  const auto a=r.player,h=r.body;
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
