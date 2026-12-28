// H7 sensors. Input: conserved H5/H6 hip coordinates. Missing or implausible rows
// disable the extra field as a pair. A missing H7 row must never be decoded as (0,0,0).
struct Thigh7 { float3 high; float3 mid; float3 low; };
bool read7(uint side,uint w,uint h,JointPose basis,float4 origin,float3 pivot,H5Leg shin,out Thigh7 leg){
 leg=(Thigh7)0;
 if(w<64u||h<64u)return false;
 uint py=h*(5u+side)/8u;
 float4 tag=Signals.Load(int3(w*55u/64u,py,0));
 if(!all(isfinite(tag))||tag.a<.99||any(abs(tag.rgb-float3(.2,.4+.2*side,.8))>.014))return false;
 float3 a=0.,v=0.,q=0.;
 bool valid=true;
 [loop]for(uint n=0u;n<9u;n++){
  uint bits=0u;
  [unroll]for(uint k=0u;k<3u;k++){
   uint px=w*(1u+2u*(3u*n+k))/64u;
   float4 p=Signals.Load(int3(px,py,0));
   float3 real=saturate(p.rgb)*15.;
   uint3 vals=(uint3)round(real);
   valid=valid&&all(isfinite(p))&&all(abs(real-float3(vals))<.18)&&p.a>.99;
   uint part=vals.x|(vals.y<<4)|(vals.z<<8);
   valid=valid&&(k<2u||part<256u);
   bits|=part<<(12u*k);
  }
  float f=asfloat(bits);valid=valid&&isfinite(f);
  if(n==0u)a.x=f;
  if(n==1u)a.y=f;
  if(n==2u)a.z=f;
  if(n==3u)v.x=f;
  if(n==4u)v.y=f;
  if(n==5u)v.z=f;
  if(n==6u)q.x=f;
  if(n==7u)q.y=f;
  if(n==8u)q.z=f;
 }
 if(!valid||a.z<=.0001)return false;
 leg.high=mul(basis.toBody,a-origin.xyw);
 leg.mid=leg.high+mul(basis.toBody,v);
 leg.low=leg.high+mul(basis.toBody,q);
 float3 root=leg.high-pivot,one=leg.mid-leg.high,two=leg.low-leg.mid;
 float4 seg=float4(length(root),length(one),length(two),length(shin.knee-leg.low));
 return all(isfinite(seg))&&all(seg>float4(.075,.075,.059,.018))&&
    all(seg<float4(.165,.151,.131,.125))&&dot(one,two)>.92*seg.y*seg.z&&
    dot(root,one)>.87*seg.x*seg.y&&dot(shin.knee-leg.low,two)>.48*seg.w*seg.z;
}
