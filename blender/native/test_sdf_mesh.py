"""Regression checks for narrow-band interior signs, run with Blender Python.
  blender -b --factory-startup --python-exit-code 1 --python blender/native/test_sdf_mesh.py
"""
import os,sys,tempfile,unittest
import bpy,numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from sdf import Part,sphere
from lib import mesh_from_sdf
class InteriorSigns(unittest.TestCase):
    def radii(self,field):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        with tempfile.TemporaryDirectory(prefix='chen-sdf-test-') as work:
            ob=mesh_from_sdf([Part('test',field,(0,0,0),.08,0)],(-.07,-.07,-.07),(.07,.07,.07),.002,
                             'Test',work,bpy.context.scene.collection,band=.004)
            return np.linalg.norm(np.array([v.co for v in ob.data.vertices]),axis=1)
    def test_solid_has_no_interior_sheet(self):
        r=self.radii(lambda P:sphere(P,(0,0,0),.05))
        self.assertGreater(len(r),100)
        self.assertGreater(r.min(),.047)
        self.assertLess(r.max(),.052)
    def test_real_cavity_survives(self):
        r=self.radii(lambda P:np.maximum(sphere(P,(0,0,0),.05),-sphere(P,(0,0,0),.025)))
        self.assertGreater(int((r<.028).sum()),100)
        self.assertGreater(int((r>.047).sum()),100)
        self.assertTrue(np.all(np.minimum(abs(r-.025),abs(r-.05))<.002))
if __name__=='__main__':
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(InteriorSigns))
    if not result.wasSuccessful():raise RuntimeError('SDF interior regression')
