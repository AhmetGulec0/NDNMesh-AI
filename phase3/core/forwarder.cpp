#include "ndn.hpp"
#include <cstdio>
namespace ndn {
Node::Node(uint8_t id,uint8_t neighbors,Transport& t,ForwardingStrategy& s,bool producer,bool cache,uint32_t seed):transport_(t),strategy_(s),id_(id),neighbors_(neighbors&31),producer_(producer),cache_(cache),rng_(seed^(uint32_t(id+1)*0x9e3779b9u)){if(!rng_)rng_=1;}
uint32_t Node::random(){rng_^=rng_<<13;rng_^=rng_>>17;rng_^=rng_<<5;return rng_;}
void Node::log(uint64_t now,const char* action,const char* why,const Packet* p,bool cache,uint64_t rtt,int face){transport_.event({now,id_,action,why,p,cache,rtt,face});}
void Node::drop(uint64_t now,const char* why,const Packet* p){stats.drops++;log(now,"DROP",why,p);}
size_t Node::pitCount()const{size_t n=0;for(const auto& e:pit_)n+=e.used;return n;}
size_t Node::csCount()const{size_t n=0;for(const auto& e:cs_)n+=e.used;return n;}
int Node::lookup(const Name& name,uint64_t now)const{int face=-1;size_t longest=0;for(const auto& e:fib_)if(e.used&&now<e.expires&&e.prefix.prefixOf(name)&&e.prefix.n>=longest){longest=e.prefix.n;face=e.face;}return face;}
void Node::learn(const Name& name,uint8_t face,uint64_t now){Name prefix=name.first(2);Fib* slot=nullptr;for(auto& e:fib_){if(e.used&&e.prefix.equals(prefix)){slot=&e;break;}if(!e.used||now>=e.expires)slot=&e;}if(!slot){drop(now,"FIB_FULL",nullptr);return;}*slot={true,prefix,face,now+30000};stats.learned++;log(now,"FIB","LEARN",nullptr,false,0,face);}
bool Node::schedule(const Packet& p,uint8_t to,uint64_t now,uint32_t ticket){for(auto& q:queue_)if(!q.used){q=Pending{};q.to=to;q.ticket=ticket;q.due=now+5+random()%46;if(p.type==5){if(!encodeInterest(p,q.wire))return false;}else q.wire=p.wire;q.used=true;return true;}stats.queueFull++;drop(now,"QUEUE_FULL",&p);return false;}
void Node::forward(Pit& p,uint64_t now,bool forceFlood){
 uint8_t eligible=neighbors_&~p.downstream;
 if(p.interest.hasHop&&p.interest.hop==0){drop(now,"HOP_EXHAUSTED",&p.interest);return;}
 int learned=lookup(p.interest.name,now);Observation o;
 for(unsigned f=0;f<5;f++)if(eligible&(1u<<f)){
  auto& l=links_[f];uint32_t total=l.successes+l.failures;unsigned loss=total?l.failures*100/total:0;
  uint8_t values[7]={1,uint8_t(l.rtt<100?0:l.rtt<300?1:2),uint8_t(loss<10?0:loss<40?1:2),uint8_t(l.successes>0),uint8_t(learned==int(f)),uint8_t(!l.timeout),uint8_t(l.timeout)};
  std::memcpy(o.features[f],values,7);
 }
 strategy_.observe(o);uint8_t faces=forceFlood?eligible:strategy_.faces(eligible,learned);
 if(!forceFlood&&!std::strcmp(strategy_.name(),"LLM_FORWARDING")){
  char reason[100];std::snprintf(reason,sizeof reason,"decision=%d inference_us=%llu",strategy_.decision(),(unsigned long long)strategy_.inferenceUs());log(now,"MODEL",reason,&p.interest);
  if(strategy_.fallbackReason()){stats.fallbacks++;log(now,"FALLBACK",strategy_.fallbackReason(),&p.interest);}
 }
 faces &= eligible;p.sentMask=faces;
 p.learnedPath=!forceFlood&&((learned>=0&&faces==uint8_t(1u<<learned)&&!std::strcmp(strategy_.name(),"SELF_LEARNING"))||!std::strcmp(strategy_.name(),"LLM_FORWARDING"));
 for(uint8_t f=0;f<5;f++)if(faces&(1u<<f))schedule(p.interest,f,now,p.ticket);
}
bool Node::producerData(const Packet& interest,Packet& data){if(!producer_)return false;Name ping,temp;ping.fromUri("/mesh/A/ping/1");temp.fromUri("/mesh/A/temp/42");bool isPing=interest.name.equals(ping)||(interest.canPrefix&&interest.name.prefixOf(ping));if(!isPing&&!interest.name.equals(temp))return false;data=Packet{};data.type=6;data.name=isPing?ping:temp;data.freshness=1000;char text[100];if(isPing)std::snprintf(text,sizeof text,"pong");else std::snprintf(text,sizeof text,"%s:%.2fC",transport_.synthetic()?"synthetic_sensor":"RP2350_internal_sensor",double(transport_.temperature()));data.contentLen=std::strlen(text);std::memcpy(data.content,text,data.contentLen);return encodeData(data,data.wire);}
void Node::satisfy(Pit& p,const Packet& d,uint8_t source,uint64_t now){for(uint8_t f=0;f<=LOCAL;f++)if((p.downstream&(1u<<f))&&f!=source){if(f==LOCAL){stats.delivered++;stats.lastRtt=now-p.started;log(now,"DELIVER","MATCHED_PIT",&d,false,stats.lastRtt);}else schedule(d,f,now);}p.used=false;}
bool Node::request(const char* name,uint32_t nonce,uint64_t now,uint64_t lifetime,uint8_t hop,bool fresh,bool prefix){Packet p;p.hasNonce=true;p.nonce=nonce;p.hasHop=true;p.hop=hop;p.mustFresh=fresh;p.canPrefix=prefix;p.lifetime=lifetime;Buffer b;if(!p.name.fromUri(name)||!encodeInterest(p,b))return false;receive(LOCAL,b.b,b.n,now);return true;}
void Node::receive(uint8_t from,const uint8_t* bytes,size_t len,uint64_t now){
 if(from!=LOCAL&&(from>=5||!(neighbors_&(1u<<from)))){drop(now,"NON_NEIGHBOR",nullptr);return;}tick(now);Packet p;const char* err;if(!decode(bytes,len,p,&err)){drop(now,err,nullptr);return;}stats.rx++;log(now,"RX","ACCEPT",&p,false,0,from);
 if(p.type==5){
  if(p.hasHop){if(!p.hop){drop(now,"HOP_ZERO",&p);return;}p.hop--;}
  if(!p.hasNonce){if(from!=LOCAL){drop(now,"MISSING_NETWORK_NONCE",&p);return;}p.hasNonce=true;p.nonce=random();}
  for(const auto& e:seen_)if(e.used&&now<e.expires&&e.nonce==p.nonce&&e.name.equals(p.name)){stats.duplicates++;drop(now,"DUPLICATE_NONCE",&p);return;}
  seen_[seenPos_++%NDN_SEEN_SIZE]={true,p.name,p.nonce,now+60000};
  if(!p.lifetime){drop(now,"ZERO_LIFETIME",&p);return;}if(p.lifetime>60000)p.lifetime=60000;
  for(auto& e:pit_)if(e.used&&e.interest.name.equals(p.name)&&e.interest.canPrefix==p.canPrefix&&e.interest.mustFresh==p.mustFresh){e.downstream|=1u<<from;log(now,"PIT","AGGREGATE",&p);return;}
  Pit* slot=nullptr;for(auto& e:pit_)if(!e.used){slot=&e;break;}if(!slot){drop(now,"PIT_FULL",&p);return;}
  *slot=Pit{};slot->used=true;slot->interest=p;slot->downstream=uint8_t(1u<<from);slot->started=now;slot->expires=now+p.lifetime;slot->ticket=++ticket_;
  if(cache_)for(auto& e:cs_)if(e.used&&match(p,e.data)&&(!p.mustFresh||(e.data.freshness>0&&now-e.arrival<e.data.freshness))){stats.cacheHits++;log(now,"CACHE","HIT",&p,true);satisfy(*slot,e.data,255,now);return;}
  Packet data;if(producerData(p,data)){satisfy(*slot,data,255,now);log(now,"PRODUCE","LOCAL",&data);return;}forward(*slot,now);
 } else {
  bool matched=false;for(auto& e:pit_)if(e.used&&now<e.expires&&match(e.interest,p)){matched=true;if(from<5){links_[from].successes++;links_[from].rtt=now-e.started;links_[from].timeout=false;}satisfy(e,p,from,now);}if(!matched){drop(now,"UNSOLICITED_DATA",&p);return;}
  if(from<5)learn(p.name,from,now);
  if(cache_){Cs* slot=nullptr;for(auto& e:cs_)if(e.used&&e.data.name.equals(p.name)){slot=&e;break;}if(!slot)slot=&cs_[csPos_++%NDN_CS_SIZE];*slot={true,p,now};}
 }
}
void Node::tick(uint64_t now){
 for(auto& e:pit_)if(e.used&&now>=e.expires){stats.timeouts++;for(unsigned f=0;f<5;f++)if(e.sentMask&(1u<<f)){links_[f].failures++;links_[f].timeout=true;}log(now,"TIMEOUT","PIT",&e.interest);if(e.learnedPath&&!e.retried){for(auto& f:fib_)if(f.used&&f.prefix.prefixOf(e.interest.name))f.used=false;e.retried=true;e.interest.nonce=random();e.ticket=++ticket_;e.expires=now+e.interest.lifetime;stats.fallbacks++;log(now,"FALLBACK","FLOODING",&e.interest);seen_[seenPos_++%NDN_SEEN_SIZE]={true,e.interest.name,e.interest.nonce,now+60000};forward(e,now,true);}else e.used=false;}
 for(auto& q:queue_)if(q.used&&now>=q.due){q.used=false;bool valid=q.ticket==0;if(!valid)for(auto& p:pit_)if(p.used&&p.ticket==q.ticket)valid=true;if(!valid)continue;Packet p;if(!decode(q.wire.b,q.wire.n,p))continue;if(transport_.send(id_,q.to,q.wire.b,q.wire.n)){stats.tx++;log(now,"TX","SEND",&p,false,0,q.to);}else drop(now,"TRANSPORT_SEND",&p);}
}
}
