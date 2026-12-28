"""Suxian GLB patch codec. The donor mesh is supplied locally by the user.

A local prediction is made for every old accessor by matching source triangles,
including the two render subsets of the original skirt. Only the differences travel.
The new signals, garment rig and weights are the additions of this project.
"""
from pathlib import Path
from decimal import Decimal
from copy import deepcopy
from collections import Counter
import hashlib
import json
import lzma
import struct
import numpy as np

SIZE = {'SCALAR':1, 'VEC2':2, 'VEC3':3, 'VEC4':4, 'MAT4':16}
DT = {5121:'u1', 5123:'<u2', 5125:'<u4', 5126:'<f4'}
NEW = {'AxisBoneProbe','CardStep','CardLink','ProbeMeter','ProbeMotion','ShinGauge','ThighGauge'}
SUBSET = {'SkirtRelay':'裙.003','SkirtOther':'裙.003','FrontSupport6':'裙.003','FlounceSupport6':'裙.002'}
MAGIC = b'SUX1'
def check(ok, what):
    if not ok:
        raise ValueError(what)

def digest(data):
    return hashlib.sha256(data).hexdigest()

def unpack(data):
    check(len(data)>28 and data[:4]==b'glTF','Not a GLB file')
    version,total,size,kind = struct.unpack_from('<III4s',data,4)
    check(version==2 and total==len(data) and kind==b'JSON','Unsupported GLB header')
    gltf=json.loads(data[20:20+size])
    n,kind=struct.unpack_from('<I4s',data,20+size)
    check(kind==b'BIN\0' and n+28+size==len(data),'Missing embedded buffer')
    check(len(gltf['buffers'])==1 and 'uri' not in gltf['buffers'][0], 'Embedded models only')
    return gltf,memoryview(data)[28+size:]

def pack(gltf,b):
    head=json.dumps(gltf,separators=(',',':'),ensure_ascii=False).encode()
    head+=b' '*((-len(head))%4)
    return struct.pack('<4sIII4s',b'glTF',2,len(head)+len(b)+28,len(head),b'JSON')+head+struct.pack('<I4s',len(b),b'BIN\0')+b

def view(g,b,index):
    desc=g['bufferViews'][index]
    off=desc.get('byteOffset',0)
    n=desc['byteLength']
    check('byteStride' not in desc and off>=0 and off+n<=len(b),'Check the base buffer layout')
    return memoryview(b)[off:off+n]

def read(g,b,index):
    acc=g['accessors'][index]
    check('sparse' not in acc and not acc.get('byteOffset'), 'Nonstandard accessor')
    raw=view(g,b,acc['bufferView'])
    return np.frombuffer(raw,DT[acc['componentType']]).reshape(acc['count'],SIZE[acc['type']])

def mesh(g,name):
    n=next(n for n in g['nodes'] if n['name']==name and 'mesh' in n)
    items=g['meshes'][n['mesh']]['primitives']
    check(len(items)==1,'Expected one primitive')
    return items[0]

def header(source,target=None,recipe=None):
    """An original rig node is copied from the local import. Store only edits to its fields."""
    writing=target is not None
    g=deepcopy(target if writing else recipe)
    lookup={n['name']:n for n in source['nodes']}
    for node in g['nodes']:
        donor=lookup.get(node['name'])
        if donor is None:
            continue
        for key in list(node):
            if key not in donor or key in ('name','children','mesh','skin'):
                continue
            x,y=donor[key],node[key]
            if writing:
                if x==y and json.dumps(x)==json.dumps(y):
                    node[key]={'copy':True}
                elif key in ('rotation','translation','scale') and len(x)==len(y):
                    node[key]={'offset':[str(Decimal(str(v))-Decimal(str(u))) for u,v in zip(x,y)],
                               'ints':[type(v) is int for v in y]}
            elif isinstance(y,dict):
                if y.get('copy'):
                    node[key]=deepcopy(x)
                elif 'offset' in y:
                    node[key]=[(int if integer else float)(Decimal(str(u))+Decimal(diff))
                               for u,diff,integer in zip(x,y['offset'],y['ints'])]
    return g

