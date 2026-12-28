"""Generate both the README plate and the gallery's synthetic angle study.

All curves use src/contact.py. Values are projections in the body's sagittal
plane. A line crossing in this projection is NOT a mesh intersection count.
"""
from pathlib import Path
import argparse
import json
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from examples.stride import grid,pose
from src.contact import deform


def study(right):
    j=pose(12,right)
    p=grid()[6::23]
    q=deform(p,j,9,True)
    r=deform(p,j,8,False)
    # y forward, z up. 2-D projection only, no leg radius drawn here.
    def plane(x):
        return (x[:,1:]*1000.).round(2).tolist()
    return dict(angle=right,leg=plane(j[1,[0,4,7]]),raw=plane(p),h6=plane(r),h7=plane(q),
                peak=round(float(np.max(q[:,1]-p[:,1])*1000),2))


def plate(table):
    graphic=['''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 548" width="1200" height="548" role="img" aria-labelledby="title desc">
<title id="title">素弦 H7 · 前裙的侧视投影</title>
<desc id="desc">从左到右，合成右腿抬起十二度、三十度、四十五度，虚线表示原始布线，白线表示第九档，灰红线表示腿轴。</desc>
<defs><linearGradient id="wash" x1="0" x2="1" y1="0" y2="1"><stop stop-color="#172631"/><stop offset="1" stop-color="#101720"/></linearGradient>
<linearGradient id="silk" x1="0" y1="0" x2=".95" y2=".3"><stop stop-color="#f1ddbd" stop-opacity=".04"/><stop offset="1" stop-color="#f1ddbd" stop-opacity=".45"/></linearGradient></defs>
<rect width="1200" height="548" fill="url(#wash)"/>
<g font-family="Georgia, 'Noto Serif CJK SC', 'Microsoft YaHei', sans-serif" fill="#f3ebdc">
<text x="45" y="51" font-size="24" letter-spacing="3">素弦  /  前裙的侧视投影</text>
<text x="1154" y="49" font-size="15" fill="#e0bd90" text-anchor="end" letter-spacing="3">SU XIAN   ·   H7</text>
<path d="M45 76H1155 M45 478H1155 M412 92V455 M787 92V455" stroke="#45505a" fill="none"/>''']
    for i,angle in enumerate((12,30,45)):
        sample=table[angle]
        cx=220+i*375
        def xy(a):
            return (cx-32+a[0]*.445,164-a[1]*.445)
        def path(a):
            return ' '.join(f'{x:.2f},{y:.2f}'for x,y in map(xy,a))
        leg=sample['leg']
        knee=xy(leg[1])
        graphic.append(f'''<g>
<text x="{cx-124}" y="131" font-size="30" fill="#dfc49b">{angle}°</text>
<g fill="none" stroke-linecap="round" stroke-linejoin="round">
<path d="M{cx-108} 138 V429 M{cx+117} 138 V429" stroke="#3a4650" stroke-dasharray="1 6"/>
<path d="M{path(sample['raw']+sample['h7'][::-1])} Z" fill="url(#silk)"/>
<polyline points="{path(leg)}" stroke="#cb887e" stroke-width="4"/>
<circle cx="{knee[0]:.2f}" cy="{knee[1]:.2f}" r="6" fill="#182630" stroke="#eea39a" stroke-width="2"/>
<polyline points="{path(sample['raw'])}" stroke="#ddb67e" stroke-width="2.4" stroke-dasharray="5 6"/>
<polyline points="{path(sample['h7'])}" stroke="#fbf7e8" stroke-width="3"/>
</g>
<text x="{cx}" y="451" text-anchor="middle" font-size="17" fill="#d2d9dc">最大前移　{sample['peak']:.1f} mm</text>
</g>''')
    graphic.append('''<g font-size="16"><path d="M45 511h38" stroke="#cb887e" stroke-width="3"/><text x="95" y="517">腿轴</text>
<path d="M176 511h38" stroke="#ddb67e" stroke-width="2" stroke-dasharray="5 5"/><text x="226" y="517">原布线</text>
<path d="M333 511h38" stroke="#fff8e9" stroke-width="3"/><text x="383" y="517">第九档</text>
<text x="1154" y="517" text-anchor="end" fill="#aebbc3">合成布片　·　投影交叉不能判定穿模</text></g></g></svg>''')
    return '\n'.join(graphic)+'\n'


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data',type=Path,help='Optional new JavaScript file for the interactive gallery')
    args=parser.parse_args()
    rows=[study(i) for i in range(49)]
    (ROOT/'docs/stride.svg').write_text(plate(rows),'utf-8',newline='\n')
    if args.data:
        with args.data.open('x',encoding='utf-8',newline='\n') as out:
            out.write('// Synthetic section from Suxian H7 · examples/figure.py · millimetres\n')
            out.write('window.suxianSection='+json.dumps(rows,separators=(',',':'))+';\n')
