"""Offline adversarial MLOD topology fixtures for the licensed road source builder."""
import importlib.util
import struct
import unittest
from pathlib import Path
spec=importlib.util.spec_from_file_location('builder',Path(__file__).with_name('build-cluster-source.py'))
builder=importlib.util.module_from_spec(spec);spec.loader.exec_module(builder)

POINTS=[(0,0,0),(3,0,0),(4,0,2),(4,0,5),(1,0,4),(0,0,2)]
FACES=[(0,1,2),(0,2,3),(0,3,4),(0,4,5)]

def model(points=POINTS,faces=FACES,resolution=0):
    data=b'MLOD'+struct.pack('<2I',257,1)+b'P3DM'+struct.pack('<6I',28,256,len(points),1,len(faces),0)
    data+=b''.join(struct.pack('<3fI',*p,1) for p in points)+struct.pack('<3f',0,1,0)
    for face in faces:
        data+=struct.pack('<I',len(face))
        data+=b''.join(struct.pack('<IIff',i,0,0,0) for i in [*face,*([0]*(4-len(face)))])
        data+=struct.pack('<I',0)+b'road.tga\0road.rvmat\0'
    return data+b'TAGG\x01#EndOfFile#\0'+struct.pack('<If',0,resolution)

class CurvedRoadSourceTests(unittest.TestCase):
    def test_exterior_exact(self):
        ring,proof=builder.curved_footprint(model())
        self.assertEqual(ring,[(x,z) for x,_,z in POINTS]+[(0,0)])
        self.assertEqual(proof['faceCount'],4)
        self.assertEqual(proof['boundaryVertexCount'],6)
        self.assertEqual(proof['areaM2'],abs(builder.signed_area(ring[:-1])))
        self.assertEqual(proof['resolution'],0.0)
        self.assertEqual(builder.transform_segment([(1,2),(1,2)],100,200,90),[[101,202],[101,202]])
    def test_reject_malformed_or_unsupported(self):
        fixtures=[
            model()[:-4],
            b'ODOL'+model()[4:],
            model(resolution=1e13),
            model(faces=[(0,1,9),*FACES[1:]]),
            model(faces=[(0,2,1),*FACES[1:]]), # same orientation on internal edge
            model(faces=[*FACES,FACES[0]]),   # duplicate/nonmanifold face
            model(faces=FACES[:-1]),          # orphan vertex
            model(points=[(0,1,0),*POINTS[1:]]),  # nonplanar
            model(points=[POINTS[1],*POINTS[1:]]), # duplicate projection
            model(points=[(0,0,0),(3,0,0),(1,0,4),(4,0,5),(4,0,2),(0,0,2)]), # crossed outline
        ]
        for raw in fixtures:
            with self.subTest(raw_len=len(raw)):
                self.assertIsNone(builder.curved_footprint(raw))

if __name__=='__main__':
    unittest.main()
