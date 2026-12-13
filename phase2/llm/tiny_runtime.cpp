#include "tiny_runtime.h"
#include "model_data.h"
#include <cmath>
#include <cstring>
#include <cstdio>
namespace {
constexpr int D=64, H=172, L=5, HEADS=8, KV=32, HD=8, CTX=64, VOCAB=512;
struct Workspace {
 float keys[L][CTX][KV], values[L][CTX][KV];
 float x[D],xb[D],q[D],k[KV],v[KV],attout[D],tmp[D],h1[H],h3[H],logits[VOCAB],att[CTX];
};
static Workspace s;
void matvec(float* out,const QMatrix& w,const float* in){
 for(int r=0;r<w.rows;r++){float sum=0;for(int c=0;c<w.cols;c++)sum+=w.data[r*w.cols+c]*in[c];out[r]=sum*w.scale[r];}
}
void norm(float* out,const float* in,const float* w){
 float sum=0;for(int i=0;i<D;i++)sum+=in[i]*in[i];float scale=1.0f/std::sqrt(sum/D+1e-5f);
 for(int i=0;i<D;i++)out[i]=in[i]*scale*w[i];
}
void rope(float* x,int count,int pos){
 for(int h=0;h<count/HD;h++)for(int j=0;j<HD;j+=2){
  float angle=pos/std::pow(10000.0f,float(j)/HD),c=std::cos(angle),sn=std::sin(angle);
  int i=h*HD+j;float a=x[i],b=x[i+1];x[i]=a*c-b*sn;x[i+1]=a*sn+b*c;
 }
}
int forward(int token,int pos){
 for(int i=0;i<D;i++)s.x[i]=tok_embeddings_weight.data[token*D+i]*tok_embeddings_weight.scale[token];
 for(int l=0;l<L;l++){
  const auto& w=layer_weights[l];norm(s.xb,s.x,w.attnorm);
  matvec(s.q,w.wq,s.xb);matvec(s.k,w.wk,s.xb);matvec(s.v,w.wv,s.xb);rope(s.q,D,pos);rope(s.k,KV,pos);
  std::memcpy(s.keys[l][pos],s.k,sizeof(s.k));std::memcpy(s.values[l][pos],s.v,sizeof(s.v));
  for(int h=0;h<HEADS;h++){
   int kh=h/2;float peak=-1e30f;
   for(int t=0;t<=pos;t++){float a=0;for(int j=0;j<HD;j++)a+=s.q[h*HD+j]*s.keys[l][t][kh*HD+j];s.att[t]=a/std::sqrt(float(HD));if(s.att[t]>peak)peak=s.att[t];}
   float den=0;for(int t=0;t<=pos;t++){s.att[t]=std::exp(s.att[t]-peak);den+=s.att[t];}
   for(int j=0;j<HD;j++){float a=0;for(int t=0;t<=pos;t++)a+=s.att[t]/den*s.values[l][t][kh*HD+j];s.attout[h*HD+j]=a;}
  }
  matvec(s.tmp,w.wo,s.attout);for(int i=0;i<D;i++)s.x[i]+=s.tmp[i];norm(s.xb,s.x,w.ffnnorm);
  matvec(s.h1,w.w1,s.xb);matvec(s.h3,w.w3,s.xb);
  for(int i=0;i<H;i++)s.h1[i]=(s.h1[i]/(1+std::exp(-s.h1[i])))*s.h3[i];
  matvec(s.tmp,w.w2,s.h1);for(int i=0;i<D;i++)s.x[i]+=s.tmp[i];
 }
 norm(s.xb,s.x,norm_weight);matvec(s.logits,tok_embeddings_weight,s.xb);
 int best=0;for(int i=1;i<VOCAB;i++)if(s.logits[i]>s.logits[best])best=i;return best;
}
}
unsigned runtimeWorkspaceBytes(){return sizeof(s);}
int inferRoute(const char* prompt){
 if(!prompt || std::strlen(prompt)!=37 || prompt[36]!='=')return -1;
 int tokens[64]={TOKEN_BOS,TOKEN_SPACE};int count=2;
 for(int j=0;j<36;j++){if(prompt[j]<'0'||prompt[j]>'9')return -1;tokens[count++]=digit_tokens[prompt[j]-'0'];}
 tokens[count++]=64;int pos=0,token=0;
 for(int j=0;j<count;j++)token=forward(tokens[j],pos++);
 int decision=-1;bool valid=true;
 for(int step=0;step<6 && pos<CTX;step++){
  if(token==TOKEN_EOS)return valid?decision:-1;
  if(step==0 && token==TOKEN_SPACE){}
  else {int d=-1;for(int k=0;k<6;k++)if(token==digit_tokens[k])d=k;if(d<0||decision!=-1)valid=false;else decision=d;}
  token=forward(token,pos++);
 }
 return -1;
}