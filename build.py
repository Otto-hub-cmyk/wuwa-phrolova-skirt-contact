"""Create a fresh Suxian outfit from a local, unmodified white-dress v2 import."""
from pathlib import Path, PurePosixPath
import argparse
import hashlib
import json
import shutil
import sys
import tempfile
import tomllib

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE/'src'))
import model_delta
import native_delta
import texture_delta
PATCH = HERE/'mod/patches'
TITLE = 'Phrolova - Suxian H7'

def read_json(name):
    return json.loads((PATCH/name).read_text(encoding='utf-8'))

def safe(root, key):
    name = PurePosixPath(key)
    if not key or '\\' in key or ':' in key or name.is_absolute() or '..' in name.parts:
        raise ValueError('Unsafe asset reference')
    x = root.joinpath(*name.parts)
    if x.is_symlink() or not x.resolve().is_relative_to(root.resolve()):
        raise ValueError(f'External link in the source: {key}')
    return x

def check_input(src):
    if not src.is_dir() or not (src/'mer.glb').is_file():
        raise ValueError('请选择原版白裙 v2 的独立导入目录，应当能看到 mer.glb、per.glb 和 .overtone。')
    doc=tomllib.loads(safe(src,'overtone.mod.toml').read_text('utf-8-sig'))
    if doc.get('object')!='phrolova':
        raise ValueError('Not a Phrolova outfit / 角色不符')
    g,b=model_delta.unpack(safe(src,'mer.glb').read_bytes())
    if model_delta.digest(b)!=read_json('rig.json')['payload_sha256']:
        raise ValueError('白裙网格版本不匹配。请使用未编辑过的白裙 v2 原导入件。')
    inventory=read_json('base.json')['assets']
    for rec in read_json('textures.json').values():
        inventory['mer/Textures/'+rec['source']]=rec['source_sha256']
    for name,sha in inventory.items():
        p=safe(src,name)
        if not p.is_file() or texture_delta.sha(p)!=sha:
            raise ValueError(f'不匹配或缺少文件 / Missing or incompatible: {name}')
    for name in ('.overtone/base/export.toml','.overtone/base/overtone.mod.toml'):
        if not safe(src,name).is_file():
            raise FileNotFoundError(name)
    baseline=native_delta.source_lines(src)
    if model_delta.digest(baseline.encode())!=read_json('registration.json')['source_sha256']:
        raise ValueError('原始绘制数据的布局不同。请查看 docs/INSTALL.md 中的版本说明。')
    check_kit()
    return inventory

def check_kit():
    """Detect unpacking or editing errors before any target folder is created."""
    spec=read_json('textures.json')
    if set(spec)!={k for k,_,_ in texture_delta.PAIRS}:
        raise ValueError('Expected four texture deltas')
    expected={k+'.xz':v['patch_sha256'] for k,v in spec.items()}
    expected['cloth.xz']=read_json('rig.json')['patch_sha256']
    expected['registration.xz']=read_json('registration.json')['patch_sha256']
    for name,h in expected.items():
        if texture_delta.sha(safe(PATCH,name))!=h:
            raise ValueError(f'补丁损坏。Corrupt patch {name}')
    mod=tomllib.loads((HERE/'mod/overtone.mod.toml').read_text('utf-8-sig'))
    for item in mod['material'].values():
        for name in item.get('hlsl',{}).values():
            if isinstance(name,str) and not safe(HERE/'mod',name).is_file():
                raise FileNotFoundError(name)

def assemble(src,dst):
    inventory=read_json('base.json')['assets']
    for name in inventory:
        if not (name.startswith(('mer/Textures/','per/Textures/','mer/res/','per/res/','.overtone/original/')) or name=='per.glb'):
            raise ValueError(f'Unknown path {name}')
        f=safe(src,name)
        target=safe(dst,name)
        target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(f,target)
    for name in ('.overtone/base/export.toml','.overtone/base/overtone.mod.toml'):
        target=safe(dst,name)
        target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(safe(src,name),target)
    shutil.copy2(HERE/'mod/overtone.mod.toml',dst/'overtone.mod.toml')
    shaders=dst/'Shaders'
    shaders.mkdir()
    for f in sorted((HERE/'mod/Shaders').iterdir()):
        if f.suffix in ('.hlsl','.hlsli') and f.is_file() and not f.is_symlink():
            shutil.copy2(f,shaders/f.name)
    model_delta.restore(src/'mer.glb',PATCH,dst/'mer.glb')
    native_delta.restore(dst,PATCH)
    texture_delta.restore(src/'mer/Textures',PATCH,dst/'mer/Textures')

def build(src,output):
    src,output=src.resolve(),output.resolve()
    if output.exists() or output.is_relative_to(src) or src.is_relative_to(output) or output.is_relative_to(HERE/'mod'):
        raise ValueError('目标必须为独立的新目录，不能覆盖原件。')
    check_input(src)
    output.parent.mkdir(parents=True,exist_ok=True)
    if shutil.disk_usage(output.parent).free<2*1024**3:
        raise ValueError('请预留至少 2 GiB 空间。')
    with tempfile.TemporaryDirectory(dir=output.parent,prefix='suxian-stage-') as tmp:
        dest=Path(tmp)/TITLE
        dest.mkdir()
        assemble(src,dest)
        if output.exists():
            raise FileExistsError(output)
        dest.rename(output)
    print(f'Local copy / 生成目录 {output}')

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('original',type=Path,help='Untouched white-dress v2 import folder')
    parser.add_argument('--output',type=Path,default=Path.cwd()/TITLE)
    parser.add_argument('--check-only',action='store_true')
    args=parser.parse_args()
    if args.check_only:
        print('Verified base files',len(check_input(args.original.resolve())))
        return
    build(args.original,args.output)

if __name__=='__main__':
    try:
        main()
    except (ValueError, OSError, KeyError, RuntimeError) as exc:
        sys.exit(f'构建未完成 / Build stopped. {exc}')
