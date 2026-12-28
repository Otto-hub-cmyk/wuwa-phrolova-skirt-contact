Texture2D<float4> Signals:register(t118);
bool signalRead(uint row,uint w,uint h,out float4 v,out float nz){
 v=0.;nz=0.;
 int py=(int)(h*(1+2*row)/16);
 float4 magic=Signals.Load(int3(w*31/32,py,0));
 if(magic.a<.99||any(abs(magic.rgb-float3(.4,(row+.5)/8.,.8))>.014))return false;
 bool ok=true;
 [loop]for(uint i=0;i<5;i++){
   uint bits=0;
   [unroll]for(uint j=0;j<3;j++){
       uint index=i*3+j;
       float4 q=Signals.Load(int3(w*(1+2*index)/32,py,0));
       float3 real=saturate(q.rgb)*15.;
       uint3 u=(uint3)round(real);
       ok=ok&&all(abs(real-float3(u))<.18)&&q.a>.99;
       uint packed=u.x|(u.y<<4)|(u.z<<8);
       bits|=packed<<(12*j);
   }
   float value=asfloat(bits);
   if(i==0)v.x=value;
   if(i==1)v.y=value;
   if(i==2)v.z=value;
   if(i==3)v.w=value;
   if(i==4)nz=value;
 }
 return ok&&all(isfinite(v))&&isfinite(nz);
}

struct JointPose {
  float3x3 toBody; float4 X; float4 Y; float4 Z;
  float rHeight; float rSide;
};
bool planeSupport(out float4 delta,out float gain,out bool left,out float4 origin,out float3 axis,out float3 signal,out float med,out float2 calf,out float raise,out JointPose cache){
 cache=(JointPose)0;
 raise=0.;
 calf=-2.;
 med=0.;
 signal=0.;
 origin=0.;axis=0.;
 delta=0.;gain=0.;left=true;
 uint w,h;Signals.GetDimensions(w,h);
 if(w<64||h<64)return false;
 float4 X,Y,Z,K0,K1,H;
 float nz,nx,ny,dummy;
 bool good=signalRead(0,w,h,X,nz);
 good=signalRead(1,w,h,Y,nx)&&good;
 good=signalRead(2,w,h,Z,ny)&&good;
 good=signalRead(3,w,h,K0,calf.x)&&good;
 good=signalRead(4,w,h,K1,calf.y)&&good;
 good=signalRead(5,w,h,H,dummy)&&good;
 float4 anchor;good=signalRead(6,w,h,anchor,dummy)&&good;
 float4 leftHip;good=signalRead(7,w,h,leftHip,dummy)&&good;
 if(!good)return false;
 origin=anchor+Y*(.0366/.18)+Z*(.0085/.18);
 float3 a=X.xyw,b=Y.xyw,c=Z.xyw;
 float3 ra=cross(b,c),rb=cross(c,a),rc=cross(a,b);
 float det=dot(a,ra);
 if(abs(det)<1.e-6*max(length(a)*length(b)*length(c),1.e-9))return false;
 float3 up=float3(nx,ny,nz);
 if(abs(dot(up,up)-1.)>.10)return false;
 up=normalize(up);
 float3x3 toLocal=(float3x3(ra,rb,rc))*(.18/det);
 float3 across=mul(toLocal,H.xyw);
 across-=up*dot(up,across);
 if(length(across)<.035||length(across)>.5)return false;
 across=normalize(across);
 float3 front=normalize(cross(up,across));
 cache.toBody=mul(float3x3(across,front,up),toLocal);
 cache.X=(X*across.x+Y*across.y+Z*across.z)/.18;
 cache.Y=(X*front.x+Y*front.y+Z*front.z)/.18;
 cache.Z=(X*up.x+Y*up.y+Z*up.z)/.18;
 cache.rSide=-dot(mul(toLocal,K1.xyw-.5*H.xyw),across);
 cache.rHeight=dot(mul(toLocal,K1.xyw),up);
 float l=dot(mul(toLocal,K0.xyw),front);
 float r=dot(mul(toLocal,K1.xyw),front);
 if(!isfinite(l)||!isfinite(r)||max(abs(l),abs(r))>.66)return false;
 left=l>=r;
 raise=dot(mul(toLocal,left?K0.xyw:K1.xyw),up);
 if(!isfinite(raise)||abs(raise)>.65)return false;
 float3 offset=left?K0.xyw:K1.xyw-H.xyw;
 float3 rel=mul(toLocal,leftHip.xyw-origin.xyw+offset);
 signal=float3(l,r,abs(dot(rel,across)));
 med=abs(dot(mul(toLocal,left?K0.xyw+.5*H.xyw:K1.xyw-.5*H.xyw),across));
 gain=smoothstep(.173,.275,max(l,r))*smoothstep(.238,.322,abs(l-r));
 float3 localDir=normalize((left?-1.35:1.35)*across+front-.26*up);
 delta=(X*localDir.x+Y*localDir.y+Z*localDir.z)*(.026/.18);
 axis=mul(normalize(.75*front-.25*up),toLocal);
 return all(isfinite(delta));
}
