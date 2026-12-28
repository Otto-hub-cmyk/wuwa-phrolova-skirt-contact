// H5, device build. Read-only position telemetry inside the local material.
float4 main(float4 p:SV_Position,float2 uv:TEXCOORD0,nointerpolation float3 led:TEXCOORD11,nointerpolation float2 cursor:TEXCOORD1):SV_Target0{
 float2 f=saturate(uv);
 float2 a=float2(frac(f.x*2.),f.y);
 bool first=f.x<.5;
 bool ok=(first?led.x:led.y)>.5;
 float tick=first?cursor.x:cursor.y;
 float3 ink=float3(.012,.017,.023);
 float3 hue=ok?float3(.032,.74,.34):float3(.94,.038,.010);
 float3 tint=ink;
 bool tile=abs(a.x-.5)<.46&&abs(a.y-.5)<.415;
 if(tile)tint=hue;
 if(tile&&abs(a.y-.49)<.096)tint=lerp(ink,hue,.22);
 if(ok&&abs(a.x-(.12+.76*tick))<.043&&abs(a.y-.5)<.33)tint=float3(1.,.98,.93);
 if(!ok&&abs(abs((a.x-.5)*1.25)-abs(a.y-.5))<.055&&abs(a.y-.5)<.30)tint=float3(1.,.88,.74);
 if(led.z<.5&&abs(f.x-.5)<.032)tint=float3(1.,.58,.035);
 return float4(tint,1.);
}
