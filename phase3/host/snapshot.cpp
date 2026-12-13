#include "ndn.hpp"
#include <cstdio>
#include <cstdarg>
namespace ndn {
void Node::snapshot(char* out,size_t capacity,uint64_t now)const{
 size_t used=0;auto append=[&](const char* format,...){if(used>=capacity)return;va_list args;va_start(args,format);int n=vsnprintf(out+used,capacity-used,format,args);va_end(args);if(n>0)used+=size_t(n)<capacity-used?size_t(n):capacity-used;};
 append("{\"node\":\"%c\",\"pit\":[",'A'+id_);bool first=true;char name[512];unsigned pc=0,fc=0,cc=0;
 for(auto& p:pit_)if(p.used){p.interest.name.uri(name,sizeof name);append("%s{\"name\":\"%s\",\"nonce\":%u,\"remaining_ms\":%llu}",first?"":",",name,p.interest.nonce,(unsigned long long)(p.expires>now?p.expires-now:0));first=false;pc++;}
 append("],\"fib\":[");first=true;for(auto& f:fib_)if(f.used&&f.expires>now){f.prefix.uri(name,sizeof name);append("%s{\"prefix\":\"%s\",\"face\":\"%c\"}",first?"":",",name,'A'+f.face);first=false;fc++;}
 append("],\"cs\":[");first=true;for(auto& c:cs_)if(c.used){c.data.name.uri(name,sizeof name);append("%s{\"name\":\"%s\",\"fresh\":%s}",first?"":",",name,now-c.arrival<c.data.freshness?"true":"false");first=false;cc++;}
 append("],\"occupancy\":{\"pit\":%u,\"fib\":%u,\"cs\":%u,\"pit_capacity\":%u,\"fib_capacity\":%u,\"cs_capacity\":%u},\"stats\":{\"tx\":%u,\"rx\":%u,\"drops\":%u,\"delivered\":%u,\"cache_hits\":%u,\"fallbacks\":%u}}",pc,fc,cc,NDN_PIT_SIZE,NDN_FIB_SIZE,NDN_CS_SIZE,stats.tx,stats.rx,stats.drops,stats.delivered,stats.cacheHits,stats.fallbacks);
}
}
