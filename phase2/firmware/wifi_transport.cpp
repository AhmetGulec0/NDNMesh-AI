#include "wifi_transport.hpp"
#include "pico/cyw43_arch.h"
#include "lwip/udp.h"
#include "lwip/igmp.h"
#include "lwip/netif.h"
#include <cstdio>
#ifndef NDN_USE_BROADCAST
#define NDN_USE_BROADCAST 0
#endif
namespace {
udp_pcb* pcb=nullptr;ip_addr_t group,peers[5];uint8_t ownId;bool validPeer[5]{};
struct Frame {bool used=false;uint8_t from=0;ndn::Buffer b;} ring[16];unsigned writePos=0,readPos=0;
// Source IPv4 whitelist identifies the face; a sender-declared ID is never trusted.
void receive(void*,udp_pcb*,pbuf* p,const ip_addr_t* source,u16_t port){if(!p)return;int face=-1;for(unsigned i=0;i<5;i++)if(validPeer[i]&&ip_addr_cmp(source,&peers[i]))face=i;if(port!=56363||face<0||!(ndn::topology[ownId]&(1u<<face))||p->tot_len>ndn::MAX_PACKET+5||p->tot_len<7){pbuf_free(p);return;}
 uint8_t header[5];pbuf_copy_partial(p,header,5,0);if(header[0]!='N'||header[1]!='M'||header[2]!=1||header[3]!=face||header[4]!=ownId){pbuf_free(p);return;}
 auto& slot=ring[writePos%16];if(slot.used){pbuf_free(p);std::printf("DROP wifi rx_queue_full\n");return;}slot.b.n=p->tot_len-5;pbuf_copy_partial(p,slot.b.b,slot.b.n,5);slot.from=face;slot.used=true;writePos++;pbuf_free(p);}
}
bool wifiStart(uint8_t node,const char* ssid,const char* password,const char* const peerIps[5]){ownId=node;for(unsigned i=0;i<5;i++){validPeer[i]=ipaddr_aton(peerIps[i],&peers[i]);if(!validPeer[i])return false;}if(cyw43_arch_init())return false;cyw43_arch_enable_sta_mode();if(cyw43_arch_wifi_connect_timeout_ms(ssid,password,CYW43_AUTH_WPA2_AES_PSK,15000))return false;pcb=udp_new_ip_type(IPADDR_TYPE_V4);if(!pcb||udp_bind(pcb,IP_ADDR_ANY,56363)!=ERR_OK)return false;udp_recv(pcb,receive,nullptr);
 if(NDN_USE_BROADCAST){ipaddr_aton("255.255.255.255",&group);ip_set_option(pcb,SOF_BROADCAST);}else{ipaddr_aton("224.0.23.170",&group);if(igmp_joingroup_netif(netif_default,ip_2_ip4(&group))!=ERR_OK)return false;}
 return true;
}
bool wifiSend(uint8_t from,uint8_t to,const uint8_t* b,size_t n){if(!pcb||from!=ownId||to>=5||!(ndn::topology[ownId]&(1u<<to)))return false;
 // Transport envelope selects a logical receiver on the shared multicast LAN.
 // The enclosed bytes are unchanged NDN TLV. This is NOT NDNLPv2 framing.
 if(n>ndn::MAX_PACKET)return false;uint8_t frame[ndn::MAX_PACKET+5]={'N','M',1,from,to};std::memcpy(frame+5,b,n);
 pbuf* p=pbuf_alloc(PBUF_TRANSPORT,n+5,PBUF_RAM);if(!p)return false;pbuf_take(p,frame,n+5);err_t err=udp_sendto(pcb,p,&group,56363);pbuf_free(p);return err==ERR_OK;
}
void wifiPoll(ndn::Node& node,uint64_t now){cyw43_arch_poll();while(ring[readPos%16].used){auto& f=ring[readPos%16];node.receive(f.from,f.b.b,f.b.n,now);f.used=false;readPos++;}}
