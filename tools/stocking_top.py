"""Extend the concert stocking colour and BC7 light map under the waistband.

Optional authoring utility; the release patches already contain this refinement.
Requires NumPy, Pillow and Numba. Run on a local pre-extension 16C copy only.
"""
from pathlib import Path
import hashlib
import json
import sys
import numpy as np
from numba import njit
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from model_delta import unpack, mesh, read

COLOUR='LegFabric-Recital-16C-sRGB.png'
LIGHT='LegFabric-Linen-13-Light.dds'
WARM=(222,219,218)
CLOTH=np.array([0,51,0,255],dtype=np.uint8)
SKIN=np.array([255,103,0,255],dtype=np.uint8)

@njit(cache=True)
def footprint(arr,dim,radius):
    # Conservative bilinear footprint, including points exactly on shared UV edges.
    out=np.zeros((dim,dim),np.uint8)
    for k in range(len(arr)):
        for ch in (0,2):
            x0,y0=arr[k,0,ch]*dim,arr[k,0,ch+1]*dim
            x1,y1=arr[k,1,ch]*dim,arr[k,1,ch+1]*dim
            x2,y2=arr[k,2,ch]*dim,arr[k,2,ch+1]*dim
            sign=-1 if (x1-x0)*(y2-y0)-(y1-y0)*(x2-x0)<0 else 1
            ax,ay=(y0-y1)*sign,(x1-x0)*sign
            bx,by=(y1-y2)*sign,(x2-x1)*sign
            cx,cy=(y2-y0)*sign,(x0-x2)*sign
            lo=-radius*(abs(ax)+abs(ay))-1.e-7
            mid=-radius*(abs(bx)+abs(by))-1.e-7
            hi=-radius*(abs(cx)+abs(cy))-1.e-7
            for j in range(max(0,int(np.ceil(min(y0,y1,y2)-.5-radius))),min(dim,int(np.floor(max(y0,y1,y2)-.5+radius))+1)):
                for i in range(max(0,int(np.ceil(min(x0,x1,x2)-.5-radius))),min(dim,int(np.floor(max(x0,x1,x2)-.5+radius))+1)):
                    if ax*(i+.5-x0)+ay*(j+.5-y0)<lo:continue
                    if bx*(i+.5-x1)+by*(j+.5-y1)<mid:continue
                    if cx*(i+.5-x2)+cy*(j+.5-y2)<hi:continue
                    out[j,i]=1
    return out

def read_arrays(path):
    g,b=unpack(path.read_bytes())
    def item(name):
        src=mesh(g,name)
        tri=read(g,b,src['indices']).reshape(-1,3)
        buf=lambda key:read(g,b,src['attributes'][key])
        pos=buf('POSITION')[tri]
        uv=np.hstack((buf('TEXCOORD_0'),buf('TEXCOORD_1')))[tri]
        return pos,uv
    p,uv=item('无手')
    _,foot=item('脚')
    y=p[:,:,1]
    band=(y.max(1)<1.022)&(y.min(1)>.834)&(np.abs(p[:,:,0]).max(1)<.157)
    if (len(p),len(foot))!=(33224,1240) or band.sum()<2000:
        raise ValueError('Not the Suxian body UV layout')
    return y.mean(1),uv,band,np.vstack((uv[~band],foot))

def mark(uv,dim,radius):
    encoded=uv.astype('f2').astype('f')
    return (footprint(uv,dim,radius)|footprint(encoded,dim,radius)).astype(bool)

def block(levels):
    """BC7 Mode 5. Keep the skin endpoint exact, including mixed border blocks."""
    raw=0
    size=0
    def bits(x,n):
        nonlocal raw,size
        raw|=(int(x)&((1<<n)-1))<<size
        size+=n
    bits(32,6);bits(2,2)
    invert=levels[0]>=2
    for x in ([0,127] if invert else [127,0])+[127,127,0,0]:
        bits(x,7)
    bits(51 if invert else 103,8);bits(103 if invert else 51,8)
    for _ in range(2):
        for j,v in enumerate(levels):
            bits(3-int(v) if invert else v,2 if j else 1)
    if size!=128:raise ValueError('bad BC7 block size')
    return raw.to_bytes(16,'little')

