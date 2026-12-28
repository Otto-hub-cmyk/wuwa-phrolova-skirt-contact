"""Produce a deterministic, source-only release from a reviewed Git revision."""
import argparse
import hashlib
from pathlib import Path, PurePosixPath
import subprocess
import zipfile

ROOT=Path(__file__).resolve().parents[1]
NAME='Suxian-H7-v1.0.0'
TOP={'README.md','NOTICE.md','LICENSE','build.py','Install.cmd','requirements.txt','.gitignore','.gitattributes'}
ALLOWED={'src':{'.py'},'tools':{'.py'},'docs':{'.svg','.json','.md'},'tests':{'.py'},'examples':{'.py'}}
PATCHES={'base.json','rig.json','textures.json','registration.json','cloth.xz','registration.xz',
         'stocking-colour.xz','stocking-light.xz','satin-colour.xz','satin-normal.xz'}


def git(*args):
    return subprocess.check_output(['git',*args],cwd=ROOT)


def permitted(key):
    p=PurePosixPath(key)
    return (key in TOP or key=='mod/overtone.mod.toml' or
            (len(p.parts)==2 and p.suffix in ALLOWED.get(p.parts[0],set())) or
            (str(p.parent)=='mod/patches' and p.name in PATCHES) or
            (str(p.parent)=='mod/Shaders' and p.suffix in {'.hlsl','.hlsli'}))


def create(output):
    output=Path(output).resolve()
    revision=git('rev-parse','HEAD').decode().strip()
    files=sorted(git('ls-tree','-r','--name-only','-z',revision).decode().split('\0')[:-1])
    if any(not permitted(f) for f in files):
        raise ValueError('Unexpected file in the release tree')
    if not TOP.issubset(files) or any('mod/patches/'+n not in files for n in PATCHES):
        raise ValueError('Missing release input')
    output.mkdir(parents=True,exist_ok=True)
    kit=output/(NAME+'.zip')
    sums=[]
    def entry(path,data):
        record=zipfile.ZipInfo(NAME+'/'+path,(2026,12,28,16,0,0))
        record.create_system=3
        record.external_attr=0o100644<<16
        archive.writestr(record,data,compress_type=zipfile.ZIP_STORED)
    with zipfile.ZipFile(kit,'x') as archive:
        for f in files:
            payload=git('show',revision+':'+f)
            if f.endswith('.cmd'):
                payload=payload.replace(b'\r\n',b'\n').replace(b'\n',b'\r\n')
            entry(f,payload)
            sums.append(hashlib.sha256(payload).hexdigest()+'  '+f+'\n')
        entry('FILES.sha256',''.join(sums).encode())
    with zipfile.ZipFile(kit) as verify:
        if verify.testzip():
            raise ValueError('Failed ZIP verification')
    line=hashlib.sha256(kit.read_bytes()).hexdigest()+'  '+kit.name+'\n'
    with (output/'SHA256SUMS.txt').open('x',encoding='ascii',newline='\n') as out:
        out.write(line)
    print(revision,len(files),kit.stat().st_size,line.strip())


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    create(parser.parse_args().output)
