import sys,hashlib,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from status import verified_features


class EvidenceTests(unittest.TestCase):
    def test_feature_promotion_requires_passed_matching_jar_and_data(self):
        with tempfile.TemporaryDirectory() as folder:
            artifact=Path(folder)/'plugin.jar';artifact.write_bytes(b'tested-plugin')
            report={'status':'passed','plugin_sha256':hashlib.sha256(artifact.read_bytes()).hexdigest(),'data_pack_content_sha256':'tested-data','validated_features':['wild-patches']}
            self.assertEqual(['wild-patches'],verified_features(report,artifact,'tested-data'))
            for key,value in [('status','failed'),('plugin_sha256','stale'),('data_pack_content_sha256','stale')]:
                changed=report|{key:value};self.assertEqual([],verified_features(changed,artifact,'tested-data'))
            artifact.unlink();self.assertEqual([],verified_features(report,artifact,'tested-data'))
