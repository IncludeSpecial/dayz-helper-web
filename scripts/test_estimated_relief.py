import importlib.util
from pathlib import Path
import unittest
import numpy as np
from scipy.spatial import cKDTree
spec=importlib.util.spec_from_file_location('relief',Path(__file__).with_name('build-estimated-relief.py'))
relief=importlib.util.module_from_spec(spec);spec.loader.exec_module(relief)

class ReliefTests(unittest.TestCase):
    def test_classes(self):
        for name in ['PiceaAbies_stump','BetulaPendula_fallen_latefall','PathD_11k','RoadMud_6ko','Rail3']:
            self.assertIsNotNone(relief.class_kind(name),name)
        for name in ['PiceaAbies_3d','FigTree3','Land_House','Quarryenoch_7_100','PathUnderground1','RoadGrav_Bridge']:
            self.assertIsNone(relief.class_kind(name),name)
    def test_interpolation_only_inside_neighbour_hull(self):
        points=np.array([[0,0,10],[100,0,20],[0,100,30],[100,100,40],[50,0,15],[0,50,20],[100,50,30],[50,100,35]],float)
        xy=np.array([[50,50],[-10,50],[150,50],[500,500]],float)
        values,mask=relief.predict(points,cKDTree(points[:,:2]),xy)
        self.assertAlmostEqual(values[0],25)
        self.assertGreater(mask[0],0)
        self.assertTrue(np.all(np.isnan(values[1:])))
        self.assertTrue(np.all(mask[1:]==0))
    def test_outlier_rejection(self):
        coords=np.array([[x,z,10] for x in range(0,30,10) for z in range(0,30,10)],float)
        coords[4,2]=1000
        kept,rejected=relief.reject_outliers(coords)
        self.assertEqual(rejected,1)
        self.assertEqual(len(kept),8)
    def test_north_up_and_alpha(self):
        points=np.array([[x,z,z] for x in range(0,101,10) for z in range(0,101,10)],float)
        values,mask=relief.grid_predict(points,100,16)
        self.assertGreater(np.nanmedian(values[0]),np.nanmedian(values[-1]))
        rgba=relief.render(values,mask,0,100)
        self.assertTrue(np.array_equal(rgba[:,:,3],mask))
    def test_smoothing_preserves_mask_and_no_gap_filling(self):
        values=np.array([[10,10,np.nan,40],[10,100,np.nan,40],[10,10,np.nan,40]],dtype=float)
        mask=np.where(np.isfinite(values),255,0).astype(np.uint8)
        smooth=relief.smooth_display(values,mask)
        self.assertTrue(np.all(np.isnan(smooth[:,2])))
        self.assertLess(float(smooth[1,1]),100)
        self.assertEqual(relief.render(values,mask,0,100)[0,2,3],0)
    def test_standing_calibration_spatial_split_and_bad_class_rejection(self):
        from unittest.mock import patch
        # Many independent 1 km blocks with several points per block. One
        # class has a constant model pivot; another changes in validation.
        ground=np.array([[bx*1000+dx,bz*1000+dz,100+bx+bz]
            for bx in range(10) for bz in range(10) for dx in (200,400,600) for dz in (200,400,600)],float)
        folds=relief.fold(ground[:,:2])
        good=ground.copy();good[:,2]+=3.25
        bad=ground.copy();bad[:,2]+=np.where(folds==3,12,3.0)
        standing=np.concatenate([good,bad])
        classes=np.array(['figtree1']*len(good)+['figtree2']*len(bad))
        with patch.object(relief,'standing_candidates',return_value=(standing,classes)):
            corrected,accepted=relief.calibrate(Path('.'),'nasdara',ground)
        self.assertEqual(list(accepted),['figtree1'])
        self.assertAlmostEqual(accepted['figtree1']['offsetM'],3.25,places=5)
        self.assertTrue(np.allclose(corrected,ground))
    def test_binned_duplicates(self):
        p=np.array([[1,1,2],[2,2,4],[12,12,10]],float)
        b=relief.aggregate(p,5)
        self.assertEqual(len(b),2)
        self.assertEqual(float(b[0,2]),3.)

if __name__=='__main__':unittest.main()
