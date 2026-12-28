// Synthetic cross-format signal route. RGB uses 4-bit levels so that an sRGB round trip
// does not silently change the transported value. A wrong colour space rejects a row.
struct Corner{float4 pos:SV_Position; float2 uv:TEXCOORD0; float3 n:TEXCOORD11;};
struct Marker{float4 pos:SV_Position;nointerpolation float3 code:TEXCOORD0;};
[maxvertexcount(128)]
void main(triangle Corner inputTri[3],inout TriangleStream<Marker> sender) {
 float4 a=0.,b=0.;float endZ=0.;float nz=0.,label=-1.;
 [unroll]for(uint i=0;i<3;i++){
   float x=inputTri[i].uv.x;
   if(!all(isfinite(inputTri[i].uv)))return;
   float2 t=inputTri[i].uv;
   if(x<.075){if(any(t!=float2(0.,1.)))return;}
   else if(x>.9){if(any(t!=float2(1.,1.)))return;}
   else if(t.y!=0.)return;
   if(x<.075){a=inputTri[i].pos;nz=inputTri[i].n.z;}
   else if(x>.9){b=inputTri[i].pos;endZ=inputTri[i].n.z;}
   else label=x;
 }
 if(min(a.w,b.w)<=.0001||label<.12||label>.81)return;
 uint source=(uint)round((label-.15)*8.);
 if(source>5)return;
 if(source==3||source==4){
   nz=isfinite(endZ)&&abs(endZ)<=1.025 ? -endZ : -2.;
 }
 if(label!=(source==0?.1500244140625:.14990234375+.125*source))return;
 [loop]for(uint part=0;part<2;part++){
   if(part==1&&source!=0&&source!=3)continue;
   uint row=part==0?source:(source==0?6:7);
   float4 value=part==0?b-a:a;
   [loop]for(uint j=0;j<16;j++){
     Marker marker;
     if(j==15)marker.code=float3(.4,(row+.5)/8.,.8);
     else {
       uint index=j/3;
       uint bits=asuint(index<4?value[min(index,3u)]:nz);
       uint v=bits>>((j%3)*12);
       marker.code=float3(v&15u,(v>>4)&15u,(v>>8)&15u)/15.;
     }
     float2 centre=float2((j+.5)*.125-1.,1.-(row+.5)*.25);
     [unroll]for(uint k=0;k<4;k++){
        float2 unit0=float2((k&1u)?1.:-1.,(k&2u)?1.:-1.);
        marker.pos=float4(centre+unit0*.033,.5,1.);
        sender.Append(marker);
     }
     sender.RestartStrip();
   }
 }
}
