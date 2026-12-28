"""Inspect the editable, added cloth-chain data directly from the H7 patch."""
import json
import argparse
from pathlib import Path
import tomllib

def chains():
    f=Path(__file__).resolve().parents[1]/'mod/patches/registration.json'
    # Extract only the complete new skeleton table. The base has no H7 cloth chains.
    text='\n'.join(x for x in json.loads(f.read_text('utf8'))['ops'] if isinstance(x,str))
    # The closing bracket is an unchanged line reused from the base file.
    rows=text.split('[mesh.mer.skeleton]',1)[1].split('\nbones = [\n',1)[1]
    entries=[s for s in rows.splitlines() if s.lstrip().startswith('{ name = "borrowed skirt ')]
    rig=tomllib.loads('bones = [\n'+'\n'.join(entries)+'\n]')
    result=[]
    for idx,bone in enumerate(rig['bones']):
        if isinstance(bone['parent'],list):
            result.append([])
        elif bone['parent']!=idx-1:
            raise ValueError('Non-chain parent')
        result[-1].append(bone)
    if len(result)!=16 or any(len(x)!=6 for x in result):
        raise ValueError('Expected 16 columns and 6 levels per column')
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--json',type=Path,help='Write a new file for inspection')
    args=p.parse_args()
    data=chains()
    for i,c in enumerate(data):
        print(f'{i+1:2}  {c[0]["name"]:<25}  '+ '  '.join(f'{b["cloth"]["damp"]:.3f}' for b in c))
    if args.json:
        with args.json.open('x',encoding='utf8') as out:
            json.dump(data,out,indent=2,ensure_ascii=False)
