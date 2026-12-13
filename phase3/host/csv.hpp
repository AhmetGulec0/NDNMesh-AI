#pragma once
#include "ndn.hpp"
#include <cstdio>
inline void csvHeader(FILE* f){std::fprintf(f,"timestamp_ms,node,packet_type,data_name,nonce,hop_limit,action,cache_hit,rtt_ms,strategy,experiment_id,reason,face\n");}
inline void csvEvent(FILE* f,const ndn::Event& e,const char* strategy,const char* experiment){char name[512]="";if(e.packet)e.packet->name.uri(name,sizeof name);std::fprintf(f,"%llu,%c,%s,%s,",(unsigned long long)e.time,'A'+e.node,e.packet?(e.packet->type==5?"Interest":"Data"):"",name);if(e.packet&&e.packet->hasNonce)std::fprintf(f,"%u",e.packet->nonce);std::fputc(',',f);if(e.packet&&e.packet->hasHop)std::fprintf(f,"%u",e.packet->hop);std::fprintf(f,",%s,%d,",e.action,e.cache?1:0);if(e.rtt||!std::strcmp(e.action,"DELIVER"))std::fprintf(f,"%llu",(unsigned long long)e.rtt);std::fprintf(f,",%s,%s,%s,",strategy,experiment,e.reason);if(e.face>=0)std::fputc('A'+e.face,f);std::fputc('\n',f);std::fflush(f);}
