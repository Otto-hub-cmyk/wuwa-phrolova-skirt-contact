"""A synthetic stride for the CPU reference. No game assets, logs or telemetry."""
from pathlib import Path
import math
import sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.contact import deform


def pose(left=30.,right=47.):
    result=[]
    for side,degrees in zip((1,-1),(left,right)):
        hip=np.array([side*.07,0,.065])
        theta=math.radians(degrees)
        direction=np.array([side*.016,math.sin(theta),-math.cos(theta)])
        leg=[hip+x*direction for x in (0.,.120,.228,.310,.383)]
        shin=np.array([-.024*side,-.56,-.828])
        leg.extend([leg[4]+shin*t+[0,dy,0] for t,dy in ((.103,.006),(.174,.002),(.304,-.004))])
        result.append(leg)
    return np.array(result)


def grid():
    x,z=np.meshgrid(np.linspace(-.18,.18,23),np.linspace(.03,-.56,35))
    y=.136-.21*z-.62*x*x
    return np.stack([x,y,z],axis=-1).reshape(-1,3)


if __name__=='__main__':
    points=grid()
    print('Synthetic panel, maximum displacement from its input in mm')
    print(' Angle L / R      stage 0     stage 8     stage 9')
    for a,b in ((0,0),(35,0),(30,47),(-15,65),(55,-20)):
        samples=[deform(points,pose(a,b),s) for s in (0,8,9)]
        maximum=[1000*np.max(np.linalg.norm(q-points,axis=1)) for q in samples]
        print(f'  {a:3} / {b:3}   '+''.join(f'{d:12.3f}' for d in maximum))
