"""Offline adversarial and exact-pack checks for Chernarus CE stone samples."""
import collections
import gzip
import importlib.util
import json
import math
from pathlib import Path
import unittest
import xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('builder',ROOT/'scripts/build-cluster-source.py')
builder=importlib.util.module_from_spec(spec);spec.loader.exec_module(builder)

def fixture():
    root=ET.Element('prototype')
    for name,shape in builder.CHERNARUS_SAMPLE_SHAPES.items():
        ET.SubElement(root,'export',name=name,shape=shape)
        cl=ET.SubElement(root,'cluster',name=name)
        ET.SubElement(cl,'de',name='TrajectoryStones')
        container=ET.SubElement(cl,'container',name='road')
        for val in ('3 0.2 0.4','-3 0.2 0.1','0 0.2 -0.1'):
            ET.SubElement(container,'point',pos=val)
    return root

class ChernarusSamplesTests(unittest.TestCase):
    def test_strict_local_order_and_no_new_vertices(self):
        models=builder.validated_stone_samples(fixture())
        self.assertEqual(len(models),15)
        self.assertEqual(models['PathD10']['localPositions'],[(-3,.2,.1),(0,.2,-.1),(3,.2,.4)])
        self.assertEqual(models['Rail1']['kind'],'rail')
        self.assertEqual(builder.centred_sample_axis(6,100,200,90),[[100,197],[100,203]])
        self.assertEqual(builder.centred_sample_axis(6,100,200,0),[[97,200],[103,200]])
    def test_invalid_source_samples_rejected(self):
        for defect in ('shape','trajectory','container','duplicate','slope','tilt','outside','nan','badlength','missing','ambiguous'):
            r=fixture()
            group=r.find('cluster[@name="PathD10"]')
            container=group.find('container')
            point=container.find('point')
            if defect=='shape':r.find('export[@name="PathD10"]').set('shape','wrong.p3d')
            elif defect=='trajectory':group.find('de').set('name','TrajectoryApple')
            elif defect=='container':container.set('name','floor')
            elif defect=='duplicate':point.set('pos','-3 0.2 0.1')
            elif defect=='slope':point.set('pos','1 0.2 1.1')
            elif defect=='tilt':point.set('pos','3 1.0 0.4')
            elif defect=='outside':point.set('pos','30 0.2 0.4')
            elif defect=='nan':point.set('pos','nan 0.2 0.4')
            elif defect=='badlength':point.set('pos','3 0.2')
            elif defect=='missing':container.remove(point)
            elif defect=='ambiguous':ET.SubElement(r,'export',name='PathD10',shape='wrong.p3d')
            with self.subTest(defect=defect), self.assertRaises(ValueError):
                builder.validated_stone_samples(r)
    def test_committed_pack_count_projection_and_source_proof(self):
        packdir=ROOT/'data/cluster-packs'
        index=json.loads((packdir/'index.json').read_text())
        pack=json.loads(gzip.decompress((packdir/'chernarus.json.gz').read_bytes()))
        self.assertEqual(index['revision'],builder.REVISION)
        self.assertEqual(index['license'],'ADPL-SA')
        import hashlib
        self.assertEqual(index['packSha256']['chernarus'],hashlib.sha256((packdir/'chernarus.json.gz').read_bytes()).hexdigest())
        m=pack['metadata'];models=m['sampleModels']
        self.assertEqual(m['counts'],{'vegetation':165206,'fruit':28403,'path':8744,'rail':2652})
        self.assertEqual(m['samplePlacementCount'],11396);self.assertEqual(m['sampleCount'],45335)
        self.assertEqual(m['sourceFiles'][0]['gitBlobSha1'],'9469c0321efc9414d194c0e8bce7efe5dbdbbf30')
        self.assertEqual(set(models),set(builder.CHERNARUS_SAMPLE_SHAPES))
        for name,model in models.items():
            self.assertEqual(model['shape'],builder.CHERNARUS_SAMPLE_SHAPES[name])
            self.assertEqual(model['trajectory'],'TrajectoryStones')
        counts=collections.Counter();placements=0;anchors=[]
        for shard in pack['shards'].values():
            for point in shard['points']:
                self.assertNotIn('samples',point)
                if point['kind'] not in ('path','rail'):
                    self.assertNotIn('sampleAxis',point)
                    continue
                placements+=1
                world=point['sampleAxis']; model=models[point['name']];local=model['localPositions']
                self.assertEqual(len(world),2)
                self.assertNotIn('segment',point);self.assertNotIn('footprint',point)
                for w,p in zip(world,builder.centred_sample_axis(model['localXSpanM'],point['x'],point['z'],point['a'])):
                    self.assertLess(math.dist(w,p),.025)
                    self.assertLessEqual(math.dist(w,[point['x'],point['z']]),16)
                    self.assertTrue(all(0<=v<=15360 for v in w))
                self.assertAlmostEqual(math.dist(*world),model['localXSpanM'],delta=.025)
                self.assertLess(math.dist([(world[0][i]+world[1][i])/2 for i in (0,1)],[point['x'],point['z']]),.015)
                anchors.append((point['kind'],point['x'],point['z'],point['a']))
                counts[point['kind']]+=len(local)
        self.assertEqual(placements,11396);self.assertEqual(dict(counts),{'path':29489,'rail':15846})
        self.assertEqual(m['sampleGeometry'],'centred-longitudinal-axis-v1')
        # Independent nearest-origin regression catches the old perpendicular
        # transform; compare rounded committed positions against raw source proof.
        evidence=builder.sample_axis_evidence(anchors)
        for kind in ('path','rail'):
            self.assertAlmostEqual(evidence[kind]['directMedianDegrees'],m['sampleAxisEvidence'][kind]['directMedianDegrees'],delta=.1)
            self.assertLess(evidence[kind]['directMedianDegrees'],15)
            self.assertGreater(evidence[kind]['perpendicularMedianDegrees'],75)
        # Exact reported Rail3 pilot: bearing from anchor to next anchor
        # is ~102°, equivalent to undirected a=-77.988°.
        pilot=[p for sh in pack['shards'].values() for p in sh['points'] if p['name']=='Rail3' and p['x']==13350.51 and p['z']==6421.96][0]
        self.assertEqual(pilot['sampleAxis'],[[13347.91,6434.16],[13353.1,6409.76]])
        dx=pilot['sampleAxis'][1][0]-pilot['sampleAxis'][0][0]
        dz=pilot['sampleAxis'][1][1]-pilot['sampleAxis'][0][1]
        self.assertGreater(abs((dx*(-8.324)+dz*39.125)/(math.hypot(dx,dz)*math.hypot(-8.324,39.125))),.999)
        for r in ('livonia','sakhal','nasdara'):
            other=json.loads(gzip.decompress((packdir/f'{r}.json.gz').read_bytes()))
            self.assertNotIn('sampleModels',other['metadata'])
if __name__=='__main__':
    unittest.main()
