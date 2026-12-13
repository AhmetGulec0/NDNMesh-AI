#include "tiny_runtime.h"
#include <cstdio>
#include <chrono>
#include <cstring>
int main(int argc,char**argv){if(argc!=3)return 2;FILE* f=fopen(argv[1],"r"),*o=fopen(argv[2],"w");if(!f||!o)return 2;fprintf(o,"prompt,target,prediction,inference_us\n");char line[200];while(fgets(line,sizeof line,f)){char* tab=strchr(line,'\t');if(!tab)continue;*tab=0;auto t=std::chrono::steady_clock::now();int result=inferRoute(line);auto us=std::chrono::duration_cast<std::chrono::microseconds>(std::chrono::steady_clock::now()-t).count();fprintf(o,"%s,%c,%d,%lld\n",line,tab[1],result,(long long)us);}fclose(f);fclose(o);return 0;}
