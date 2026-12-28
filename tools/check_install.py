"""Verify a freshly built copy, before importing it into Timbre."""
import argparse
from pathlib import Path
import sys
import tomllib
from PIL import Image
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from build import check_kit, read_json, safe, HERE
from texture_delta import sha, signature
from model_delta import check, digest

def verify(folder):
    check_kit()
    folder=Path(folder).resolve()
    registry=read_json('registration.json')
    raw=safe(folder,'.overtone/export.toml').read_text('utf-8-sig')
    check(digest(raw.encode())==registry['expected'],'Export registration has changed')
    mesh=tomllib.loads(raw)['mesh']['mer']
    bones=mesh['skeleton']['bones']
    check(len(bones)==96 and sum(isinstance(b['parent'],list) for b in bones)==16,'Unexpected garment rig')
    assets=read_json('base.json')['assets']
    for key,expected in assets.items():
        check(sha(safe(folder,key))==expected,f'Unexpected file: {key}')
    check(sha(safe(folder,'mer.glb'))==read_json('rig.json')['target_sha256'],'Mismatch: mer.glb')
    parent=Path(mesh['buffers']['position']['file']).parent.as_posix()
    for name,h in registry['buffer_digests'].items():
        check(sha(safe(folder,f'{parent}/{name}.buf'))==h,'Stream mismatch: '+name)
    for rec in read_json('textures.json').values():
        path=safe(folder,'mer/Textures/'+rec['output'])
        if rec['mode']=='rgba':
            with Image.open(path) as im:
                checksum=signature(im)
        else:
            checksum=sha(path)
        check(checksum==rec['expected'],'Unexpected texture: '+rec['output'])
    source=HERE/'mod'
    shaders=sorted((source/'Shaders').glob('*.hlsl*'))
    for ref in [source/'overtone.mod.toml',*shaders]:
        name=ref.relative_to(source).as_posix()
        check(safe(folder,name).read_text('utf-8-sig')==ref.read_text('utf-8-sig'),name)
    print(f'OK. 2 GLBs, {len(bones)} cloth bones, {len(registry["buffer_digests"])} streams, '
          f'{len(shaders)} shader sources, 4 material maps, 1 outfit configuration.')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder',type=Path)
    verify(p.parse_args().folder)
