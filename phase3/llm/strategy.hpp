#pragma once
#include "ndn.hpp"
#include "tiny_runtime.h"
#ifdef PICO_ON_DEVICE
#include "pico/time.h"
#else
#include <chrono>
#endif
namespace ndn {
inline uint64_t routeClock(){
#ifdef PICO_ON_DEVICE
 return time_us_64();
#else
 return std::chrono::duration_cast<std::chrono::microseconds>(std::chrono::steady_clock::now().time_since_epoch()).count();
#endif
}
class LlmForwarding:public ForwardingStrategy {
 char prompt_[38]{};Observation observation_{};bool inject_=false;int raw_=-1;const char* fallback_=nullptr;uint64_t micros_=0;
 public:
 const char* lastPrompt()const{return prompt_;}
 explicit LlmForwarding(bool inject=false):inject_(inject){}
 const char* name()const override{return "LLM_FORWARDING";}
 void observe(const Observation& o)override{observation_=o;}
 const char* fallbackReason()const override{return fallback_;}
 int decision()const override{return raw_;}
 uint64_t inferenceUs()const override{return micros_;}
 uint8_t faces(uint8_t eligible,int learned)override{
  (void)learned;char prompt[38];unsigned n=0;prompt[n++]='7';
  for(unsigned f=0;f<5;f++)for(unsigned k=0;k<7;k++)prompt[n++]=char('0'+observation_.features[f][k]);prompt[n++]='=';prompt[n]=0;std::memcpy(prompt_,prompt,sizeof prompt);
  uint64_t start=routeClock();raw_=inferRoute(prompt);micros_=routeClock()-start;fallback_=nullptr;
  // Explicit fault injection AFTER actual inference, never called a model prediction.
  if(inject_){raw_=99;fallback_="INJECTED_INVALID_DECISION";}
  else if(micros_>100000)fallback_="MODEL_TIME_BUDGET";
  else if(raw_<0||raw_>5)fallback_="INVALID_MODEL_OUTPUT";
  else if(raw_<5&&!(eligible&(1u<<raw_)))fallback_="INELIGIBLE_MODEL_FACE";
  if(fallback_)return eligible;
  return raw_==5?eligible:uint8_t(1u<<raw_);
 }
};
}
