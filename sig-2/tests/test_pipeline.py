"""Analytical fixtures are isolated tests, never published as research data."""
import unittest
import tempfile
import hashlib
from pathlib import Path
from unittest.mock import patch
from pipeline.metrics import classification, position, moran, stratified
from pipeline.spatial import osm_geometry, TO_UTM
from pipeline.evaluate import sample_and_evaluate, write_csv, REFERENCE_FIELDS
from pipeline.config import ROOT
from shapely.geometry import Point

class MetricsTests(unittest.TestCase):
    def test_teaching_confusion_matrix(self):
        matrix = [[45,5,0],[4,40,6],[1,4,45]]
        labels = ['a','b','c']
        pairs = [(labels[i],labels[j]) for i,row in enumerate(matrix) for j,n in enumerate(row) for _ in range(n)]
        result = classification(pairs, labels)
        self.assertAlmostEqual(result['oa'], 130/150)
        self.assertAlmostEqual(result['kappa'], .8)
        self.assertAlmostEqual(result['pa'][0], .9)
        self.assertAlmostEqual(result['ua'][1], 40/49)

    def test_empty_and_degenerate(self):
        self.assertIsNone(classification([], ['a','b'])['oa'])
        self.assertIsNone(classification([('a','a')], ['a','b'])['kappa'])
        self.assertIsNone(position([])['rmse_2d'])
        self.assertIsNone(moran([], [])['i'])

    def test_nonzero_residual_fixture(self):
        result = position([(3,4),(-3,-4)])
        self.assertEqual(result['rmse_x'],3)
        self.assertEqual(result['rmse_y'],4)
        self.assertEqual(result['rmse_2d'],5)
        self.assertAlmostEqual(result['ce90_estimate'],7.5875)
        self.assertEqual(result['p90_empirical'],5)
        self.assertEqual(result['bias_m'],0)
        self.assertLess(result['mean_dx_ci95'][0],0)

    def test_nonfinite_residual_rejected(self):
        with self.assertRaises(ValueError): position([(float('nan'),0)])

    def test_sampling_undersized_strata(self):
        records = [{'id':str(i),'category':'a' if i<2 else 'b'} for i in range(8)]
        sampled = stratified(records,6)
        self.assertEqual(sampled,stratified(list(reversed(records)),6))
        self.assertEqual(len({r['id'] for r in sampled}),6)
        self.assertEqual(sum(r['category']=='a' for r in sampled),2)
        self.assertEqual(len(stratified(records,100)),8)

    def test_moran_reproducible_and_constant(self):
        points=[(i,0) for i in range(8)]
        self.assertIsNone(moran(points,[1]*8)['i'])
        result=moran(points,list(range(8)),99)
        self.assertEqual(result,moran(points,list(range(8)),99))
        self.assertGreaterEqual(result['p_value'],.01)
        self.assertLessEqual(result['p_value'],1)

    def test_utm_central_meridian(self):
        x,y=TO_UTM(99,0)
        self.assertAlmostEqual(x,500000,places=5)
        self.assertAlmostEqual(y,0,places=5)

    def test_multipolygon_hole_with_island(self):
        def member(coords,role):
            return {'type':'way','role':role,'geometry':[{'lon':x,'lat':y} for x,y in coords]}
        outer=[(0,0),(10,0),(10,10),(0,10),(0,0)]
        hole=[(2,2),(8,2),(8,8),(2,8),(2,2)]
        island=[(4,4),(6,4),(6,6),(4,6),(4,4)]
        r={'type':'relation','tags':{'type':'multipolygon'},'members':[member(outer,'outer'),member(hole,'inner'),member(island,'outer')]}
        geometry=osm_geometry(r)
        self.assertTrue(geometry.is_valid)
        self.assertEqual(geometry.geom_type,'MultiPolygon')
        self.assertEqual(geometry.area,68)

    def test_open_way_never_fabricated_as_polygon(self):
        geometry=osm_geometry({'type':'way','geometry':[{'lon':0,'lat':0},{'lon':1,'lat':0},{'lon':1,'lat':1}]})
        self.assertEqual(geometry.geom_type,'LineString')

    def test_reference_gate_rejects_duplicates_osm_and_invalid_dates(self):
        (ROOT/'.qa').mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=ROOT/'.qa') as temp:
            directory=Path(temp)
            x,y=TO_UTM(98.67,3.59)
            record={'id':'fixture/1','category':'Pendidikan','name':'UNIT TEST ONLY', 'geometry_type':'Point',
                    'geometry':Point(98.67,3.59),'projected':Point(x,y),'source_url':'https://www.openstreetmap.org/node/1'}
            base=dict.fromkeys(REFERENCE_FIELDS,'')|{'kind':'position','id':'fixture/1','reference_lon':'98.67','reference_lat':'3.59',
                'accuracy_m':'.5','source_url':'https://example.org/independent-test-fixture','source_date':'2026-01-01',
                'independent':'yes','homologous':'yes','temporal_match':'yes','reviewer':'UNIT TEST','decision':'accepted','notes':'UNIT TEST fixture; never research data',
                'evidence_file':'fixture.txt','evidence_sha256':hashlib.sha256(b'UNIT TEST ONLY').hexdigest(),'evidence_kind':'official_document',
                'source_crs':'EPSG:4326','point_definition':'test physical marker','accuracy_definition':'test horizontal 95%'}
            (directory/'fixture.txt').write_bytes(b'UNIT TEST ONLY')
            with patch('pipeline.evaluate.REF',directory),patch('pipeline.evaluate.OUT',directory):
                write_csv(directory/'observations.csv',[base,base],REFERENCE_FIELDS)
                result=sample_and_evaluate([record.copy()])
                self.assertEqual(result['references']['accepted'],0)
                self.assertEqual(result['references']['rejected'],2)
                for invalid in [base|{'source_url':'https://www.openstreetmap.org/node/1'},base|{'source_date':'nonsense'},base|{'homologous':'no'},base|{'accuracy_m':'10'}]:
                    write_csv(directory/'observations.csv',[invalid],REFERENCE_FIELDS)
                    self.assertEqual(sample_and_evaluate([record.copy()])['position']['n'],0)
                write_csv(directory/'observations.csv',[base],REFERENCE_FIELDS)
                self.assertEqual(sample_and_evaluate([record.copy()])['position']['rmse_2d'],0)

if __name__ == '__main__':
    unittest.main(verbosity=2)
