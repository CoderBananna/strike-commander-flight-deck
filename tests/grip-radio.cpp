// Offline Windows test. No game is launched and no output goes to a controller.
// Use the same paths and libraries as Air.cpp (see scenery/BUILD.txt).
#define main flight_host
#include "../scenery/Air.cpp"
#undef main
#include <cassert>
#include <iostream>
namespace {
struct Fake {
 bool usb=false,connected=true;int packets=0,modes=0,failAfter=9999;
 bool live(){return connected;}
 bool mode(bool on){modes=modes*10+(on?2:1);return true;}
 bool write(const uint8_t*p,int n){
  assert(n==64&&p[0]==0x88&&p[1]==(usb?30:31));
  assert(!std::memcmp(p+2,p+33,31));
  return ++packets<=failAfter;
 }
};
}
int main(int argc,char**argv){
 using namespace grip;
 vector<int16_t> data(93);
 data[0]=0x1234;data[1]=-1;
 auto wired=block(data,0,true),puck=block(data,0,false);
 assert(wired[2]==0x34&&wired[3]==0x12&&wired[4]==255&&wired[5]==255);
 assert(puck[2]==ulaw(0x1234)&&puck[4]==255&&ulaw(0)==255);
 assert(block(data,92,false)[32]==255);
 for(bool usb:{false,true}){
  Fake a{usb};
  assert(transmit(a,data,[]{return true;}));
  assert(a.packets==(usb?7:3)&&a.modes==121);
  Fake stopped{usb};
  assert(transmit(stopped,data,[&]{return !stopped.packets;}));
  assert(stopped.packets==1&&stopped.modes==121);
  Fake disconnected{usb,false};
  assert(!transmit(disconnected,data,[]{return true;}));
  assert(!disconnected.packets&&!disconnected.modes);
  Fake loss{usb};loss.failAfter=1;
  assert(!transmit(loss,data,[]{return true;}));
  assert(loss.packets==2&&loss.modes==121);
 }
 if(argc>1){
  Bank bank;bank.load(filesystem::u8path(argv[1]));
  assert(bank.lines.size()>=283);
  size_t samples=0;
  for(auto &line:bank.lines){
   auto pcm=voice(line);
   assert(!pcm.empty());
   for(auto s:pcm)assert(abs(int(s))<=21300);
   assert(pcm.front()==0&&pcm.back()==0);
   samples+=pcm.size();
   if(line.pilot==1&&line.slot==17&&argc>2){
    ifstream file(filesystem::u8path(argv[2]),ios::binary);
    file.seekg(44);
    double xy=0,xx=0,yy=0;
    for(auto x:pcm){
     int16_t y;
     if(!file.read((char*)&y,2))break;
     xx+=double(x)*x;xy+=double(x)*y;yy+=double(y)*y;
    }
    cout<<"Billy, Voice boost correlation "<<xy/sqrt(xx*yy)<<endl;
    assert(xy/sqrt(xx*yy)>.97);
   }
  }
  cout<<bank.lines.size()<<" calls, "<<samples<<" voice samples checked"<<endl;
 }
 cout<<"PASS USB, puck, both grips, cancellation, missing controller and lost writes"<<endl;
}
