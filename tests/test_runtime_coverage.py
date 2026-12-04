import sys,json,hashlib,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import coverage as source_coverage


class RuntimeCoverageTests(unittest.TestCase):
    def test_only_source_mod_loaded_conditions_exclude_optional_integration(self):
        import catalog
        rows=[row for row in catalog.inventory()['recipes'] if row['id'].startswith('farmersdelight:integration/')]
        self.assertEqual(29,len(rows))
        for row in rows:
            source=catalog.read_json(catalog.FD/row['source'])
            conditions=source.get('neoforge:conditions',[])
            self.assertTrue(conditions,row['id'])
            self.assertTrue(all(condition['type']=='neoforge:mod_loaded' and condition['modid'] in {'create','immersiveengineering','silentgear'} for condition in conditions),row['id'])
        food={'implemented_pot_recipes':[],'cutting':{'implemented':[],'retained_cnk_with_secondary_outputs':[],'pending':[]},'materials':{'implemented':[],'pending':[]},'assembly':{'implemented':[],'pending':[]},'pan':{'recipes':[]},'recipe_decisions':[]}
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);(root/'reports').mkdir()
            with patch.object(source_coverage,'ROOT',root),patch.object(source_coverage,'inventory',return_value={'recipes':rows+[{'id':'farmersdelight:core_missing','type':'minecraft:crafting_shapeless'}]}):
                source_coverage.recipe_coverage(food)
            report=json.loads((root/'reports/recipe-coverage.json').read_text(encoding='utf-8'))
            self.assertEqual({'not_applicable_optional_integration':29,'pending':1},report['counts'])
            self.assertEqual(1,report['applicable_core_recipes']);self.assertEqual(1,report['remaining_applicable_recipes'])
    def test_companion_coverage_requires_current_artifacts_and_per_recipe_evidence(self):
        identifier='farmersdelight:example'
        food={'implemented_pot_recipes':[],'cutting':{'implemented':[],'retained_cnk_with_secondary_outputs':[],'pending':[]},
            'materials':{'implemented':[],'pending':[]},'assembly':{'implemented':[],'pending':[]},'pan':{'recipes':[]},'recipe_decisions':[],
            'paper_recipes':{'implemented':[{'source_recipe':identifier}]}}
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);(root/'reports').mkdir();(root/'dist').mkdir();(root/'project.json').write_text('{"version":"1"}')
            (root/'dist/Farmstead-Feast-1-Paper-26.3.jar').write_bytes(b'current jar');(root/'dist/Farmstead-Feast-1-Data-Pack.zip').touch()
            runtime={'status':'passed','plugin_sha256':'stale','data_pack_content_sha256':'current pack','validated_source_recipes':[identifier]}
            with patch.object(source_coverage,'ROOT',root),patch.object(source_coverage,'inventory',return_value={'recipes':[{'id':identifier,'type':'minecraft:crafting_shapeless'}]}),patch.object(source_coverage,'pack_digest',return_value='current pack'):
                def verdict():
                    (root/'reports/paper-runtime-tests.json').write_text(json.dumps(runtime));source_coverage.recipe_coverage(food)
                    return json.loads((root/'reports/recipe-coverage.json').read_text())['recipes'][0]['status']
                self.assertEqual('companion_definition',verdict())
                runtime['plugin_sha256']=hashlib.sha256(b'current jar').hexdigest()
                self.assertEqual('implemented_recipe',verdict())
                runtime['validated_source_recipes']=[]
                self.assertEqual('companion_definition',verdict())
                runtime['validated_source_recipes']=[identifier];runtime['data_pack_content_sha256']='stale pack'
                self.assertEqual('companion_definition',verdict())
