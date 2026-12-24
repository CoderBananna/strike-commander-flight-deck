// Flight Deck / GPL-2.0-or-later. Only touch the session's private copies.
// The game loads its own Roland driver, patches and adaptive score.
#pragma once
#include <windows.h>
#include <cstdlib>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <string>
#include <vector>
namespace roland {
namespace fs=std::filesystem;
// Munt can cut off a ringing sound to free partials for a new one.
// The base fits in 48 but some combat and cinematic cues exceed 64.
// Keep the original hardware limit available for listening comparisons.
inline const char *partials(){
 const char *value=std::getenv("FD_MT32_PARTIALS");
 return value && !std::strcmp(value,"32")?"32":"96";
}
struct Config {
 fs::path file,backup;
 std::string original,selected;
 bool changed=false;
 static bool read(const fs::path& name,std::string& bytes){
  if(!fs::is_regular_file(name)||fs::is_symlink(name)||fs::file_size(name)>8192)return false;
  std::ifstream src(name,std::ios::binary);
  if(!src)return false;
  bytes.assign(std::istreambuf_iterator<char>(src),{});
  return !src.bad();
 }
 static bool variant(const std::string& s,std::string& out){
  out=s;
  bool found=false;
  for(size_t i=0;i<out.size();){
   auto end=out.find_first_of("\r\n",i);
   if(end==std::string::npos)end=out.size();
   if(end>=i+3 && out[i]=='-' && (out[i+1]=='m'||out[i+1]=='M')){
    if(found)return false;
    found=true;out.replace(i,end-i,"-mr");end=i+3;
   }
   i=end+1;
  }
  return found;
 }
 bool apply(const fs::path& path){
  file=path;backup=path;backup+=L".fd-roland";
  if(!read(file,original)||!variant(original,selected))return false;
  // If the PC lost power previously, accept only an exact pair.
  if(fs::exists(backup)){
   std::string prior,expected;
   if(!read(backup,prior)||!variant(prior,expected)||expected!=original)return false;
   original=prior;selected=expected;changed=true;return true;
  }
  if(original==selected)return true;
  auto tmp=file;tmp+=L".fd-new";
  auto fp=_wfopen(tmp.c_str(),L"wbx");if(!fp)return false;
  bool ok=std::fwrite(selected.data(),1,selected.size(),fp)==selected.size();
  if(std::fclose(fp)!=0||!ok){fs::remove(tmp);return false;}
  if(!MoveFileW(file.c_str(),backup.c_str())){fs::remove(tmp);return false;}
  if(!MoveFileW(tmp.c_str(),file.c_str())){
   MoveFileW(backup.c_str(),file.c_str());fs::remove(tmp);return false;
  }
  changed=true;return true;
 }
 // The DOS menu can keep a read handle open if the player closes it
 // during calibration. Windows then denies renaming our private copy.
 // In that case put back just the one driver byte, under an exclusive
 // writer lock. Never rewrite a different, linked or resized file.
 bool restoreByte(){
  if(original.size()!=selected.size())return false;
  auto at=original.find_first_of('\0');
  if(at!=std::string::npos)return false;
  at=0;
  while(at<original.size()&&original[at]==selected[at])++at;
  if(at==original.size()||selected.substr(at+1)!=original.substr(at+1))return false;
  std::string check(selected.size(),0);
  HANDLE h=CreateFileW(file.c_str(),GENERIC_READ|GENERIC_WRITE,FILE_SHARE_READ,nullptr,
                       OPEN_EXISTING,FILE_FLAG_OPEN_REPARSE_POINT,nullptr);
  if(h==INVALID_HANDLE_VALUE)return false;
  BY_HANDLE_FILE_INFORMATION info{};
  DWORD n=0;
  bool ok=GetFileInformationByHandle(h,&info)&&info.nNumberOfLinks==1&&
    !(info.dwFileAttributes&FILE_ATTRIBUTE_REPARSE_POINT)&&!info.nFileSizeHigh&&
    info.nFileSizeLow==check.size()&&ReadFile(h,check.data(),DWORD(check.size()),&n,nullptr)&&
    n==check.size()&&check==selected&&SetFilePointer(h,LONG(at),nullptr,FILE_BEGIN)==at&&
    WriteFile(h,original.data()+at,1,&n,nullptr)&&n==1&&FlushFileBuffers(h);
  CloseHandle(h);
  return ok&&DeleteFileW(backup.c_str());
 }
 bool restore()noexcept{
  if(!changed)return true;
  try{
   std::string a,b;
   if(!read(file,a)||a!=selected||!read(backup,b)||b!=original)return false;
   if(!MoveFileExW(backup.c_str(),file.c_str(),MOVEFILE_REPLACE_EXISTING)&&!restoreByte())return false;
   changed=false;return true;
  }catch(...){return false;}
 }
 ~Config(){restore();}
};
struct Session {
 Config sc,addon;
 bool start(const fs::path& dir){
  try{
   if(!fs::is_directory(dir)||fs::is_symlink(dir))return false;
   if(!sc.apply(dir/"SC.CFG"))return false;
   return !fs::exists(dir/"SCTO1.CFG")||addon.apply(dir/"SCTO1.CFG");
  }catch(...){return false;}
 }
 bool finish(){bool a=addon.restore();return sc.restore()&&a;}
};
}
