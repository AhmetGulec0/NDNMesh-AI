#include "ndn.hpp"
#include "csv.hpp"
#include "strategy.hpp"
#include <sys/socket.h>
#include <arpa/inet.h>
#include <unistd.h>
#include <fcntl.h>
#include <chrono>
#include <cstdlib>
#include <thread>
using namespace ndn;
static uint64_t nowMs(){return std::chrono::duration_cast<std::chrono::milliseconds>(std::chrono::steady_clock::now().time_since_epoch()).count();}
struct Udp:Transport{
 int fd=-1,base=31000;unsigned loss=0,delay=0,rng=123,bDelay=0;FILE* logFile=nullptr;const char* strategy="",*experiment="";struct Queued{bool used=false;Buffer b;uint8_t to=0;uint64_t due=0;} queue[NDN_QUEUE_SIZE];
 bool send(uint8_t from,uint8_t to,const uint8_t* b,size_t n)override{rng=rng*1664525u+1013904223u;if(rng%100<loss){Packet p;if(decode(b,n,p))event({nowMs(),from,"DROP","INJECTED_LOSS",&p,false,0,to});return true;}for(auto& q:queue)if(!q.used){q.used=true;q.b.n=0;q.b.put(b,n);q.to=to;q.due=nowMs()+delay+((from==1||to==1)?bDelay:0);return true;}return false;}
 void tick(){for(auto& q:queue)if(q.used&&nowMs()>=q.due){sockaddr_in a{};a.sin_family=AF_INET;a.sin_port=htons(base+q.to);a.sin_addr.s_addr=htonl(INADDR_LOOPBACK);auto n=sendto(fd,q.b.b,q.b.n,0,(sockaddr*)&a,sizeof a);if(n!=ssize_t(q.b.n))std::perror("sendto");q.used=false;}}
 void event(const Event& e)override{csvEvent(logFile,e,strategy,experiment);}
};
int main(int argc,char** argv){if(argc<9){std::fprintf(stderr,"usage: ndn_udp NODE STRATEGY CACHE CSV EXPERIMENT DURATION_MS COUNT INTERVAL_MS [BASE=31000] [LOSS_PERCENT=0] [DELAY_MS=0]\n");return 2;}
 unsigned id=unsigned(argv[1][0]-'A');if(id>4)return 2;Flooding flood;SelfLearning self;LlmForwarding llm(argc>13&&std::atoi(argv[13]));ForwardingStrategy& strategy=std::strcmp(argv[2],"LLM_FORWARDING")==0?static_cast<ForwardingStrategy&>(llm):std::strcmp(argv[2],"SELF_LEARNING")==0?static_cast<ForwardingStrategy&>(self):static_cast<ForwardingStrategy&>(flood);Udp t;t.base=argc>9?std::atoi(argv[9]):31000;t.loss=argc>10?std::atoi(argv[10]):0;t.delay=argc>11?std::atoi(argv[11]):0;t.bDelay=argc>12?std::atoi(argv[12]):0;t.rng=123+id;t.strategy=strategy.name();t.experiment=argv[5];t.logFile=std::fopen(argv[4],"w");if(!t.logFile)return 2;csvHeader(t.logFile);t.fd=socket(AF_INET,SOCK_DGRAM,0);sockaddr_in addr{};addr.sin_family=AF_INET;addr.sin_port=htons(t.base+id);addr.sin_addr.s_addr=htonl(INADDR_LOOPBACK);if(bind(t.fd,(sockaddr*)&addr,sizeof addr)<0){std::perror("bind");return 2;}fcntl(t.fd,F_SETFL,O_NONBLOCK);Node node(id,topology[id],t,strategy,id==0,std::atoi(argv[3])!=0,42);uint64_t start=nowMs(),next=start+250;unsigned count=std::atoi(argv[7]),sent=0,interval=std::atoi(argv[8]);uint64_t duration=std::strtoull(argv[6],nullptr,10);
 while(nowMs()-start<duration){uint64_t now=nowMs();t.tick();node.tick(now);for(;;){uint8_t b[MAX_PACKET+1];sockaddr_in src{};socklen_t sl=sizeof src;ssize_t n=recvfrom(t.fd,b,sizeof b,0,(sockaddr*)&src,&sl);if(n<0)break;int peer=int(ntohs(src.sin_port))-t.base;if(src.sin_addr.s_addr!=htonl(INADDR_LOOPBACK)||peer<0||peer>4)continue;node.receive(uint8_t(peer),b,size_t(n),now);}
  if(id==4&&sent<count&&now>=next){node.request("/mesh/A/ping/1",1000+sent,now,600,8,true);sent++;next=now+interval;}std::this_thread::sleep_for(std::chrono::milliseconds(1));}
 std::fprintf(stderr,"node=%c delivered=%u tx=%u rx=%u drop=%u cache=%u fallback=%u\n",'A'+id,node.stats.delivered,node.stats.tx,node.stats.rx,node.stats.drops,node.stats.cacheHits,node.stats.fallbacks);close(t.fd);std::fclose(t.logFile);return 0;
}
