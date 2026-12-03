"""Fixtures only; never enter the published study population."""
import hashlib
import tempfile
import unittest
from pathlib import Path
from pipeline.design import OUTSIDE, design_estimates
from pipeline.metrics import classification
from pipeline.evidence import check_evidence
from pipeline.spatial import completeness
from pipeline.evaluate import sample_and_evaluate,write_csv,REFERENCE_FIELDS
from unittest.mock import patch
from shapely.geometry import Polygon

class FinalizationTests(unittest.TestCase):
    def test_outside_class_retains_commission_error(self):
        result=classification([('Pendidikan','Pendidikan'),(OUTSIDE,'Pendidikan')],['Pendidikan',OUTSIDE])
        self.assertEqual(result['n'],2)
        self.assertEqual(result['oa'],.5)
        self.assertEqual(result['matrix'][1][0],1)

    def test_design_weighting_differs_from_unweighted_sample(self):
        rows=[{'category':'a','reference_class':ref,'stratum_N':90,'stratum_n':2} for ref in ['a','a']]
        rows += [{'category':'b','reference_class':ref,'stratum_N':10,'stratum_n':2} for ref in ['a','b']]
        result=design_estimates(rows,['a','b',OUTSIDE],'classification',99)
        self.assertAlmostEqual(result['estimate']['oa'],.95)
        self.assertAlmostEqual(sum(map(sum,result['estimate']['matrix'])),100)
        self.assertEqual(result,design_estimates(rows,['a','b',OUTSIDE],'classification',99))
        self.assertGreater(result['oa_standard_error_fpc'],0)

    def test_nonresponse_blocks_population_claim(self):
        rows=[{'category':'a','stratum_N':10,'stratum_n':2,'reference_class':'a'},
              {'category':'a','stratum_N':10,'stratum_n':2}]
        result=design_estimates(rows,['a'],'classification',99)
        self.assertEqual(result['validated'],1)
        self.assertIsNone(result['estimate'])

    def test_weighted_position_uses_squared_errors(self):
        rows=[{'category':'a','stratum_N':90,'stratum_n':2,'dx_m':0,'dy_m':0} for _ in range(2)]
        rows += [{'category':'b','stratum_N':10,'stratum_n':2,'dx_m':3,'dy_m':4} for _ in range(2)]
        result=design_estimates(rows,['a','b'],'position',99)
        self.assertAlmostEqual(result['estimate']['rmse_2d'],2.5**.5)
        self.assertAlmostEqual(result['estimate']['mean_dx'],.3)

    def test_local_survey_hash_and_path_guard(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder); (root/'survey.txt').write_bytes(b'test fixture')
            row={'evidence_file':'survey.txt','evidence_sha256':hashlib.sha256(b'test fixture').hexdigest(),
                 'evidence_kind':'field_survey','survey_method':'fixture','instrument_id':'fixture',
                 'source_crs':'EPSG:4326','point_definition':'fixture'}
            self.assertEqual(check_evidence(row,root),[])
            self.assertTrue(check_evidence(row|{'evidence_sha256':'0'*64},root))
            self.assertTrue(check_evidence(row|{'evidence_file':'../survey.txt'},root))
            self.assertTrue(check_evidence(row|{'source_url':'https://www.openstreetmap.org/node/1'},root))

    def test_reference_pipeline_accepts_outside_without_dropping_error(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder); (root/'proof.txt').write_bytes(b'UNIT TEST ONLY')
            observation=dict.fromkeys(REFERENCE_FIELDS,'')|{'kind':'classification','id':'way/1','reference_class':OUTSIDE,
                'source_url':'https://example.org/fixture','source_date':'2026-01-01','independent':'yes','temporal_match':'yes',
                'reviewer':'UNIT TEST','decision':'accepted','notes':'UNIT TEST ONLY','evidence_kind':'official_document',
                'evidence_file':'proof.txt','evidence_sha256':hashlib.sha256(b'UNIT TEST ONLY').hexdigest()}
            record={'id':'way/1','category':'Pendidikan','name':'UNIT TEST ONLY','geometry_type':'Polygon',
                    'geometry':Polygon([(0,0),(1,0),(1,1),(0,0)]),'source_url':'https://www.openstreetmap.org/way/1'}
            write_csv(root/'observations.csv',[observation],REFERENCE_FIELDS)
            with patch('pipeline.evaluate.REF',root),patch('pipeline.evaluate.OUT',root):result=sample_and_evaluate([record])
            self.assertEqual(result['references']['accepted'],1)
            self.assertEqual(result['classification']['oa'],0)
            self.assertEqual(result['classification']['matrix'][-1][0],1)

    def test_completeness_does_not_hide_missing_names(self):
        rows=[{'name':'A','category':'Pendidikan','tags':{'name':'A','amenity':'school'}},
              {'name':'','category':'Pendidikan','tags':{'amenity':'school'}}]
        result=completeness(rows)
        self.assertEqual(result['ratio_pct'],75)
        self.assertEqual(result['name_ratio_pct'],50)
        self.assertEqual(result['decision'],'Belum memenuhi per atribut wajib')

if __name__=='__main__':unittest.main()
