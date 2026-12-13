#pragma once
#include "ndn.hpp"
// Wi-Fi credentials and neighbor IPs are provisioned over USB, not committed.
bool wifiStart(uint8_t node,const char* ssid,const char* password,const char* const peerIps[5]);
bool wifiSend(uint8_t from,uint8_t to,const uint8_t*,size_t);
void wifiPoll(ndn::Node&,uint64_t now);
