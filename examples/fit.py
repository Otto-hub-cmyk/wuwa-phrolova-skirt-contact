"""Small, data-free example of the 56-variable H7 fitting method.

Uses a synthetic panel, made-up contact normals and a fixed body-space pose.
For an actual garment, replace the examples with contact arcs from your own
skinned meshes, stack more poses and screen every triangle after the fit.
The shipped coefficients are in Contact7.hlsli. This does not modify them.
"""
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import minimize
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from examples.stride import grid,pose
from src.contact import base,basis


def design(points,legs):
    """Matrix before free-edge taper and displacement cap, 3 rows per vertex."""
    w,r=basis(points,legs)
    a=np.zeros((len(points),3,14,4))
    a[:,:,:,:3]=np.eye(3)[None,:,None,:]*w[:,None,:,None]
    a[:,:,:,3]=(w[:,:,None]*r).transpose(0,2,1)
    return a.reshape(-1,3,56)


def orientation(before,after,H):
    """Linearized signed double area, divided by the original double area.

    H maps millimetres of coefficients to millimetres of motion. Mesh positions
    are metres. Conservative bounds here still require a full nonlinear check.
    """
    v=before[:,1:]-before[:,:1]
    n=np.cross(v[:,0],v[:,1])
    size=np.linalg.norm(n,axis=1)
    if np.any(size<1e-14):
        raise ValueError('Degenerate rest triangles')
    n/=size[:,None]
    a,b=(after[:,1:]-after[:,:1]).transpose(1,0,2)
    z=(np.cross(a,b)*n).sum(1)/size
    G=(np.cross(b,n)[:,:,None]*(H[:,1]-H[:,0])+np.cross(n,a)[:,:,None]*(H[:,2]-H[:,0])).sum(1)
    return .001*G/size[:,None],z


def normal_equations(A,obs,cloth,arc_length,frame,side,region):
    """Contact points with unit body/cloth normals, arc-length weights and leg IDs."""
    w=np.maximum(.07,(obs*cloth).sum(1)+.22)*arc_length
    w*=np.where(region==1,1.45,np.where(region<=2,1.07,1.))
    w/=np.sqrt(np.maximum(12.,np.bincount(frame,weights=w)[frame]))
    if w.sum()<=0:
        raise ValueError('Need weighted contact arcs')
    w/=w.sum()
    hint=np.einsum('ijk,ij->ik',A,obs)
    limb=np.array([[.80,.36,.12],[.66,.54,-.03]])[side]
    target=.9*obs+.20*cloth+.28*limb
    prior=np.empty((2,7,4))
    prior[:,:,:3]=np.array([[.91,.38,.16],[.72,.61,.04]])[:,None,:]*.93
    prior[:,:,3]=.115
    Q=np.eye(56)*.0009
    Q[3::4,3::4]*=11
    for depth,penalty in ((1,.003),(2,.001)):
        D=np.diff(np.eye(56).reshape(2,7,4,56),n=depth,axis=1).reshape(-1,56)
        Q+=penalty*D.T@D
    g=-Q@prior.ravel()
    M=A.reshape(-1,56)
    Q+=.46*M.T@(M*np.repeat(w,3)[:,None])+.54*hint.T@(hint*w[:,None])
    g-=.46*M.T@(target*w[:,None]).ravel()+.54*hint.T@w
    return Q,g


def fit(Q,g,G,z,mm=20.,ratio=.51,rad=.19,cap=1.52):
    bias=np.where(z<0.,.45,np.minimum(.68,ratio*z))-z
    bounds=[(-cap,cap),(-.7,1.1),(-.65,.81),(-.03,rad)]*14
    mat=G*mm
    x=np.zeros(56)
    mask=np.linalg.norm(mat,axis=1)>.65
    for _ in range(15):
        mask|=mat@x<bias+1e-5
        A,b=mat[mask],bias[mask]
        constraints=[] if not len(b) else [dict(type='ineq',fun=lambda u:A@u-b,jac=lambda u:A)]
        result=minimize(lambda u:(.5*u@Q@u+g@u,Q@u+g),x,method='SLSQP',jac=True,bounds=bounds,
                        constraints=constraints,options=dict(maxiter=220,ftol=1e-10))
        x=result.x
        if result.success and np.min(mat@x-bias)>-1e-6:
            return x*mm
    raise RuntimeError('Did not meet the selected face constraints')


def main():
    orig=grid()
    leg=pose()
    p=base(orig,leg)
    H=design(p,leg)
    i=np.arange(len(p)).reshape(35,23)[:-1,:-1].ravel()
    faces=np.vstack([np.stack([i,i+1,i+23],axis=1),np.stack([i+1,i+24,i+23],axis=1)])
    G,z=orientation(orig[faces],p[faces],H[faces])
    k=np.flatnonzero((p[:,2]<-.08)&(p[:,2]>-.30)&(np.abs(p[:,0])<.13))
    obs=np.tile([0.,1.,0.],(len(k),1))
    Q,g=normal_equations(H[k],obs,obs,np.ones(len(k)),np.zeros(len(k),int),
                         (p[k,0]<0).astype(int),np.ones(len(k),int))
    fitted=fit(Q,g,G,z)
    moved=p+.001*(H@fitted)
    _,actual=orientation(orig[faces],moved[faces],H[faces])
    print('Synthetic faces',len(faces),'minimum signed area ratio',round(float(actual.min()),5))
    print(fitted.reshape(2,7,4).round(3))
    if actual.min()<=0:
        raise RuntimeError('Reject this fit. A face flipped.')


if __name__=='__main__':
    main()
