"""Exact 3D line intervals for a union of linearly tapered capsules.
A convex hull of endpoint spheres is a pair of caps and a cone. For each point on the ray
minimise squared separation minus squared radius over the centreline. Never jump across a gap."""
import math
import numpy as np
def near7(x,y,z,s,margin):
 u=x-s[0];v=y-s[1];w=z-s[2]
 r=s[7]+margin;dr=s[8]
 g=1./s[6]-dr*dr
 t=min(1.,max(0.,(u*s[3]+v*s[4]+w*s[5]+r*dr)/g))
 dx=u-t*s[3];dy=v-t*s[4];dz=w-t*s[5]
 return math.sqrt(dx*dx+dy*dy+dz*dz)-r-t*dr,dx,dy,dz
def interval7(x,y,z,a,b,c,s,pad):
 # The line direction must have unit length. Include both roots when the sphere is tangent.
 u=x-s[0];v=y-s[1];w=z-s[2]
 r=s[7]+pad;dr=s[8]
 g=1./s[6]-dr*dr
 k=u*s[3]+v*s[4]+w*s[5]+r*dr
 h=a*s[3]+b*s[4]+c*s[5]
 d=a*u+b*v+c*w
 e=u*u+v*v+w*w-r*r
 low=1.e5;high=-1.e5
 for j in range(2):
  m=d-j*h;v0=e+j*(g-2.*k)
  delta=m*m-v0
  if delta>=0.:
   q=math.sqrt(delta)
   low=min(low,-m-q);high=max(high,-m+q)
 # Interior roots require projected coordinates in [0,1].
 A=1.-h*h/g;B=d-k*h/g;C=e-k*k/g;D=B*B-A*C
 if D>=0.:
  jump=-B-math.copysign(math.sqrt(D),B)
  for j in range(2):
   if j==0:
    if abs(A)<1.e-13:continue
    p=jump/A
   else:
    if abs(jump)<1.e-16:continue
    p=C/jump
   along=k+h*p
   if along>=-1.e-10 and along<=g+1.e-10:
    low=min(low,p);high=max(high,p)
 return low,high
def exit7(x,y,z,a,b,c,tubes,pad,temp):
 n=0;front=0.;naive=0.
 for s in range(2):
  for l in range(7):
   low,high=interval7(x,y,z,a,b,c,tubes[s,l],pad)
   if low>high or high<=0.:continue
   if low<0.:front=max(front,high)
   temp[n,0]=low;temp[n,1]=high;n+=1
 naive=front
 if not front:return 0.,0.
 for _ in range(n):
  last=front
  for j in range(n):
   if temp[j,0]<=front+1.e-9:front=max(front,temp[j,1])
  if front==last:break
 return front,naive
