// Suxian. Emit the original position, primary UV and normal; use the game pixel stage.
#include "PearlPose.hlsli"
#include "ShinRead.hlsli"
#include "Field6.hlsli"
#include "ThighRead.hlsli"
// H6. Same body-space displacement function on both the main panel and its .002 overlayer.
// No lookup by primitive id, no use of input keys, no dependencies on slope or frame number.
struct Src6 {float4 p:SV_Position;float2 uv:TEXCOORD0;float3 n:TEXCOORD11;};
struct Out6 {float4 p:SV_Position;float2 uv:TEXCOORD0;float3 n:TEXCOORD11;};
float shoulder6(float lo,float hi,float x){
 float t=saturate((x-lo)/(hi-lo));
 if(t<.2)return 3.125*t*t;
 if(t>.8)return 1.-3.125*(1.-t)*(1.-t);
 return (t-.1)*1.25;
}
float reach6(H5Leg k,float3 hip,float side){
 float3 dy=float3(k.a.y,k.b.y,k.c.y)-hip.y;
 float3 dx=(float3(k.a.x,k.b.x,k.c.x)-hip.x)*side;
 return .69*(k.knee.y-hip.y)+dot(dy,float3(.155,.090,.065))+clamp(dot(dx,float3(.075,.070,.055)),-.030,.035);
}
float3 activate6(H5Leg l,H5Leg r,float3 a,float3 b){
 float fL=l.knee.y-a.y, fR=r.knee.y-b.y;
 float L=reach6(l,a,1.),R=reach6(r,b,-1.);
 float budget=saturate(.80*shoulder6(SEL0.z,SEL0.w,R)+.20*shoulder6(SEL1.x,SEL1.y,fR));
 budget*=shoulder6(START_R,.225,fR);
 float mix=shoulder6(SEL0.x,SEL0.y,L);
 float lift=l.knee.z-a.z;
 float full=shoulder6(SEL1.z,SEL1.w,fL-fR)*shoulder6(.022,.290,L);
 float swing=dot(float3(l.a.x,l.b.x,l.c.x)-a.x,float3(.30,.45,.25));
 full*=.58+.42*shoulder6(-.36,.026,lift);
 full*=1.-smoothstep(-.168,-.079,fR);
 full*=1.-smoothstep(.010,.055,swing)*(1.-smoothstep(-.101,.013,lift));
 full*=.50+.50*smoothstep(-.232,.025,lift);
 return float3(mix*budget,budget-mix*budget,full);
}
float3 sample6(float3 v,float3 normal,float4 dir,float edge,float ramp){
 return dir.xyz*(dir.w*smoothstep(edge,edge+ramp,dot(v,normal)));
}
float3 warp6(float3 x,float3 control){
 return control.x*sample6(x,N0,D0,C0.x,C0.y)
       +control.y*sample6(x,N1,D1,C1.x,C1.y)
       +control.z*sample6(x,N2,D2,C2.x,C2.y);
}
// Contact and recovery use the same H6 displacement on both layers. All distances in metres.
Texture1D<float4> Options7:register(t120);
bool stage7enabled(){
 uint size;Options7.GetDimensions(size);
 if(size<=200u)return false;
 return Options7.Load(int2(200,0)).x==9.;
}
#include "Contact7.hlsli"
[maxvertexcount(3)]
void main(triangle Src6 t[3],inout TriangleStream<Out6> dst){
 float4 offset,o,across,hip;
 float g,z,nz,k;bool side;float3 ax,signs;float2 calf;JointPose basis;
 bool base=planeSupport(offset,g,side,o,ax,signs,k,calf,z,basis);
 uint w,h;Signals.GetDimensions(w,h);
 float3 act=0.;bool good=false;
 H5Leg l=(H5Leg)0,r=(H5Leg)0;
 Thigh7 ul=(Thigh7)0,ur=(Thigh7)0;
 float2 forward=0.;
 if(base&&o.w>.5&&all(isfinite(o))&&min(w,h)>=64u){
  bool ready=signalRead(5u,w,h,across,nz);
  ready=signalRead(7u,w,h,hip,nz)&&ready;
  ready=h5read(0u,w,h,basis,o,hip,across,l)&&ready;
  ready=h5read(1u,w,h,basis,o,hip,across,r)&&ready;
  if(ready){
   float3 leftHip=mul(basis.toBody,hip.xyw-o.xyw);
   float3 rightHip=leftHip-mul(basis.toBody,across.xyw);
   float3 gains=activate6(l,r,leftHip,rightHip);
   if(all(isfinite(gains))&&all(gains>=-.001)&&all(gains<=1.001)){
    act=saturate(gains);
    forward=float2(l.knee.y-leftHip.y,r.knee.y-rightHip.y);
    if(stage7enabled()&&max(forward.x,forward.y)>START7){
     good=read7(0u,w,h,basis,o,leftHip,l,ul);
     good=read7(1u,w,h,basis,o,rightHip,r,ur)&&good;
    }
   }
  }
 }
 [unroll]for(uint u=0;u<3;u++){
  Out6 q;q.p=t[u].p;q.uv=t[u].uv;q.n=t[u].n;
  if(good||any(act>0.)){
   float3 v=mul(basis.toBody,t[u].p.xyw-o.xyw);
   float3 d=warp6(v,act);
   if(all(isfinite(v))&&all(isfinite(d))&&dot(d,d)<.0081){
    if(good){
     float3 shift=adjust7(v+d,forward,l,r,ul,ur);
     // Release the free hem when it is already well ahead of both knee centres.
     shift*=1.-smoothstep(.069,.205,v.y+d.y-max(l.knee.y,r.knee.y));
     if(all(isfinite(shift))){
      // Keep the current stage if a triangle ever receives a bad signal. Finite values are bounded uniformly.
      d+=shift*rsqrt(max(1.,dot(shift,shift)/(.034*.034)));
     }
    }
    if(good && Options7.Load(int2(200,0)).y>.5){
     float3 w=v+d;
     float strength=smoothstep(.111,.275,max(forward.x,forward.y));
     strength*=smoothstep(.062,.155,forward.y)*smoothstep(-.086,.159,forward.x)*smoothstep(.02,.14,l.knee.x-r.knee.x);
     float window=smoothstep(-.124,.154,w.y)*(1.-smoothstep(-.085,.131,w.z))*smoothstep(-.433,-.148,w.z);
     d.xy+=.002*strength*window*w.xy*rsqrt(dot(w.xy,w.xy)+.110*.110);
    }
    precise float4 covered=t[u].p+basis.X*d.x+basis.Y*d.y+basis.Z*d.z;
    q.p=covered;
   }
  }
  dst.Append(q);
 }
 dst.RestartStrip();
}