def report(y,uv,img,light):
    results={}
    for channel in (0,2):
        mid=uv[:,:,channel:channel+2].mean(1)
        rows=[]
        for lo,hi in [(.77,.853),(.853,.878),(.878,.93),(.93,.985),(.985,1.0)]:
            q=mid[(y>=lo)&(y<hi)]
            i,j=(q*4096).astype(int).T
            c=img[j,i].astype('i')
            a=light[j//2,i//2]
            rows.append(dict(height=[lo,hi],faces=len(q),pink=int((c[:,0]-c[:,2]>15).sum()),
                             cloth=int(np.all(a==CLOTH,axis=1).sum())))
        results['UV'+str(5+channel)]=rows
    return results

def extend(root,dst):
    root=Path(root)
    tex=root/'mer/Textures'
    y,uv,band,rest=read_arrays(root/'mer.glb')
    old=np.array(Image.open(tex/COLOUR))
    before=np.array(Image.open(tex/LIGHT))
    data=bytearray((tex/LIGHT).read_bytes())
    if old.shape!=(4096,4096,4) or before.shape!=(2048,2048,4) or len(data)!=4194452 or int.from_bytes(data[128:132],'little')!=98:
        raise ValueError('Wrong 16C texture pair')
    dst=Path(dst)
    dst.mkdir(exist_ok=False,parents=True)
    d=mark(uv[band],4096,5.0)
    blocked=mark(rest,4096,1.15)
    d&=~blocked
    # Do not recolour existing, fully covered hosiery or change transparency.
    c=old[d,:3].astype('f')
    full=c[:,0]-c[:,2]>5
    intensity=np.clip(((c[:,0]*.2126+c[:,1]*.7152+c[:,2]*.0722)-217.)*.10,-5.,5.)
    c[full]=np.rint(np.array(WARM)+intensity[full,None])
    out=old.copy()
    out[d,:3]=c.astype('u1')
    lp=mark(uv[band],2048,2.25)
    guard=mark(rest,2048,1.15)
    lp&=~guard
    lp&=np.any(before!=CLOTH,axis=2)
    rows=set(zip(*(np.nonzero(lp)[i]//4 for i in (0,1))))
    typical=block([3]*16)
    count=0
    for yb,xb in sorted(rows):
        s=np.s_[yb*4:yb*4+4,xb*4:xb*4+4]
        vals=before[s]
        if (np.any(vals[:,:,2]!=0) or np.any(vals[:,:,3]!=255)):
            raise ValueError('Unsupported light-map footprint')
        levels=np.rint(3.*(255.-vals[:,:,0].astype(float))/255.).astype(int)
        levels[lp[s]]=3
        off=148+16*(int(yb)*512+int(xb))
        data[off:off+16]=typical if np.all(levels==3) else block(levels.ravel())
        count+=1
    Image.fromarray(out).save(dst/COLOUR,compress_level=6)
    (dst/LIGHT).write_bytes(data)
    actual=np.asarray(Image.open(dst/COLOUR))
    new=np.asarray(Image.open(dst/LIGHT))
    changed=np.any(actual!=old,axis=-1)
    light_changed=np.any(new!=before,axis=-1)
    assert np.array_equal(out,actual) and np.array_equal(old[:,:,3],out[:,:,3])
    assert not np.any(changed&blocked) and not np.any(light_changed&guard)
    assert np.all(new[lp]==CLOTH)
    summary=dict(bandFaces=int(band.sum()),protected=len(rest),changed=int(changed.sum()),
                  light=int(light_changed.sum()),blocks=int(count),alphaChanged=0,outsideTouches=0,
                  before=report(y[band],uv[band],old,before),after=report(y[band],uv[band],actual,new))
    for name,stats in summary['after'].items():
        if any(row['pink'] or row['cloth']!=row['faces'] for row in stats):
            raise RuntimeError(f'Incomplete band on {name} / {stats}')
    (dst/'coverage.json').write_text(json.dumps(summary,indent=2)+'\n','utf8')
    print('Covered faces',summary['bandFaces'],'protected',len(rest),'extra texels',summary['changed'],summary['light'])
if __name__=='__main__':
    extend(Path(sys.argv[1]),Path(sys.argv[2]))
