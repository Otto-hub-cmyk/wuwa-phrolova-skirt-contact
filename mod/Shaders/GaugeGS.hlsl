// White concert gown - H7, dual thigh and shin support. Local build, 2026-12-28.
// H5, device build. Read-only position telemetry inside the local material.
#include "PearlPose.hlsli"
#include "ShinRead.hlsli"
#include "ThighRead.hlsli"
Texture1D<float4> Options7:register(t120);
// Read-only panel. No garment vertices are sent through this program.
struct InCorner {float4 p:SV_Position;float2 uv:TEXCOORD0;float3 n:TEXCOORD11;};
struct OutCorner {float4 p:SV_Position;float2 uv:TEXCOORD0;nointerpolation float3 led:TEXCOORD11;nointerpolation float2 cursor:TEXCOORD1;};
[maxvertexcount(3)]
void main(triangle InCorner t[3],inout TriangleStream<OutCorner> dst){
 float4 pin=0.;
 [unroll]for(uint i=0;i<3;i++){
  if(all(t[i].uv==float2(0.,1.)))pin=t[i].p;
 }
 if(pin.w<=.001||!all(isfinite(pin)))return;
 float4 off,origin,across,hip;float3 axis,front;float amp,med,raise,nz;bool left;float2 calf;JointPose basis;
 bool base=planeSupport(off,amp,left,origin,axis,front,med,calf,raise,basis);
 uint w,h;Signals.GetDimensions(w,h);
 bool available=min(w,h)>=64u;
 if(available){
  base=signalRead(5u,w,h,across,nz)&&base;
  base=signalRead(7u,w,h,hip,nz)&&base;
 }else base=false;
 H5Leg l=(H5Leg)0,r=(H5Leg)0;
 bool one=false,two=false;
 float2 tick=.5;
 if(base&&origin.w>.5){
  one=h5read(0u,w,h,basis,origin,hip,across,l);
  two=h5read(1u,w,h,basis,origin,hip,across,r);
  uint size;Options7.GetDimensions(size);
  if(size>200u&&Options7.Load(int2(200,0)).x==9.){
   float3 hl=mul(basis.toBody,hip.xyw-origin.xyw),hr=hl-mul(basis.toBody,across.xyw);
   Thigh7 ul=(Thigh7)0,ur=(Thigh7)0;
   one=read7(0u,w,h,basis,origin,hl,l,ul)&&one;
   two=read7(1u,w,h,basis,origin,hr,r,ur)&&two;
   if(one)tick.x=saturate(.5+(ul.low.y-ul.high.y)*2.1);
   if(two)tick.y=saturate(.5+(ur.low.y-ur.high.y)*2.1);
  }else{
  if(one)tick.x=saturate(.5+(l.c.y-l.a.y)*2.3);
  if(two)tick.y=saturate(.5+(r.c.y-r.a.y)*2.3);
  }
 }
 float3 flags=float3(one?1.:0.,two?1.:0.,base?1.:0.);
 float4 a=pin;
 float ratio=available?clamp(float(h)/float(w),.35,1.8):.5625;
 float2 size=float2(.204*ratio,.080);
 float2 anchor=pin.xy/pin.w;
 if(base&&origin.w>.5)anchor=origin.xy/origin.w;
 float2 middle=clamp(anchor+float2(.49*ratio,.025),float2(-.96,-.92)+size*.5,float2(.96,.92)-size*.5);
 [unroll]for(uint j=0;j<3;j++){
  OutCorner q;q.p=a;
  q.p.xy=(middle+float2(1.,-1.)*(t[j].uv-.5)*size)*a.w;
  q.uv=t[j].uv;q.led=flags;q.cursor=tick;
  dst.Append(q);
 }
 dst.RestartStrip();
}
