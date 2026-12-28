"""Optional independent SciPy check for the analytic experiment."""
from pathlib import Path
import sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.capsules import interval7, exit7

def check():
 from scipy.optimize import minimize_scalar
 rng=np.random.default_rng(7825);r=[]
 for j in range(1050):
  w=rng.normal(size=3);w/=np.linalg.norm(w);w*=rng.uniform(.05,.23)
  radii=rng.uniform(.018,.068,2)
  if abs(np.diff(radii)[0])>.8*np.linalg.norm(w):continue
  t=np.r_[np.zeros(3),w,1/(w@w),radii[0],radii[1]-radii[0]]
  p=rng.normal(size=3)*.045+w*rng.random()
  d=rng.normal(size=3);d/=np.linalg.norm(d)
  if j%15==0:d=w/np.linalg.norm(w)
  if j%17==0:t[8]=0.
  a,b=interval7(*p,*d,t,.0)
  def sep(x):
   def cost(u):
    v=(p+x*d-w*u)
    return v@v-(t[7]+u*t[8])**2
   res=minimize_scalar(cost,bounds=(0.,1.),method='bounded',options={'xatol':1.e-11})
   return min(res.fun,cost(0),cost(1))
  if a<=b:
   assert max(abs(sep(a)),abs(sep(b)))<1.e-8 and sep(.5*(a+b))<=1.e-9
   assert sep(a-.0001)>-1.e-10 and sep(b+.0001)>-1.e-10
  else:
   # Independent projection perpendicular to the line.
   def projection(u):
    h=p-w*u;h-=d*(d@h)
    return h@h-(t[7]+u*t[8])**2
   assert minimize_scalar(projection,bounds=(0.,1.),method='bounded').fun>=-1.e-9
  r.append(a<=b)
 tests=[]
 for blocks,end in [([(-20,40),(25,75)],75),([(-20,40),(41,75)],40),([(12,70),(50,90)],0),([(34,58),(16,37),(-12,21)],58),([(-20,40),(40,75)],75),([(-20,40),(40.001,75)],40)]:
  T=np.zeros((2,7,9));T[:,:,0]=4.;T[:,:,4]=.1;T[:,:,6]=100.;T[:,:,7]=.005
  for i,(a,b) in enumerate(blocks):T[i%2,i//2,[0,1,7]]=[.0005*(a+b),-.05,.0005*(b-a)]
  ans,naive=exit7(0.,0.,0.,1.,0.,0.,T,.0,np.zeros((14,2)))
  assert abs(ans*1e3-end)<.00001,(ans,end)
  tests.append(dict(expected=end,got=round(ans*1000,7),naive=round(naive*1000,7)))
 print("Reference lines",len(r),"hits",sum(r),"union tests",len(tests))
 return len(r),sum(r),tests

if __name__=="__main__":
 check()
