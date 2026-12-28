// White concert gown - H7, dual thigh and shin support. Local build, 2026-12-28.
// Two hidden triangles provide three points each. Packed into free rows at 5/8 and 6/8.
// Each set comes from a single thigh. The reader requires both rows and plausible geometry.
struct Corner {float4 p:SV_Position;float2 uv:TEXCOORD0;float3 n:TEXCOORD11;};
struct Data7 {float4 p:SV_Position;nointerpolation float3 code:TEXCOORD0;};
[maxvertexcount(112)]
void main(triangle Corner input7[3],inout TriangleStream<Data7> dst){
 float3 a=0.,b=0.,c=0.;uint side=3u,mask=0u;
 [unroll]for(uint i=0u;i<3u;i++){
  float4 p=input7[i].p;float2 uv=input7[i].uv;
  if(any((asuint(p)&0x7f800000u)==0x7f800000u)||p.w<=.0001||any((asuint(uv)&0x7f800000u)==0x7f800000u))return;
  float label=uv.x*8.;
  if(label<1.||label>6.||label!=round(label))return;
  uint u=(uint)label-1u,lr=u&1u,k=u>>1;
  if(i!=0u&&lr!=side)return;
  if(uv.y!=(k==1u?.25:.75))return;
  side=lr;mask|=(1u<<k);
  if(k==0u)a=p.xyw;
  if(k==1u)b=p.xyw;
  if(k==2u)c=p.xyw;
 }
 if(mask!=7u||side>1u)return;
 float3 v=b-a,q=c-a;
 [loop]for(uint j=0u;j<28u;j++){
  Data7 o;
  if(j==27u)o.code=float3(.2,.4+.2*side,.8);
  else{
   uint n=j/3u,i=n%3u;
   uint raw=asuint(n<3u?a[i]:(n<6u?v[i]:q[i]));
   uint z=raw>>(12u*(j%3u));
   o.code=float3(z&15u,(z>>4)&15u,(z>>8)&15u)/15.;
  }
  float2 centre=float2((j+.5)*.0625-1.,1.-(5u+side)*.25);
  [unroll]for(uint m=0u;m<4u;m++){
   float2 f=float2((m&1u)?1.:-1.,(m&2u)?1.:-1.);
   o.p=float4(centre+f*float2(.020,.032),.5,1.);
   dst.Append(o);
  }
  dst.RestartStrip();
 }
}
