// Flight Deck / GPL-2.0-or-later. Read only between two DOSBox steps.
#pragma once
#include <SDL2/SDL.h>
#include <cstdint>
#include <cstdio>
#include <cstring>
namespace countermeasures {
using Byte=std::uint8_t;
struct Stores {
 unsigned aircraft=0, rack=0, model=0;
 unsigned count[2]={};
 static unsigned word(const Byte *p){return p[0]+256u*p[1];}
 static unsigned address(const Byte *p){return 0x108000u+word(p)+16u*word(p+2);}
 bool read(const Byte *mem,size_t bytes){
  constexpr unsigned ds=0x6fc10;
  if(!mem || bytes<ds+65536)return false;
  aircraft=word(mem+ds+0x5092);
  if(!aircraft || aircraft>65536-100)return false;
  const Byte *player=mem+ds+aircraft;
  if(word(player)!=0x25f6 || player[80]!=1)return false;
  model=address(player+14);rack=address(player+90);
  if(model+51>bytes || rack+62>bytes || word(mem+rack+9)!=aircraft)return false;
  const auto *name=mem+model+43;
  if(std::memcmp(name,"F-16",4) && std::memcmp(name,"F-22",4))return false;
  count[0]=word(mem+rack+58);count[1]=word(mem+rack+60);
  return count[0]<=99 && count[1]<=99;
 }
};
struct Feedback {
 Stores last{};
 unsigned visible=0;
 Uint32 since[2]={};
 // A key press needn't produce a launch. Never infer one from input, a
 // new sortie, a refill, a new aircraft, or stale memory after focus loss.
 unsigned sample(const Byte *mem,size_t size,Uint32 now){
  Stores current;
  if(!current.read(mem,size)){visible=0;last={};return 0;}
  unsigned event=0;
  if(current.aircraft==last.aircraft && current.rack==last.rack && current.model==last.model){
   for(unsigned i=0;i<2;++i){
    unsigned bit=1u<<i;
    if(last.count[i]==current.count[i]+1){
     since[i]=now;visible|=bit;event|=bit;
    }else if(now-since[i]>=1450 || last.count[i]!=current.count[i])visible&=~bit;
   }
  }else visible=0;
  last=current;
  return event;
 }
 // Small 5 by 7 dot matrix, drawn *after* the game surface. This never
 // gets sampled as terrain, added to the VGA image or sent to the guest.
 static void glyph(SDL_Renderer *r,int x,int y,char ch){
  static const Byte rows[][7]={
   {31,16,16,30,16,16,16},{16,16,16,16,16,16,31},{14,17,17,31,17,17,17},
   {30,17,17,30,20,18,17},{31,16,16,30,16,16,31},{15,16,16,16,16,16,15},
   {17,17,17,31,17,17,17},
   {14,17,19,21,25,17,14},{4,12,4,4,4,4,14},{14,17,1,2,4,8,31},
   {30,1,1,14,1,1,30},{2,6,10,18,31,2,2},{31,16,30,1,1,17,14},
   {6,8,16,30,17,17,14},{31,1,2,4,8,8,8},{14,17,17,14,17,17,14},
   {14,17,17,15,1,2,12}};
  static const char alphabet[]="FLARECH0123456789";
  auto at=std::strchr(alphabet,ch);if(!at)return;
  for(int j=0;j<7;++j)for(int i=0;i<5;++i)
   if(rows[at-alphabet][j]&(16>>i)){
    SDL_Rect dot{x+i*3,y+j*3,3,3};SDL_RenderFillRect(r,&dot);
   }
 }
 void draw(SDL_Renderer *r)const{
  if(!visible)return;
  SDL_BlendMode prior;SDL_GetRenderDrawBlendMode(r,&prior);
  SDL_SetRenderDrawBlendMode(r,SDL_BLENDMODE_BLEND);
  int y=32;
  for(unsigned i=0;i<2;++i)if(visible&(1u<<i)){
   SDL_Rect plate{28,y,171,39};
   SDL_SetRenderDrawColor(r,3,23,19,192);SDL_RenderFillRect(r,&plate);
   SDL_SetRenderDrawColor(r,159,255,125,255);
   SDL_Rect line{28,y,4,39};SDL_RenderFillRect(r,&line);
   char label[16];std::snprintf(label,sizeof(label),"%s %02u",i?"CHAFF":"FLARE",last.count[i]);
   for(int j=0;j<8;++j)glyph(r,46+j*18,y+9,label[j]);
   y+=44;
  }
  SDL_SetRenderDrawBlendMode(r,prior);SDL_SetRenderDrawColor(r,0,0,0,255);
 }
};
// When WinMM owns the axes, never guess which of several pads to vibrate.
// An explicitly selected flight stick mustn't buzz a spare controller.
inline SDL_GameController *rumblePad(bool routed,unsigned vid,unsigned pid){
 int candidate=-1;
 for(int n=0;n<SDL_NumJoysticks();++n){
  if(!SDL_IsGameController(n))continue;
  if(routed && (!vid || !pid || SDL_JoystickGetDeviceVendor(n)!=vid || SDL_JoystickGetDeviceProduct(n)!=pid))continue;
  if(candidate!=-1)return nullptr;
  candidate=n;
 }
 return candidate<0?nullptr:SDL_GameControllerOpen(candidate);
}
inline bool pulse(SDL_GameController *pad,unsigned event){
 if(!event || !pad || !SDL_GameControllerGetAttached(pad))return false;
 // A quick tick for a flare and a slightly longer, lower pulse for chaff.
 return SDL_GameControllerRumble(pad,event&2?18500:5500,event&1?23500:6000,event&2?135:85)==0;
}
}
