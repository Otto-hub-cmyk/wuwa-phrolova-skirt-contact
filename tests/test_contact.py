"""Deterministic, asset-free checks for the shipped settings."""
from pathlib import Path
from tempfile import TemporaryDirectory
import tomllib
import unittest
import numpy as np
from examples.stride import pose,grid
from src.contact import contact,deform,segments,coefficients
from src.capsules import exit7
from tools.rig import chains
from build import HERE,check_kit,safe,build


class Reference(unittest.TestCase):
    def test_idle_and_no_support(self):
        p=grid()
        np.testing.assert_array_equal(deform(p,pose(0,0)),p)
        np.testing.assert_array_equal(deform(p,pose(),0),p)
        self.assertGreater(np.max(np.abs(deform(p,pose())-p)),.001)
        self.assertEqual(segments(pose()).shape,(2,8,3))
        self.assertEqual(coefficients()[3].size,56)

    def test_smooth_limits(self):
        p=grid()
        for a in range(-60,81,10):
            for b in range(-50,70,10):
                legs=pose(a,b)
                h6=deform(p,legs,8)
                h7=deform(p,legs,9,False)
                silk=deform(p,legs)
                for x,y,limit in [(h7,h6,.034),(silk,h7,.002)]:
                    self.assertLessEqual(float(np.max(np.linalg.norm(x-y,axis=1))),limit+1e-9)
                self.assertTrue(np.isfinite(silk).all())

    def test_channels_and_coincident_layers(self):
        p=grid()[::25]
        j=pose()
        ref=deform(p,j)
        np.testing.assert_allclose(deform(np.vstack([p,p]),j),np.vstack([ref,ref]),atol=1e-12)
        j[0,2,1]=np.nan
        np.testing.assert_array_equal(deform(p,j),deform(p,pose(),8))
        j[1,5,0]=np.inf
        np.testing.assert_array_equal(deform(p,j),p)

    def test_free_hem(self):
        p=grid()
        p[:,1]=.70
        np.testing.assert_allclose(contact(p,pose(),False),p,atol=1e-12)

    def test_capsule_union(self):
        sets=[([(-20,40),(25,75)],75),([(-20,40),(41,75)],40),([(12,70),(50,90)],0),
              ([(34,58),(16,37),(-12,21)],58),([(-20,40),(40,75)],75),([(-20,40),(40.001,75)],40)]
        for blocks,goal in sets:
            t=np.zeros((2,7,9))
            t[:,:,0]=4
            t[:,:,4]=.1
            t[:,:,6]=100
            t[:,:,7]=.005
            for i,(a,b) in enumerate(blocks):
                t[i%2,i//2,[0,1,7]]=[.0005*(a+b),-.05,.0005*(b-a)]
            d,_=exit7(0.,0.,0.,1.,0.,0.,t,0.,np.zeros((14,2)))
            self.assertAlmostEqual(1000*d,goal,places=6)


class Package(unittest.TestCase):
    def test_assembly_guards(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            for path in ('../f','D:/other','/absolute','a\\b'):
                with self.assertRaises(ValueError):
                    safe(root,path)
            for target in (root,root/'child'):
                with self.assertRaises(ValueError):
                    build(root,target)
            self.assertEqual(list(root.iterdir()),[])

    def test_install_manifest(self):
        check_kit()
        doc=tomllib.loads((HERE/'mod/overtone.mod.toml').read_text('utf-8-sig'))
        opts=doc['option']
        self.assertEqual([opts[k]['default'] for k in ('SilkStage','SilkEase','ShinTest')],[9,1,0])
        self.assertEqual(opts['SilkStage']['choices'],[0,8,9])
        self.assertNotIn('pixel',doc['material']['SharedSilk']['hlsl'])
        self.assertNotIn('id',doc)
        self.assertEqual([len(k) for k in chains()],[6]*16)


if __name__=='__main__':
    unittest.main()
