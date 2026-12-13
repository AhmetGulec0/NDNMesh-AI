#include "ndn.hpp"
#include "strategy.hpp"
#include "csv.hpp"
#include <sys/socket.h>
#include <sys/resource.h>
#include <arpa/inet.h>
#include <unistd.h>
#include <fcntl.h>
#include <chrono>
#include <cstdlib>
#include <thread>
#include <string>
#include <algorithm>
using namespace ndn;
static uint64_t clockMs(){return std::chrono::duration_cast<std::chrono::milliseconds>(std::chrono::steady_clock::now().time_since_epoch()).count();}
static std::string escaped(const char* s){std::string out;for(;*s;s++){unsigned char c=*s;if(c=='"'||c=='\\'){out+='\\';out+=c;}else if(c>=32&&c<127)out+=c;else{char b[8];snprintf(b,sizeof b,"\\u%04x",c);out+=b;}}return out;}
struct Udp:Transport {
 int fd,base,id;FILE* csv,*events;const char* strat;bool pending=false;unsigned seq=0;uint64_t began=0;LlmForwarding* llm=nullptr;
 struct Frame{bool used=false;uint8_t to=0;Buffer bytes;uint64_t due=0;} queue[48]{};
 bool send(uint8_t from,uint8_t to,const uint8_t* b,size_t n)override{(void)from;for(auto& q:queue)if(!q.used){q.used=true;q.to=to;q.bytes.n=0;q.bytes.put(b,n);q.due=clockMs()+2;return true;}return false;}
 void event(const Event& e)override{
  csvEvent(csv,e,strat,"phase3");char name[512]="",content[257]="";if(e.packet){e.packet->name.uri(name,sizeof name);if(e.packet->type==6){size_t n=std::min(e.packet->contentLen,sizeof(content)-1);memcpy(content,e.packet->content,n);}}
  fprintf(events,"{\"time_ms\":%llu,\"node\":\"%c\",\"action\":\"%s\",\"reason\":\"%s\",\"kind\":\"%s\",\"name\":\"%s\",\"face\":%d,\"cache\":%s,\"rtt_ms\":%llu,\"request_id\":%u,\"content\":\"%s\"",(unsigned long long)e.time,'A'+e.node,e.action,escaped(e.reason).c_str(),e.packet?(e.packet->type==5?"Interest":"Data"):"",name,e.face,e.cache?"true":"false",(unsigned long long)e.rtt,seq,escaped(content).c_str());
  if(!strcmp(e.action,"MODEL")&&llm)fprintf(events,",\"model_prompt\":\"%s\",\"model_output\":%d,\"inference_us\":%llu",llm->lastPrompt(),llm->decision(),(unsigned long long)llm->inferenceUs());
  fprintf(events,"}\n");fflush(events);if(!strcmp(e.action,"DELIVER"))pending=false;
 }
 void tick(){for(auto& q:queue)if(q.used&&clockMs()>=q.due){sockaddr_in a{};a.sin_family=AF_INET;a.sin_port=htons(base+q.to);a.sin_addr.s_addr=htonl(INADDR_LOOPBACK);ssize_t sent=sendto(fd,q.bytes.b,q.bytes.n,0,(sockaddr*)&a,sizeof a);Packet p;if(decode(q.bytes.b,q.bytes.n,p))event({clockMs(),uint8_t(id),sent==ssize_t(q.bytes.n)?"WIRE_TX":"WIRE_ERROR","UDP_SENDTO",&p,false,0,q.to});q.used=false;}}
};
int main(int argc,char**argv){if(argc!=10)return 2;int id=argv[1][0]-'A';if(id<0||id>4)return 2;int base=atoi(argv[2]),cache=atoi(argv[4]),hops=atoi(argv[6]),targetCount=atoi(argv[7]),interval=atoi(argv[8]);uint64_t duration=strtoull(argv[9],nullptr,10);std::string dir=argv[5];
 Flooding flooding;SelfLearning learning;LlmForwarding llm;ForwardingStrategy& strategy=!strcmp(argv[3],"LLM_FORWARDING")?static_cast<ForwardingStrategy&>(llm):!strcmp(argv[3],"SELF_LEARNING")?static_cast<ForwardingStrategy&>(learning):static_cast<ForwardingStrategy&>(flooding);
 Udp t;t.base=base;t.id=id;t.strat=strategy.name();t.llm=&llm;t.csv=fopen((dir+"/"+argv[1]+".csv").c_str(),"w");t.events=fopen((dir+"/"+argv[1]+".jsonl").c_str(),"w");if(!t.csv||!t.events)return 3;csvHeader(t.csv);t.fd=socket(AF_INET,SOCK_DGRAM,0);sockaddr_in a{};a.sin_family=AF_INET;a.sin_port=htons(base+id);a.sin_addr.s_addr=htonl(INADDR_LOOPBACK);if(bind(t.fd,(sockaddr*)&a,sizeof a)){perror("bind");return 4;}fcntl(t.fd,F_SETFL,O_NONBLOCK);fcntl(STDIN_FILENO,F_SETFL,O_NONBLOCK);
 uint8_t neighbors=topology[id];if(hops==1)neighbors=id==0?2:id==1?1:0;else if(hops==2){neighbors&=~16;if(id==4)neighbors=0;}
 Node node(id,neighbors,t,strategy,id==0,cache,42);int consumer=hops==1?1:hops==2?3:4;uint64_t start=clockMs(),next=start+300,lastSnapshot=0;char input[256];size_t pos=0;bool running=true;
 auto request=[&](const char* name){if(t.pending){t.event({clockMs(),uint8_t(id),"BUSY","REQUEST_PENDING",nullptr});return;}t.seq++;t.began=clockMs();t.pending=true;Packet info;info.name.fromUri(name);info.nonce=1000+t.seq;info.hasNonce=true;t.event({t.began,uint8_t(id),"REQUEST","APPLICATION",&info});node.request(name,1000+t.seq,t.began,500,8,true);next=t.began+interval;};
 while(running&&clockMs()-start<duration){uint64_t now=clockMs();t.tick();node.tick(now);
  for(;;){uint8_t b[MAX_PACKET+1];sockaddr_in src{};socklen_t len=sizeof src;ssize_t n=recvfrom(t.fd,b,sizeof b,0,(sockaddr*)&src,&len);if(n<0)break;int peer=ntohs(src.sin_port)-base;if(src.sin_addr.s_addr==htonl(INADDR_LOOPBACK)&&peer>=0&&peer<5)node.receive(peer,b,size_t(n),clockMs());}
  char buf[256];ssize_t got=read(STDIN_FILENO,buf,sizeof buf);for(ssize_t i=0;i<got;i++){char c=buf[i];if(c=='\n'){input[pos]=0;if(!strcmp(input,"STOP"))running=false;else if(!strncmp(input,"REQ ",4))request(input+4);pos=0;}else if(pos+1<sizeof input)input[pos++]=c;}
  if(t.pending&&now>=t.began&&now-t.began>=1300){t.event({now,uint8_t(id),"REQUEST_TIMEOUT","APPLICATION_DEADLINE",nullptr});t.pending=false;}
  if(id==consumer&&targetCount>0&&t.seq<unsigned(targetCount)&&!t.pending&&now>=next)request("/mesh/A/ping/1");
  if(now-lastSnapshot>=100){char state[32768];node.snapshot(state,sizeof state,now);rusage usage{};getrusage(RUSAGE_SELF,&usage);std::string temp=dir+"/"+argv[1]+".state.tmp",final=dir+"/"+argv[1]+".state.json";FILE* f=fopen(temp.c_str(),"w");if(f){fprintf(f,"{\"time_ms\":%llu,\"rss_peak_kib\":%ld,\"pending\":%s,\"requests\":%u,\"state\":%s}",(unsigned long long)now,usage.ru_maxrss,t.pending?"true":"false",t.seq,state);fclose(f);rename(temp.c_str(),final.c_str());}fprintf(t.events,"{\"time_ms\":%llu,\"node\":\"%c\",\"action\":\"OCCUPANCY\",\"pit\":%zu,\"fib\":%zu,\"cs\":%zu,\"rss_peak_kib\":%ld}\n",(unsigned long long)now,'A'+id,node.pitCount(),node.fibCount(now),node.csCount(),usage.ru_maxrss);fflush(t.events);lastSnapshot=now;}
  std::this_thread::sleep_for(std::chrono::milliseconds(1));}
 close(t.fd);fclose(t.csv);fclose(t.events);return 0;
}
