"""Rebuild the checked Overtone registration from the original import's vertex streams.

This codec never opens a live profile or a capture. The local source feeds every
original triangle. Version-specific registration text comes from the editor and is
reassembled byte-for-byte. No editor binary, observation log or shader cache is used.
"""
from pathlib import Path
from difflib import SequenceMatcher
import hashlib
import json
import lzma
import os
import re
import tomllib
import numpy as np
from model_delta import check, digest, SUBSET, NEW, MAGIC
from texture_delta import sha

STRIDE = {'position':12,'vector':8,'texcoord':16,'colour':4,'blend':16}
U32 = np.dtype('<u4')
META = '.overtone/export.toml'
ORIGINAL = '.overtone/original/mer'
ROOTDESC = '.overtone/base/export.toml'

def runs(m):
    return {item['piece']:item['at'] for c in m['component'].values() for item in c['runs']}

def project(folder, meta, old, mask, stream, donor=None):
    src = folder/ORIGINAL
    writing = donor is not None
    sub = meta['mesh']['mer']
    relative = str(Path(sub['buffers']['position']['file']).parent.as_posix())
    check(re.fullmatch(r'\.overtone/built/mer/[0-9]+-[0-9]+',relative),'Unexpected native location')
    live=(donor if writing else folder)/relative
    if not writing:
        live.mkdir(parents=True,exist_ok=False)
    hashes={}
    def apply(name, guess):
        check(name in (*STRIDE,'origin','index','shapekey_vertex_ids'),'Unexpected stream')
        output=live/(name+'.buf')
        if writing:
            result=np.fromfile(output,dtype='u1')
            check(result.size==guess.nbytes,'Native stream length mismatch')
            stream.write((result ^ guess.view('u1').reshape(-1)).tobytes())
        else:
            v=stream.read(guess.nbytes)
            check(len(v)==guess.nbytes,'Incomplete native patch')
            result=np.frombuffer(v,dtype='u1') ^ guess.view('u1').reshape(-1)
            with output.open('xb') as out:
                out.write(result.tobytes())
        hashes[name]=digest(result.tobytes())
        return result.view(guess.dtype).reshape(guess.shape)
    # Predict original indices, selecting a strict partition of the old skirt for the two passes.
    corners=np.fromfile(src/'index.buf',U32)
    check(len(corners)==606633,'Wrong white-dress index set')
    new=runs(sub)
    check(sum(n for a,n in new.values())==1026330 and sub['vertices']==154050,'Wrong H7 registration')
    def predict(name):
        if name in NEW:
            return np.zeros(new[name][1],U32)
        start,count=old[SUBSET.get(name,name)]
        q=corners[start:start+count]
        if name in ('SkirtRelay','FrontSupport6','SkirtOther'):
            q=q.reshape(-1,3)
            use=np.unpackbits(np.frombuffer(mask,'u1'),bitorder='little')[:len(q)].astype(bool)
            q=q[~use if name=='SkirtOther' else use].ravel()
        return q
    template=np.zeros(max(i+n for i,n in new.values()),U32)
    for name,(i,n) in new.items():
        template[i:i+n]=predict(name)
    indices=apply('index',template)
    # Origin IDs let split vertices and UV seams reuse a single original source vertex.
    ids=np.arange(sub['vertices'],dtype=U32)
    origins=apply('origin',ids)
    keep=origins!=np.uint32(0xffffffff)
    check(np.max(origins[keep])<135558 and not np.any(indices>=len(origins)),'Invalid source map')
    for name,(i,n) in new.items():
        if name not in NEW:
            check(np.array_equal(origins[indices[i:i+n]],predict(name)),f'Topology mismatch: {name}')
    for name,n in STRIDE.items():
        original=np.fromfile(src/(name+'.buf'),'u1').reshape(-1,n)
        pred=np.zeros((len(ids),n),'u1')
        pred[keep]=original[origins[keep]]
        apply(name,pred)
    for name in ('shapekey_starts','shapekey_vertex_offsets'):
        f=src/(name+'.buf')
        output=live/f.name
        if not writing:
            with output.open('xb') as obj:
                obj.write(f.read_bytes())
        check(sha(output)==sha(f),'Unexpected change in an original shape key')
        hashes[name]=sha(f)
    apply('shapekey_vertex_ids',np.fromfile(src/'shapekey_vertex_ids.buf',U32))
    return hashes

