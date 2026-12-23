// SDL window regression test. No game files, physical input or display required.
#define main flight_deck_main
#include "../scenery/Air.cpp"
#undef main
#include <cassert>

static void altEnter(SDL_Window *win){
 SDL_Event event{};
 event.type=SDL_KEYDOWN;
 event.key.windowID=SDL_GetWindowID(win);
 event.key.keysym.sym=SDLK_RETURN;
 event.key.keysym.mod=KMOD_ALT;
 assert(SDL_PushEvent(&event)==1);
 event.type=SDL_KEYUP;
 assert(SDL_PushEvent(&event)==1);
 events();
}

int main(){
 SDL_SetMainReady();
 SDL_setenv("SDL_VIDEODRIVER","dummy",1);
 assert(SDL_Init(SDL_INIT_VIDEO)==0);
 for(bool portable:{false,true}){
  deck=portable;
  test=false;
  SDL_Window *win=openDisplay();
  assert(win);
  auto full=[win]{return (SDL_GetWindowFlags(win)&SDL_WINDOW_FULLSCREEN_DESKTOP)==SDL_WINDOW_FULLSCREEN_DESKTOP;};
  assert(full());
  SDL_Renderer *r=SDL_CreateRenderer(win,-1,SDL_RENDERER_SOFTWARE);
  assert(r&&SDL_RenderSetLogicalSize(r,960,720)==0);
  for(int pass=0;pass<2;pass++){
   altEnter(win);
   assert(full()==(pass==1));
   int w=0,h=0;
   SDL_RenderGetLogicalSize(r,&w,&h);
   assert(w==960&&h==720);
  }
  SDL_DestroyRenderer(r);
  SDL_DestroyWindow(win);
  test=true;
  win=openDisplay();
  assert(win&&(SDL_GetWindowFlags(win)&SDL_WINDOW_HIDDEN));
  assert(!(SDL_GetWindowFlags(win)&SDL_WINDOW_FULLSCREEN));
  SDL_DestroyWindow(win);
  std::printf("OK %s: desktop fullscreen, window, fullscreen, 4:3, hidden replay\n",portable?"Deck":"Windows");
 }
 SDL_Quit();
 return 0;
}
