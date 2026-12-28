// H7. C2/C1 compact support per segment. Fitted once to the skinned dress in body space.
// The same point has the same displacement in each participating layer. No camera or frame IDs.
static const float START7=0.111;
float low7(float high,float low,float v){return 1.-smoothstep(low,high,v);}
float3 end7(float3 k,float3 a,float3 c,float3 q){float3 A=a-k,B=c-k;return k+q.x*A+q.y*B-q.z*cross(A,B);}
void segment7(float3 v,float3 a,float3 b,float width,float gain,float4 fit,inout float4 result){
 float3 diff=v-.5*(a+b);float r=saturate(1.-dot(diff,diff)/(width*width));
 float influence=r*r*gain*length(b-a)/width;
 result+=float4(fit.xyz+diff*(fit.w/.060),1.)*influence;
}
float3 adjust7(float3 p,float2 front,H5Leg l,H5Leg r,Thigh7 ul,Thigh7 ur){
 float bothUp=smoothstep(-.049,.158,front.y)*smoothstep(-.196,.072,front.x);
 float order7=smoothstep(.021,.144,l.knee.x-r.knee.x)*(.60+.40*bothUp);
 bothUp*=smoothstep(.029,.158,front.y);
 float height7=lerp(-.042,0.128,bothUp);
 float lift=order7*low7(height7,height7-lerp(.148,0.191,bothUp),p.z);
 float belt=lift*smoothstep(-0.134,0.077,p.y);
 if(belt<=0.)return float3(0.,0.,0.);
 float2 gain=smoothstep(START7,0.275,front);float4 accum=0.;
 float3 kneel=end7(l.knee,l.a,l.c,float3(-0.2874130519,0.1124871398,0.2031581982));
 float3 anklel=end7(l.knee,l.a,l.c,float3(-0.3807491427,1.37035738,-0.4585489066));
 segment7(p,ul.high,ul.mid,0.31275,gain.x,float4(9.885238953,8.494612706,8.15405174,4.588988538),accum);
 segment7(p,ul.mid,ul.low,0.299,gain.x,float4(-15.05572508,1.875489392,6.994089937,-0.476),accum);
 segment7(p,ul.low,kneel,0.289,gain.x,float4(26.80807253,-1.001962863,13.99363123,4.556424423),accum);
 segment7(p,kneel,l.a,0.288,gain.x,float4(19.93984499,-0.4223763157,1.596528894,-0.476),accum);
 segment7(p,l.a,l.b,0.287,gain.x,float4(10.28174808,-1.302415012,-10.08778219,0.9841100951),accum);
 segment7(p,l.b,l.c,0.28,gain.x,float4(2.535771146,-13.82035979,-3.364590058,-0.476),accum);
 segment7(p,l.c,anklel,0.274,gain.x,float4(36.44873852,1.64661534,3.786074048,7.48),accum);
 float3 kneer=end7(r.knee,r.a,r.c,float3(-0.3669945731,0.1390054894,-0.09696732694));
 float3 ankler=end7(r.knee,r.a,r.c,float3(-0.3840892122,1.373282283,0.4729321534));
 segment7(p,ur.high,ur.mid,0.31275,gain.y,float4(-6.372352033,12.69850839,11.61666148,-0.4289381934),accum);
 segment7(p,ur.mid,ur.low,0.299,gain.y,float4(-6.081507391,11.83333626,11.35244745,0.6875328095),accum);
 segment7(p,ur.low,kneer,0.289,gain.y,float4(-0.9925371619,8.698788725,9.888737907,3.530053235),accum);
 segment7(p,kneer,r.a,0.288,gain.y,float4(2.678607671,4.52458624,11.3233988,-0.476),accum);
 segment7(p,r.a,r.b,0.287,gain.y,float4(2.220683893,18.13177322,8.216071003,5.850331747),accum);
 segment7(p,r.b,r.c,0.28,gain.y,float4(7.608290911,19.5206409,6.356739356,1.506776293),accum);
 segment7(p,r.c,ankler,0.274,gain.y,float4(16.92413316,18.27832806,1.729768955,3.31417824),accum);
 return accum.xyz*(.001*belt*rsqrt(1.+0.35*accum.w*accum.w));
}
