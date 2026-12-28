// Expects PearlPose.hlsli first; the original H4 reader is shared, never redefined.
bool h5line(uint row,uint w,uint h,out float4 data,out float extra){
 data=0.;extra=0.;
 if(row>=4u||min(w,h)<64u)return false;
 uint y=h*(row+1u)/8u;
 float4 tag=Signals.Load(int3(w*31u/32u,y,0));
 if(!all(isfinite(tag))||tag.a<.99||any(abs(tag.rgb-float3(.8,(row+1.)*.15625,.4))>.014))return false;
 bool valid=true;
 [loop]for(uint n=0u;n<5u;n++){
  uint bits=0u;
  [unroll]for(uint k=0u;k<3u;k++){
   uint x=w*(1u+2u*(3u*n+k))/32u;
   float4 p=Signals.Load(int3(x,y,0));
   float3 real=saturate(p.rgb)*15.;
   uint3 val=(uint3)round(real);
   valid=valid&&all(isfinite(p))&&all(abs(real-float3(val))<.18)&&p.a>.99;
   uint packed=val.x|(val.y<<4)|(val.z<<8);
   valid=valid&&(k<2u||packed<256u);
   bits|=packed<<(12u*k);
  }
  float f=asfloat(bits);
  if(n==0u)data.x=f;
  if(n==1u)data.y=f;
  if(n==2u)data.z=f;
  if(n==3u)data.w=f;
  if(n==4u)extra=f;
 }
 return valid&&all(isfinite(data))&&isfinite(extra);
}
struct H5Leg {float3 a;float3 b;float3 c;float3 knee;};
bool h5read(uint side,uint w,uint h,JointPose basis,float4 origin,float4 leftHip,float4 across,out H5Leg leg){
 leg=(H5Leg)0;
 float4 u,v,K;float dy,code,f;
 bool ok=h5line(2u*side,w,h,u,dy);
 ok=h5line(2u*side+1u,w,h,v,code)&&ok;
 ok=signalRead(3u+side,w,h,K,f)&&ok;
 if(!ok||code!=(side==0u?5.25:5.75)||u.z<.001)return false;
 float3 knee=(leftHip.xyw-origin.xyw)-float(side)*across.xyw+K.xyw;
 leg.knee=mul(basis.toBody,knee);
 leg.a=mul(basis.toBody,u.xyz-origin.xyw);
 leg.b=leg.a+mul(basis.toBody,float3(u.w,dy,v.x));
 leg.c=leg.a+mul(basis.toBody,v.yzw);
 float3 d=leg.b-leg.a,e=leg.c-leg.b;
 float3 size=float3(length(leg.a-leg.knee),length(d),length(e));
 float3 axis=leg.c-leg.a;
 float3 relative=leg.a-leg.knee;
 // The two segments are fixed to the same bone; reject bad lengths and wrong-side points.
 return all(isfinite(size))&&all(isfinite(leg.knee))&&
    all(size>float3(.072,.054,.102))&&all(size<float3(.133,.090,.164))&&
    dot(d,e)>.95*size.y*size.z&&dot(relative,axis)>.76*size.x*length(axis);
}
