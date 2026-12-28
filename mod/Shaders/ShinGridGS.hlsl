// H5, device build. Read-only position telemetry inside the local material.
// Draws into four empty lines halfway between H4's existing eight data lines.
// Two triangles on the existing calf bones. The old channels are never overwritten.
struct Corner {float4 p:SV_Position;float2 uv:TEXCOORD0;float3 n:TEXCOORD11;};
struct Marker {float4 p:SV_Position;nointerpolation float3 code:TEXCOORD0;};
[maxvertexcount(128)]
void main(triangle Corner t[3],inout TriangleStream<Marker> dst){
 float3 a=0.,b=0.,c=0.; uint side=3u,mask=0u;
 [unroll]for(uint i=0u;i<3u;i++){
  if(any((asuint(t[i].p)&0x7f800000u)==0x7f800000u)||t[i].p.w<=.0001||
     any((asuint(t[i].uv)&0x7f800000u)==0x7f800000u)) return;
  float label=t[i].uv.x*8.;
  if(label<1.||label>6.||label!=round(label))return;
  uint u=(uint)label-1u,lr=u&1u,k=u>>1;
  if(i!=0u&&lr!=side)return;
  if(t[i].uv.y!=(k==1u?.25:.75))return;
  side=lr;mask|=(1u<<k);
  if(k==0u)a=t[i].p.xyw;
  if(k==1u)b=t[i].p.xyw;
  if(k==2u)c=t[i].p.xyw;
 }
 if(mask!=7u||side>1u)return;
 float3 d=b-a;float3 e=c-a;
 [loop]for(uint part=0u;part<2u;part++){
  uint row=2u*side+part;
  float4 v=part==0u?float4(a,d.x):float4(d.z,e);
  float extra=part==0u?d.y:(side==0u?5.25:5.75);
  [loop]for(uint j=0u;j<16u;j++){
   Marker o;
   if(j==15u)o.code=float3(.8,(row+1.)*.15625,.4);
   else{
    uint k=j/3u;
    uint raw=asuint(k<4u?v[min(k,3u)]:extra);
    uint z=raw>>(12u*(j%3u));
    o.code=float3(z&15u,(z>>4)&15u,(z>>8)&15u)/15.;
   }
   float2 centre=float2((j+.5)*.125-1.,1.-(row+1.)*.25);
   [unroll]for(uint k=0u;k<4u;k++){
    float2 sign0=float2((k&1u)?1.:-1.,(k&2u)?1.:-1.);
    o.p=float4(centre+sign0*.033,.5,1.);dst.Append(o);
   }
   dst.RestartStrip();
  }
 }
}
