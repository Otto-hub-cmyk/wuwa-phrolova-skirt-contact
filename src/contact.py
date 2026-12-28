"""NumPy reference for the Suxian front panels, in metres.

The input is already skinned and decoded. Coordinates are lateral, forward, up.
Each side contains hip, high/middle/low thigh, knee, shin A, B, C. Side zero
is the positive-X side at rest. This module does no game I/O and stores no state.
For the actual signal checks and perspective transform see mod/Shaders.
"""
from functools import lru_cache
from pathlib import Path
import re

import numpy as np

SHADERS = Path(__file__).resolve().parents[1]/'mod/Shaders'


@lru_cache(maxsize=1)
def coefficients():
    """Read the production fit once. No stale copy of the 56 coefficients."""
    fields = (SHADERS/'Field6.hlsli').read_text('utf8')
    spatial = (SHADERS/'Contact7.hlsli').read_text('utf8')
    def vector(s):
        return np.array([float(v) for v in s.split(',')])
    vec = {k:vector(v) for k,v in re.findall(r'(\w+)=float[234]\(([^()]+)\);',fields)}
    ends = [vector(s) for s in re.findall(r'=end7\(.*?float3\(([^()]*)\)',spatial)]
    fit = [(float(r),vector(c)) for r,c in re.findall(
        r'segment7\(p,[^,]+,[^,]+,([\d.]+),gain\.[xy],float4\(([^()]+)\)',spatial)]
    if len(ends)!=4 or len(fit)!=14 or len(vec)!=11:
        raise ValueError('Unexpected format of Field6 or Contact7')
    return vec,np.array(ends).reshape(2,2,3),np.array([r for r,_ in fit]),np.stack([c for _,c in fit])


def smooth(a,b,x):
    t=np.clip((x-a)/(b-a),0,1)
    return t*t*(3-2*t)


def shoulder(a,b,x):
    t=np.clip((x-a)/(b-a),0,1)
    if t<.2:
        return 3.125*t*t
    if t>.8:
        return 1-3.125*(1-t)**2
    return (t-.1)*1.25


def controls(legs):
    field=coefficients()[0]
    s,t=field['SEL0'],field['SEL1']
    hip=legs[:,0]
    shin=legs[:,5:]-hip[:,None]
    delta=legs[:,4]-hip
    left,right=delta[:,1]
    reach=.69*delta[:,1]+shin[:,:,1]@[.155,.09,.065]
    reach+=np.clip((shin[:,:,0]@[.075,.07,.055])*[1,-1],-.03,.035)
    budget=.80*shoulder(*s[2:],reach[1])+.20*shoulder(*t[:2],right)
    budget*=shoulder(.106,.225,right)
    mix=shoulder(*s[:2],reach[0])
    lift=delta[0,2]
    swing=shin[0,:,0]@[.30,.45,.25]
    full=shoulder(*t[2:],left-right)*shoulder(.022,.290,reach[0])
    full*=.58+.42*shoulder(-.36,.026,lift)
    full*=1-smooth(-.168,-.079,right)
    full*=1-smooth(.010,.055,swing)*(1-smooth(-.101,.013,lift))
    full*=.50+.50*smooth(-.232,.025,lift)
    return np.clip([mix*budget,(1-mix)*budget,full],0,1)


def base(points,legs):
    field=coefficients()[0]
    d=np.zeros_like(points,dtype=float)
    for i,value in enumerate(controls(legs)):
        v=field[f'D{i}']
        start,ramp=field[f'C{i}']
        weight=smooth(start,start+ramp,points@field[f'N{i}'])
        d+=value*weight[:,None]*v[3]*v[:3]
    return points+d


def segments(legs):
    """The computed kneecap and ankle are virtual points, not extra game bones."""
    _,ends,_,_=coefficients()
    chains=[]
    for side,l in enumerate(legs):
        hip,upper,mid,low,k,a,b,c=l
        A,B=a-k,c-k
        cap,ankle=k+ends[side]@np.array([A,B,-np.cross(A,B)])
        chains.append([upper,mid,low,cap,a,b,c,ankle])
    return np.asarray(chains)


def basis(p,legs):
    """Return spatial weights and radial coordinates for the 14 subsegments."""
    front=legs[:,4,1]-legs[:,0,1]
    xdiff=legs[0,4,0]-legs[1,4,0]
    both=smooth(-.049,.158,front[1])*smooth(-.196,.072,front[0])
    order=smooth(.021,.144,xdiff)*(.60+.40*both)
    both*=smooth(.029,.158,front[1])
    top=-.042+.170*both
    belt=order*(1-smooth(top-(.148+.043*both),top,p[:,2]))*smooth(-.134,.077,p[:,1])
    chain=segments(legs)
    start=chain[:,:-1].reshape(14,3)
    end=chain[:,1:].reshape(14,3)
    diff=p[:,None]-.5*(start+end)
    width=coefficients()[2]
    gain=np.repeat(smooth(.111,.275,front),7)
    value=np.maximum(0,1-np.sum(diff**2,axis=2)/width**2)**2*gain*np.linalg.norm(end-start,axis=1)/width
    norm=belt/np.sqrt(1+.35*value.sum(axis=1)**2)
    return norm[:,None]*value, diff/.060


def contact(p,legs,pad=True):
    """H7 pass on the H6 output. The optional 2 mm bias is a clearance, not a shell."""
    left,right=legs[:,4,1]-legs[:,0,1]
    if max(left,right)<=.111:
        return p.copy()
    B,radial=basis(p,legs)
    coeff=coefficients()[3]
    delta=.001*np.sum(B[:,:,None]*(coeff[None,:,:3]+radial*coeff[None,:,3:]),axis=1)
    delta*=1-smooth(.069,.205,p[:,1:2]-max(legs[:,4,1]))
    out=p+delta/np.maximum(1,np.linalg.norm(delta,axis=1,keepdims=True)/.034)
    if pad:
        amp=smooth(.111,.275,max(left,right))*smooth(.062,.155,right)
        amp*=smooth(-.086,.159,left)*smooth(.02,.14,legs[0,4,0]-legs[1,4,0])
        w=smooth(-.124,.154,out[:,1])*(1-smooth(-.085,.131,out[:,2]))*smooth(-.433,-.148,out[:,2])
        out[:,:2]+=.002*amp*w[:,None]*out[:,:2]/np.sqrt(.110**2+(out[:,:2]**2).sum(1,keepdims=True))
    return out


def deform(points,legs,stage=9,pad=True):
    """Process corresponding vertices of the main panel and flounce.

    Both layers evaluate the same continuous function. The static rear panel,
    hidden helpers, and unrelated pieces do not enter this function.
    """
    points=np.asarray(points,dtype=float)
    legs=np.asarray(legs,dtype=float)
    if stage not in (0,8,9) or legs.shape!=(2,8,3) or points.ndim!=2 or points.shape[1]!=3:
        raise ValueError('Expected N by 3 points, 2 by 8 by 3 decoded pose, stage 0/8/9')
    if not np.isfinite(points).all():
        raise ValueError('Points must be finite')
    if stage==0 or not np.isfinite(legs[:,[0,4,5,6,7]]).all():
        return points.copy()
    p=base(points,legs)
    if stage==8 or not np.isfinite(legs).all():
        return p
    return contact(p,legs,pad=pad)
