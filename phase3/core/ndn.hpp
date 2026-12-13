#pragma once
#include <cstdint>
#include <cstddef>
#include <cstring>
#ifndef NDN_PIT_SIZE
#define NDN_PIT_SIZE 16
#endif
#ifndef NDN_FIB_SIZE
#define NDN_FIB_SIZE 8
#endif
#ifndef NDN_CS_SIZE
#define NDN_CS_SIZE 8
#endif
#ifndef NDN_QUEUE_SIZE
#define NDN_QUEUE_SIZE 48
#endif
#ifndef NDN_SEEN_SIZE
#define NDN_SEEN_SIZE 64
#endif
namespace ndn {
constexpr size_t MAX_PACKET=512,MAX_NAME=128,MAX_CONTENT=256;
constexpr uint8_t LOCAL=5;
struct Buffer { uint8_t b[MAX_PACKET]{}; size_t n=0; bool put(const void* p,size_t k){if(k>sizeof b-n)return false;if(k)std::memcpy(b+n,p,k);n+=k;return true;} };
bool varWrite(Buffer&,uint64_t); bool varRead(const uint8_t*,size_t,size_t&,uint64_t&);
bool tlv(Buffer&,uint64_t,const void*,size_t);
void sha256(const uint8_t*,size_t,uint8_t out[32]);
struct Name {
 uint8_t b[MAX_NAME]{}; size_t n=0;
 bool fromUri(const char*); void uri(char*,size_t)const;
 bool equals(const Name& o)const{return n==o.n&&!std::memcmp(b,o.b,n);}
 bool prefixOf(const Name& o)const{return n<=o.n&&!std::memcmp(b,o.b,n);}
 Name first(unsigned components)const;
};
struct Packet {
 uint8_t type=5; Name name; bool canPrefix=false,mustFresh=false,hasNonce=false,hasHop=false;
 uint32_t nonce=0; uint64_t lifetime=4000,freshness=0; uint8_t hop=8;
 uint8_t content[MAX_CONTENT]{};size_t contentLen=0;Buffer wire;
};
bool encodeInterest(const Packet&,Buffer&);bool encodeData(const Packet&,Buffer&);
bool decode(const uint8_t*,size_t,Packet&,const char** error=nullptr);
struct Event {uint64_t time;uint8_t node;const char* action;const char* reason;const Packet* packet;bool cache=false;uint64_t rtt=0;int face=-1;};
struct Transport {virtual ~Transport()=default;virtual bool send(uint8_t from,uint8_t to,const uint8_t*,size_t)=0;virtual void event(const Event&){};virtual float temperature(){return 23.5f;}virtual bool synthetic()const{return true;}};
struct Observation {uint8_t features[5][7]{};};
struct ForwardingStrategy {virtual ~ForwardingStrategy()=default;virtual const char* name()const=0;virtual uint8_t faces(uint8_t eligible,int learned)=0;virtual void observe(const Observation&){};virtual const char* fallbackReason()const{return nullptr;}virtual int decision()const{return -1;}virtual uint64_t inferenceUs()const{return 0;}};
struct Flooding:ForwardingStrategy{const char* name()const override{return "FLOODING";}uint8_t faces(uint8_t e,int)override{return e;}};
struct SelfLearning:ForwardingStrategy{const char* name()const override{return "SELF_LEARNING";}uint8_t faces(uint8_t e,int l)override{return l>=0&&(e&(1u<<l))?uint8_t(1u<<l):e;}};
struct Stats {uint32_t rx=0,tx=0,drops=0,duplicates=0,timeouts=0,cacheHits=0,learned=0,delivered=0,fallbacks=0,queueFull=0;uint64_t lastRtt=0;};
class Node {
 struct Pit {bool used=false,retried=false,learnedPath=false;Packet interest;uint8_t downstream=0,sentMask=0;uint64_t expires=0,started=0;uint32_t ticket=0;};
 struct Fib {bool used=false;Name prefix;uint8_t face=0;uint64_t expires=0;};
 struct Cs {bool used=false;Packet data;uint64_t arrival=0;};
 struct Seen {bool used=false;Name name;uint32_t nonce=0;uint64_t expires=0;};
 struct Pending {bool used=false;uint8_t to=0;Buffer wire;uint64_t due=0;uint32_t ticket=0;};
 Pit pit_[NDN_PIT_SIZE]{};Fib fib_[NDN_FIB_SIZE]{};Cs cs_[NDN_CS_SIZE]{};Seen seen_[NDN_SEEN_SIZE]{};Pending queue_[NDN_QUEUE_SIZE]{};
 struct LinkObservation {uint32_t successes=0,failures=0;uint64_t rtt=150;bool timeout=false;} links_[5]{};
 Transport& transport_;ForwardingStrategy& strategy_;uint8_t id_,neighbors_;bool producer_,cache_;uint32_t rng_,ticket_=0;unsigned seenPos_=0,csPos_=0;
 void log(uint64_t,const char*,const char*,const Packet*,bool=false,uint64_t=0,int=-1);
 void drop(uint64_t,const char*,const Packet*);uint32_t random();bool schedule(const Packet&,uint8_t,uint64_t,uint32_t=0);
 void forward(Pit&,uint64_t,bool forceFlood=false);void learn(const Name&,uint8_t,uint64_t);void satisfy(Pit&,const Packet&,uint8_t,uint64_t);
 bool producerData(const Packet&,Packet&); bool match(const Packet& i,const Packet& d)const{return i.canPrefix?i.name.prefixOf(d.name):i.name.equals(d.name);}
 public:
 void snapshot(char* out,size_t capacity,uint64_t now)const;
 size_t fibCount(uint64_t now)const{size_t n=0;for(const auto& f:fib_)n+=f.used&&f.expires>now;return n;}
 Stats stats; Node(uint8_t id,uint8_t neighbors,Transport&,ForwardingStrategy&,bool producer=false,bool cache=true,uint32_t seed=1);
 void receive(uint8_t from,const uint8_t*,size_t,uint64_t now);bool request(const char* name,uint32_t nonce,uint64_t now,uint64_t lifetime=500,uint8_t hop=8,bool fresh=true,bool prefix=false);
 void tick(uint64_t now);int lookup(const Name&,uint64_t)const;size_t pitCount()const;size_t csCount()const;uint8_t id()const{return id_;}const char* strategyName()const{return strategy_.name();}
};
constexpr uint8_t topology[5]={uint8_t((1<<1)|(1<<2)),uint8_t((1<<0)|(1<<3)),uint8_t((1<<0)|(1<<3)),uint8_t((1<<1)|(1<<2)|(1<<4)),uint8_t(1<<3)};
}
