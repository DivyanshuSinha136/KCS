#include <stdio.h>
#include <dlfcn.h>
#include <stdint.h>
int main(int argc,char**argv){ void*h=dlopen(argv[1],RTLD_NOW); if(!h){printf("dlopen: %s\n",dlerror());return 1;}
 int64_t(*add)(int64_t,int64_t)=dlsym(h,"add"); int64_t(*sl)(const char*)=dlsym(h,"slen_plus"); int64_t*c=dlsym(h,"counter"); const char**m=dlsym(h,"message");
 int64_t(*many)(int64_t,int64_t,int64_t,int64_t,int64_t,int64_t,int64_t,int64_t,int64_t)=dlsym(h,"many");
 printf("add=%ld slen=%ld counter=%ld msg=%s many=%ld\n",add(5,6),sl("abcd"),*c,*m,many(1,2,3,4,5,6,7,8,9)); return 0; }
