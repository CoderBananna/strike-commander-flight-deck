// Host terrain materials. No writes to guest memory. All data come from the local verified copy.
#include <cstdio>
struct Land { int16_t height; uint8_t shade,kind,top,bottom; };
static_assert(sizeof(Land)==6);
static Land land[360*360];
struct Tile {uint16_t side; uint8_t px[128*128];};
static Tile tiles[255];
static int ready=0;
static uint64_t texCounters[10];
extern "C" __declspec(dllexport) void terrain_counts(uint64_t *dst){memcpy(dst,texCounters,sizeof(texCounters));}
extern "C" __declspec(dllexport) int materials(const char* path){
 ready=-1;
 FILE *fp=fopen(path,"rb");if(!fp)return 0;
 char sig[8];
 bool ok=fread(sig,1,8,fp)==8 && !memcmp(sig,"FDSURF03",8) && fread(land,sizeof(land),1,fp)==1;
 for(int i=0;i<255 && ok;++i){
  uint16_t wh[2];
  ok=fread(wh,4,1,fp)==1 && wh[0]==wh[1] && wh[0]>=2 && wh[0]<=128;
  if(ok){tiles[i].side=wh[0];ok=fread(tiles[i].px,wh[0]*wh[1],1,fp)==1;}
 }
 ok=ok&&fgetc(fp)==EOF;
 fclose(fp);
 if(ok){ready=1;memset(texCounters,0,sizeof(texCounters));}
 return ok;
}
