from pathlib import Path
r=Path(__file__).resolve().parents[1]
p=r/'core/forwarder.cpp';s=p.read_text()
start=s.index('void Node::forward(');end=s.index('bool Node::producerData',start)
s=s[:start]+'''void Node::forward(Pit& p,uint64_t now,bool forceFlood){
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
''' +s[end:]
s=s.replace('matched=true;satisfy(e,p,from,now);','matched=true;if(from<5){links_[from].successes++;links_[from].rtt=now-e.started;links_[from].timeout=false;}satisfy(e,p,from,now);')
s=s.replace('stats.timeouts++;log(now,"TIMEOUT"','stats.timeouts++;for(unsigned f=0;f<5;f++)if(e.sentMask&(1u<<f)){links_[f].failures++;links_[f].timeout=true;}log(now,"TIMEOUT"')
p.write_text(s)
p=r/'host/udp_main.cpp';s=p.read_text().replace('#include "csv.hpp"','#include "csv.hpp"\n#include "strategy.hpp"')
s=s.replace('unsigned loss=0,delay=0,rng=123;','unsigned loss=0,delay=0,rng=123,bDelay=0;')
s=s.replace('q.due=nowMs()+delay;','q.due=nowMs()+delay+((from==1||to==1)?bDelay:0);')
s=s.replace('Flooding flood;SelfLearning self;ForwardingStrategy& strategy=', 'Flooding flood;SelfLearning self;LlmForwarding llm(argc>13&&std::atoi(argv[13]));ForwardingStrategy& strategy=std::strcmp(argv[2],"LLM_FORWARDING")==0?static_cast<ForwardingStrategy&>(llm):')
s=s.replace('t.rng=123+id;', 't.bDelay=argc>12?std::atoi(argv[12]):0;t.rng=123+id;')
p.write_text(s)
p=r/'firmware/main.cpp';s=p.read_text().replace('#include "ndn.hpp"','#include "ndn.hpp"\n#include "strategy.hpp"').replace('static ndn::SelfLearning strategy;','static ndn::LlmForwarding strategy;').replace('SELF_LEARNING,pico','LLM_FORWARDING,pico');p.write_text(s)
print('Integrated Phase 2 copy; Phase 1 untouched')
