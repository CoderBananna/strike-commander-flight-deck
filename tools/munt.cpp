// Flight Deck Studio. Build against Munt libmt32emu 2.8.6 (LGPL-2.1-or-later).
// One worker and a fresh WebAssembly instance per selection. No file I/O.
#include "File.h"
#include "ROMInfo.h"
#include "Synth.h"
using namespace MT32Emu;
namespace {
 Bit8u control[131072], pcm[1048576], packet[65536];
 Bit16s block[4096*2];
 Synth *synth;
 // Match the in-game budget. The busiest ending and combat cues exceed
 // 64 partials. getPlayingNotes needs space for the whole allocation.
 constexpr unsigned partials=96;
 // Count actual starts for playback tests. Munt calls this after adding
 // or freeing a poly. Counting submitted MIDI packets misses lost repeats.
 struct Monitor final : ReportHandler3 {
  unsigned starts=0,active[9]={},ignored=0,cuts=0;
  void onNoteOnIgnored(Bit32u,Bit32u) override {++ignored;}
  void onPlayingPolySilenced(Bit32u,Bit32u) override {++cuts;}
  void onPolyStateChanged(Bit8u part) override {
   if(part>=9)return;
   Bit8u keys[partials],velocities[partials];
   unsigned count=synth->getPlayingNotes(part,keys,velocities);
   if(count>active[part])starts+=count-active[part];
   active[part]=count;
  }
 } monitor;
}
#define FD(NAME) extern "C" __attribute__((export_name(#NAME)))
FD(buf) void *buf(unsigned index){
 if(index==0)return control;
 if(index==1)return pcm;
 if(index==2)return packet;
 return block;
}
FD(start) int start(unsigned a,unsigned b){
 if(synth || a>sizeof control || b>sizeof pcm)return 0;
 auto ctrl=ROMImage::makeROMImage(new ArrayFile(control,a));
 auto samples=ROMImage::makeROMImage(new ArrayFile(pcm,b));
 if(!ctrl || !samples)return 0;
 synth=new Synth();
 synth->setReportHandler3(&monitor);
 return synth->open(*ctrl,*samples,partials);
}
// A new note can require a previous voice to finish releasing first.
// Munt retries that event during render. Keep patch writes in the same
// queue so they cannot overtake notes that still need the old instrument.
FD(msg) int msg(unsigned n){return synth->playMsg(n);}
FD(sysex) int sysex(unsigned len){return len<=sizeof packet && synth->playSysex(packet,len);}
FD(starts) unsigned starts(){return monitor.starts;}
FD(ignored) unsigned ignored(){return monitor.ignored;}
FD(cuts) unsigned cuts(){return monitor.cuts;}
FD(pump) void pump(unsigned n){if(n<=4096)synth->render(block,n);}