def make_mask(a,b,g,t):
    p=mesh(a,'裙.003')
    source=read(a,b,p['attributes']['_ID']).view('V16').reshape(-1)
    keys=source[read(a,b,p['indices']).reshape(-1,3)]
    relay=mesh(g,'SkirtRelay')
    subset=read(g,t,relay['attributes']['_ID']).view('V16').reshape(-1)
    bits=np.isin(keys,subset)
    check(np.array_equal(bits.any(1),bits.all(1)),'Ambiguous renderer partition')
    return np.packbits(bits[:,0],bitorder='little').tobytes()

def transform(a,b,g,mask,io,authored=None):
    """The stream order is determined by the GLB layout, never by filenames in an archive."""
    size=g['buffers'][0]['byteLength']
    check(0<size<=64*1024**2,'Unexpected target size')
    result=bytearray(size)
    touched=set()
    author=authored is not None
    counts=Counter()
    def emit(idx,pred,part):
        if idx in touched:
            return
        target=view(g,result,idx)
        estimate=np.frombuffer(pred,'u1')
        check(len(target)==len(estimate),f'Wrong shape at {part} / {idx}')
        if author:
            edited=np.frombuffer(view(g,authored,idx),'u1')
            value=estimate ^ edited
            io.write(value.tobytes())
            counts[part]+=int(np.count_nonzero(value))
        else:
            v=io.read(len(target))
            check(len(v)==len(target),'Truncated mesh patch')
            edited=np.frombuffer(v,'u1') ^ estimate
        target[:]=edited.tobytes()
        touched.add(idx)
    def add(attr,vals,label):
        rec=g['accessors'][attr]
        cast=np.ascontiguousarray(vals,dtype=DT[rec['componentType']])
        emit(rec['bufferView'],cast.tobytes(),label)
    # Inverse bind matrices. Match existing joints by name and keep new cloth joints separate.
    matrices={}
    for skin in a['skins']:
        for j,row in zip(skin['joints'],read(a,b,skin['inverseBindMatrices'])):
            matrices[a['nodes'][j]['name']]=row
    sk,=g['skins']
    inv=[matrices.get(g['nodes'][j]['name'],np.zeros(16,'f')) for j in sk['joints']]
    add(sk['inverseBindMatrices'],inv,'bind')
    for node in g['nodes']:
        if 'mesh' not in node:
            continue
        name=node['name']
        dst=mesh(g,name)
        if name in NEW:
            for i in [dst['indices'],*dst['attributes'].values()]:
                acc=g['accessors'][i]
                check(acc['count']<=18,'Expected a measurement triangle or diagnostic panel')
                n=acc['bufferView']
                emit(n,bytes(len(view(g,result,n))),'new')
            continue
        base=mesh(a,SUBSET.get(name,name))
        corners=read(a,b,base['indices']).reshape(-1)
        if name in ('SkirtRelay','SkirtOther','FrontSupport6'):
            sel=np.unpackbits(np.frombuffer(mask,'u1'),bitorder='little')[:len(corners)//3].astype(bool)
            corners=corners.reshape(-1,3)[~sel if name=='SkirtOther' else sel].ravel()
        add(dst['indices'],corners,'corner-order')
        new_idx=read(g,result,dst['indices']).reshape(-1)
        keys,pos=np.unique(new_idx,return_index=True)
        n=g['accessors'][dst['attributes']['POSITION']]['count']
        check(np.array_equal(keys,np.arange(n)),'Unbound vertex')
        src_idx=corners[pos]
        check(np.array_equal(src_idx[new_idx],corners),f'Triangle correspondence failed for {name}')
        for k,index in dst['attributes'].items():
            original=read(a,b,base['attributes'][k])
            add(index,original[src_idx],k)
        for old,new in zip(base.get('targets',[]),dst.get('targets',[]),strict=True):
            for field,entry in new.items():
                s=a['accessors'][old[field]]
                acc=g['accessors'][entry]
                check(set(s['sparse'])=={'count','indices','values'},'Unsupported morph format')
                sf,tf=s['sparse'],acc['sparse']
                ix=np.frombuffer(view(a,b,sf['indices']['bufferView']),DT[sf['indices']['componentType']])
                values=np.frombuffer(view(a,b,sf['values']['bufferView']),'<f4').reshape(-1,3)
                pred=np.zeros((s['count'],3),'<f4')
                pred[ix]=values
                valid=np.zeros(s['count'],bool)
                valid[ix]=True
                basis=np.flatnonzero(valid[src_idx])
                ids=np.zeros(tf['count'],DT[tf['indices']['componentType']])
                ids[:min(len(ids),len(basis))]=basis[:len(ids)]
                m=tf['indices']['bufferView']
                emit(m,ids.tobytes(),'morph-order')
                restored=np.frombuffer(view(g,result,m),ids.dtype)
                emit(tf['values']['bufferView'],pred[src_idx[restored]].tobytes(),'morph-deltas')
    # A superseded four-byte garment joint slot is retained by the writer.
    missing=set(range(len(g['bufferViews'])))-touched
    check(len(missing)==1,'Unexpected unused streams')
    idx=missing.pop()
    check(g['bufferViews'][idx]['byteLength']==4*g['accessors'][mesh(g,'裙.003')['attributes']['POSITION']]['count'],'Unexpected unused data')
    emit(idx,bytes(g['bufferViews'][idx]['byteLength']),'obsolete-weights')
    if author:
        check(bytes(result)==bytes(authored),'Unexpected nonzero GLB padding')
    return result,dict(counts)

def encode(base_path,final_path,folder):
    folder.mkdir(parents=True,exist_ok=True)
    raw=base_path.read_bytes()
    final=final_path.read_bytes()
    a,b=unpack(raw)
    g,t=unpack(final)
    model=header(a,target=g)
    check(header(a,recipe=model)==g,'Header prediction failed')
    mask=make_mask(a,b,g,t)
    path=folder/'cloth.xz'
    with lzma.open(path,'wb',preset=4) as z:
        z.write(MAGIC+struct.pack('<I',len(mask))+mask)
        _,stats=transform(a,b,g,mask,z,t)
    doc=dict(version=1,base_sha256=digest(raw),payload_sha256=digest(b),target_sha256=digest(final),
             patch_sha256=digest(path.read_bytes()),layout=model)
    (folder/'rig.json').write_text(json.dumps(doc,ensure_ascii=False,indent=1)+'\n','utf-8')
    print('Checked changed bytes',stats,flush=True)

def restore(base_path,folder,out):
    base_path,folder,out=map(Path,(base_path,folder,out))
    meta=json.loads((folder/'rig.json').read_text('utf-8'))
    raw=base_path.read_bytes()
    a,b=unpack(raw)
    check(meta['version']==1 and digest(b)==meta['payload_sha256'],'Different base mesh. Use the original white dress v2 import.')
    g=header(a,recipe=meta['layout'])
    path=folder/'cloth.xz'
    check(digest(path.read_bytes())==meta['patch_sha256'],'Damaged cloth patch')
    with lzma.open(path,'rb') as z:
        check(z.read(4)==MAGIC,'Bad patch header')
        n,=struct.unpack('<I',z.read(4))
        check(n<=65536,'Bad patch length')
        mask=z.read(n)
        target,_=transform(a,b,g,mask,z)
        check(not z.read(1),'Trailing patch data')
    data=pack(g,target)
    check(digest(data)==meta['target_sha256'],'Unexpected GLB layout after reconstruction')
    with out.open('xb') as fh:
        fh.write(data)
    print('Verified',out.name)
