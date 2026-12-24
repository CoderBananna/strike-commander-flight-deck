// Browser player. Run Nuked OPL3 in its default OPL2 compatibility mode.
#include "opl3.h"
static opl3_chip chip;
static int16_t block[8192];
#define FD(NAME) __attribute__((export_name(#NAME)))
FD(start) void start(void){OPL3_Reset(&chip,32000);}
FD(buf) void *buf(void){return block;}
FD(reg) void reg(unsigned index,unsigned value){if(index<256)OPL3_WriteReg(&chip,index,value);}
FD(pump) void pump(unsigned n){if(n<=4096)OPL3_GenerateStream(&chip,block,n);}
