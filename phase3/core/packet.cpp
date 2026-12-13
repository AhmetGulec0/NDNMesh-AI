#include "ndn.hpp"
#include <cstdio>
namespace ndn {
bool varWrite(Buffer& b,uint64_t v){uint8_t x[9];size_t n=v<=252?0:v<=65535?2:v<=0xffffffffULL?4:8;x[0]=n==0?uint8_t(v):n==2?253:n==4?254:255;for(size_t i=0;i<n;i++)x[i+1]=uint8_t(v>>(8*(n-i-1)));return b.put(x,n+1);}
bool varRead(const uint8_t* b,size_t n,size_t& p,uint64_t& v){if(p>=n)return false;uint8_t a=b[p++];if(a<=252){v=a;return true;}size_t k=a==253?2:a==254?4:8;if(k>n-p)return false;v=0;for(size_t i=0;i<k;i++)v=(v<<8)|b[p++];return (k==2&&v>252)||(k==4&&v>65535)||(k==8&&v>0xffffffffULL);}
bool tlv(Buffer& b,uint64_t t,const void* p,size_t n){return t>0&&t<=0xffffffffULL&&varWrite(b,t)&&varWrite(b,n)&&b.put(p,n);}
static bool nni(Buffer& b,uint64_t t,uint64_t v){uint8_t x[8];size_t n=v<=255?1:v<=65535?2:v<=0xffffffffULL?4:8;for(size_t i=0;i<n;i++)x[i]=uint8_t(v>>(8*(n-i-1)));return tlv(b,t,x,n);}
static bool number(const uint8_t* b,size_t n,uint64_t& v){if(n!=1&&n!=2&&n!=4&&n!=8)return false;v=0;for(size_t i=0;i<n;i++)v=(v<<8)|b[i];return true;}
struct Reader {const uint8_t* b;size_t n,p=0;bool next(uint64_t& t,const uint8_t*& v,size_t& k,size_t& start){start=p;uint64_t len;if(!varRead(b,n,p,t)||!t||t>0xffffffffULL||!varRead(b,n,p,len)||len>n-p)return false;k=size_t(len);v=b+p;p+=k;return true;}};
bool Name::fromUri(const char* s){n=0;if(!s||*s!='/')return false;s++;Buffer tmp;while(*s){const char* start=s;while(*s&&*s!='/')s++;size_t k=size_t(s-start);if(!k||!tlv(tmp,8,start,k)||tmp.n>MAX_NAME)return false;if(*s){s++;if(!*s)return false;}}n=tmp.n;std::memcpy(b,tmp.b,n);return true;}
void Name::uri(char* s,size_t cap)const{if(!cap)return;size_t out=0;Reader r{b,n};while(r.p<n){uint64_t t;const uint8_t* v;size_t k,start;if(!r.next(t,v,k,start))break;if(out+1<cap)s[out++]='/';for(size_t i=0;i<k&&out+1<cap;i++){unsigned ch=v[i];if((ch>='a'&&ch<='z')||(ch>='A'&&ch<='Z')||(ch>='0'&&ch<='9')||ch=='-'||ch=='_'||ch=='.')s[out++]=char(ch);else if(out+3<cap){static const char* hex="0123456789ABCDEF";s[out++]='%';s[out++]=hex[ch>>4];s[out++]=hex[ch&15];}}}s[out]=0;}
Name Name::first(unsigned count)const{Name out;Reader r{b,n};while(r.p<n&&count--){uint64_t t;const uint8_t* v;size_t k,start;if(!r.next(t,v,k,start))return out;out.n=r.p;}std::memcpy(out.b,b,out.n);return out;}
static bool readName(const uint8_t* b,size_t n,Name& name){if(n>MAX_NAME)return false;Reader r{b,n};while(r.p<n){uint64_t t;const uint8_t* v;size_t k,s;if(!r.next(t,v,k,s)||t!=8)return false;}name.n=n;std::memcpy(name.b,b,n);return true;}
bool encodeInterest(const Packet& p,Buffer& out){Buffer b;out.n=0;if(!p.name.n||p.name.n>MAX_NAME||!tlv(b,7,p.name.b,p.name.n))return false;if(p.canPrefix&&!tlv(b,0x21,nullptr,0))return false;if(p.mustFresh&&!tlv(b,0x12,nullptr,0))return false;if(p.hasNonce){uint8_t v[4]={uint8_t(p.nonce>>24),uint8_t(p.nonce>>16),uint8_t(p.nonce>>8),uint8_t(p.nonce)};if(!tlv(b,10,v,4))return false;}if(!nni(b,12,p.lifetime))return false;if(p.hasHop&&!tlv(b,0x22,&p.hop,1))return false;return tlv(out,5,b.b,b.n);}
bool encodeData(const Packet& p,Buffer& out){Buffer b,m,si;out.n=0;if(p.name.n>MAX_NAME||p.contentLen>MAX_CONTENT||!tlv(b,7,p.name.b,p.name.n)||!nni(m,0x19,p.freshness)||!tlv(b,0x14,m.b,m.n)||!tlv(b,0x15,p.content,p.contentLen)||!nni(si,0x1b,0)||!tlv(b,0x16,si.b,si.n))return false;uint8_t digest[32];sha256(b.b,b.n,digest);return tlv(b,0x17,digest,32)&&tlv(out,6,b.b,b.n);}
bool decode(const uint8_t* bytes,size_t len,Packet& out,const char** error){
 auto fail=[&](const char* why){if(error)*error=why;return false;};out=Packet{};if(!bytes||len>MAX_PACKET)return fail("size");Reader outer{bytes,len};uint64_t type;const uint8_t* b;size_t n,s;if(!outer.next(type,b,n,s)||outer.p!=len||(type!=5&&type!=6))return fail("outer");out.type=uint8_t(type);Reader r{b,n};int rank=0;unsigned seen=0;bool name=false,sig=false,value=false;size_t signedLength=0;const uint8_t* signature=nullptr;
 while(r.p<n){uint64_t t;const uint8_t* v;size_t k,start;if(!r.next(t,v,k,start))return fail("tlv");int current=0;
  if(type==5){switch(t){case 7:current=1;break;case 0x21:current=2;break;case 0x12:current=3;break;case 10:current=4;break;case 12:current=5;break;case 0x22:current=6;break;case 0x24:return fail("unsupported_parameters");default:break;}}
  else {switch(t){case 7:current=1;break;case 0x14:current=2;break;case 0x15:current=3;break;case 0x16:current=4;break;case 0x17:current=5;break;default:break;}}
  bool critical=t<=31||(t&1);if(!name&&t!=7)return fail("name_first");if(!current){if(critical)return fail("unknown_critical");continue;}
  if(seen&(1u<<current))return fail("duplicate_field");
  if(current<rank){if(critical)return fail("field_order");continue;}seen|=1u<<current;rank=current;
  if(t==7){if(!readName(v,k,out.name)||(type==5&&!k))return fail("name");name=true;}
  else if(type==5){uint64_t num=0;switch(t){case 0x21:if(k)return fail("prefix_length");out.canPrefix=true;break;case 0x12:if(k)return fail("fresh_length");out.mustFresh=true;break;case 10:if(k!=4)return fail("nonce_length");number(v,k,num);out.nonce=uint32_t(num);out.hasNonce=true;break;case 12:if(!number(v,k,out.lifetime))return fail("lifetime");break;case 0x22:if(k!=1)return fail("hop_length");out.hop=v[0];out.hasHop=true;break;}}
  else if(t==0x14){Reader meta{v,k};bool fresh=false;while(meta.p<k){uint64_t mt;const uint8_t* mv;size_t mk,ms;if(!meta.next(mt,mv,mk,ms))return fail("meta");if(mt==0x19){if(fresh||!number(mv,mk,out.freshness))return fail("freshness");fresh=true;}else if(mt<=31||(mt&1))return fail("unsupported_meta");}}
  else if(t==0x15){if(k>MAX_CONTENT)return fail("content_size");std::memcpy(out.content,v,k);out.contentLen=k;}
  else if(t==0x16){Reader sr{v,k};uint64_t st,num;const uint8_t* sv;size_t sk,ss;if(!sr.next(st,sv,sk,ss)||st!=0x1b||!number(sv,sk,num)||num!=0)return fail("signature_type");while(sr.p<k){if(!sr.next(st,sv,sk,ss)||st<=31||(st&1))return fail("signature_info");}sig=true;}
  else if(t==0x17){if(!sig||k!=32)return fail("signature_value");signature=v;signedLength=start;value=true;}
 }
 if(!name)return fail("missing_name");
 if(type==6){if(!sig||!value)return fail("missing_signature");uint8_t digest[32];sha256(b,signedLength,digest);unsigned diff=0;for(unsigned i=0;i<32;i++)diff|=digest[i]^signature[i];if(diff)return fail("digest_mismatch");}
 out.wire.put(bytes,len);return true;
}
}
