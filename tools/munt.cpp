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
 return synth->open(*ctrl,*samples);
}
FD(msg) void msg(unsigned n){synth->playMsgNow(n);}
FD(sysex) void sysex(unsigned len){if(len<=sizeof packet)synth->playSysexNow(packet,len);}
FD(pump) void pump(unsigned n){if(n<=4096)synth->render(block,n);}
