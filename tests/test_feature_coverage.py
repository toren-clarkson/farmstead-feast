import sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from features import GROUPS
from catalog import FD


class FeatureCoverageTests(unittest.TestCase):
    def test_every_source_behavior_has_an_explicit_system(self):
        names=[name for classes,_,_ in GROUPS.values() for name in classes.split()]
        self.assertEqual(len(names),len(set(names)))
        source=FD/'src/main/java/vectorwing/farmersdelight/common'
        actual={path.stem for folder in ['block','item','effect','event','mixin'] for path in (source/folder).rglob('*.java') if path.stem!='package-info'}
        self.assertEqual(actual,set(names))
        for _,owners,behavior in GROUPS.values():
            self.assertTrue(behavior)
            for owner in owners.split():self.assertTrue((ROOT/owner).is_file(),owner)
