#include "pico/stdlib.h"
#include "hardware/adc.h"
#include "ndn.hpp"
#include "strategy.hpp"
#include <cstdio>
#include <cstdlib>
#ifdef NDN_WIFI
#include "wifi_transport.hpp"
#endif
#ifndef NDN_NODE_ID
#define NDN_NODE_ID 4
#endif
// The SDK supplies C++ runtime support; all protocol state is statically allocated.
struct PicoTransport:ndn::Transport {
 bool send(uint8_t from,uint8_t to,const uint8_t* b,size_t n)override{
#ifdef NDN_WIFI
  return wifiSend(from,to,b,n);
#else
  (void)from;(void)to;(void)b;(void)n;return false;
#endif
 }
 bool synthetic()const override{return false;}
 float temperature()override{adc_select_input(4);return 27.0f-(adc_read()*(3.3f/4096)-0.706f)/0.001721f;}
 void event(const ndn::Event& e)override{char name[512]="";if(e.packet)e.packet->name.uri(name,sizeof name);std::printf("%llu,%c,%s,%s,%u,%u,%s,%d,%llu,LLM_FORWARDING,pico,%s,%d\n",(unsigned long long)e.time,'A'+e.node,e.packet?(e.packet->type==5?"Interest":"Data"):"",name,e.packet?e.packet->nonce:0,e.packet?e.packet->hop:0,e.action,e.cache,(unsigned long long)e.rtt,e.reason,e.face);}
};
int main(){stdio_init_all();adc_init();adc_set_temp_sensor_enabled(true);static PicoTransport transport;static ndn::LlmForwarding strategy;static ndn::Node node(NDN_NODE_ID,ndn::topology[NDN_NODE_ID],transport,strategy,NDN_NODE_ID==0,true,1234);sleep_ms(1500);
 std::printf("NDNMesh-AI RP2350 pico2_w core=%u bytes\n",unsigned(sizeof node));
#ifdef NDN_WIFI
 // Provision without storing credentials in source: one USB line, six spaces.
 std::printf("CONFIG required: SSID PASSWORD IP_A IP_B IP_C IP_D IP_E (no spaces within fields)\n");
 char line[400]{},ssid[64]{},password[64]{},ips[5][32]{};unsigned used=0;
 for(;;){int ch=getchar_timeout_us(1000);if(ch<0)continue;if(ch=='\n')break;if(used+1<sizeof line)line[used++]=char(ch);}
 if(std::sscanf(line,"%63s %63s %31s %31s %31s %31s %31s",ssid,password,ips[0],ips[1],ips[2],ips[3],ips[4])!=7){std::printf("ERR config\n");while(true)sleep_ms(1000);}
 const char* peers[]={ips[0],ips[1],ips[2],ips[3],ips[4]};if(!wifiStart(NDN_NODE_ID,ssid,password,peers)){std::printf("ERR wifi_start\n");while(true)sleep_ms(1000);}
#else
 std::printf("TRANSPORT_DISABLED: core-only preparation, not a working Wi-Fi mesh\n");
#endif
 std::printf("timestamp_ms,node,packet_type,data_name,nonce,hop_limit,action,cache_hit,rtt_ms,strategy,experiment_id,reason,face\n");
 char input[128]{};unsigned pos=0;uint32_t nonce=100;
 while(true){uint64_t now=to_ms_since_boot(get_absolute_time());
#ifdef NDN_WIFI
  wifiPoll(node,now);
#endif
  node.tick(now);int ch=getchar_timeout_us(0);if(ch=='\n'){input[pos]=0;node.request(input,++nonce,now);pos=0;}else if(ch>=32&&pos+1<sizeof input)input[pos++]=char(ch);sleep_ms(1);}
}