def plan_from_text(a,b):
    # Reuse original registration lines by reference. Only new registration facts are stored.
    before=a.splitlines(keepends=True)
    after=b.splitlines(keepends=True)
    ops=[]
    for op,i,j,k,l in SequenceMatcher(None,before,after,autojunk=False).get_opcodes():
        if op=='equal':
            ops.append([i,j])
        elif op in ('replace','insert'):
            ops.append(''.join(after[k:l]))
    return ops

def source_lines(folder):
    text=(folder/ROOTDESC).read_text(encoding='utf-8-sig')
    return re.sub(r'(?m)^export = \d+$','export = 35',text)

def encode(folder,target,patch):
    doc=tomllib.loads((target/META).read_text(encoding='utf-8-sig'))
    original=tomllib.loads((folder/META).read_text(encoding='utf-8-sig'))
    reg=(target/META).read_text(encoding='utf-8-sig')
    check(not re.search(r'(?i)(?:[a-z]:[\\/]|[/\\]users[/\\]|password|access_token|profile\.toml)',reg),'Local metadata in registration')
    base=source_lines(folder)
    old=runs(original['mesh']['mer'])
    with lzma.open(patch/'cloth.xz','rb')as f:
        check(f.read(4)==MAGIC,'Mismatched source')
        mask=f.read(int.from_bytes(f.read(4),'little'))
    path=patch/'registration.xz'
    with lzma.open(path,'wb',preset=4)as out:
        h=project(folder,doc,old,mask,out,target)
    obj=dict(source_sha256=digest(base.encode()),expected=digest(reg.encode()),
             patch_sha256=sha(path),buffer_digests=h,old=old,ops=plan_from_text(base,reg))
    (patch/'registration.json').write_text(json.dumps(obj,indent=1,ensure_ascii=False)+'\n','utf-8')

def restore(folder,patch):
    folder=Path(folder)
    meta=json.loads((patch/'registration.json').read_text('utf-8'))
    base=source_lines(folder)
    check(digest(base.encode())==meta['source_sha256'],'Different Overtone base version')
    lines=base.splitlines(keepends=True)
    text=''.join(x if isinstance(x,str) else ''.join(lines[x[0]:x[1]]) for x in meta['ops'])
    check(digest(text.encode())==meta['expected'],'Mismatched registration text')
    doc=tomllib.loads(text)
    check(doc['export']==35 and len(doc['mesh']['mer']['skeleton']['bones'])==96,'Unexpected armature')
    path=patch/'registration.xz'
    check(sha(path)==meta['patch_sha256'],'Corrupt native patch')
    with lzma.open(patch/'cloth.xz','rb')as f:
        check(f.read(4)==MAGIC,'Mismatched mesh')
        n=int.from_bytes(f.read(4),'little')
        check(n<=65536,'Unexpected mask length')
        mask=f.read(n)
    with lzma.open(path,'rb')as f:
        got=project(folder,doc,meta['old'],mask,f)
        check(not f.read(1) and got==meta['buffer_digests'],'Native buffer verification failed')
    # Preserve the timestamps of the two byte-identical GLBs used for this editor export.
    # When a filesystem rounds a timestamp, Timbre may refresh it on first open.
    for name in ('mer','per'):
        f=folder/(name+'.glb')
        size,mtime=map(int,doc['mesh'][name]['model_stamp'].split(':'))
        check(f.stat().st_size==size,'Unexpected model size')
        os.utime(f,ns=(f.stat().st_atime_ns,mtime))
    with (folder/META).open('xb') as out:
        out.write(text.encode('utf-8'))
    print('Verified native render data, 96 cloth bones and 10 local buffers')
