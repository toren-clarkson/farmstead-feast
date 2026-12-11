import sys,tempfile,unittest,zipfile
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from install_test_server import combined_resources

class CombinedResourcesTests(unittest.TestCase):
    def test_merge_cache_invalidation_and_interrupted_rebuild(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);sources=[root/'base.zip',root/'addon.zip'];output=root/'combined.zip'
            def source(path,items):
                with zipfile.ZipFile(path,'w') as archive:
                    for name,value in items.items():archive.writestr(name,value)
            source(sources[0],{'base':'original','shared':'old'})
            source(sources[1],{'shared':'new','addon':'extra'})
            self.assertTrue(combined_resources(output,sources))
            with zipfile.ZipFile(output) as archive:
                self.assertEqual({'base':b'original','shared':b'new','addon':b'extra'},{name:archive.read(name) for name in archive.namelist()})
            stamp=output.stat().st_mtime_ns
            self.assertFalse(combined_resources(output,sources))
            self.assertEqual(stamp,output.stat().st_mtime_ns)
            output.write_bytes(b'corrupt')
            self.assertTrue(combined_resources(output,sources))
            preserved=output.read_bytes()
            source(sources[1],{'shared':'changed'})
            with patch.object(zipfile.ZipFile,'writestr',side_effect=KeyboardInterrupt):
                with self.assertRaises(KeyboardInterrupt):combined_resources(output,sources)
            self.assertEqual(preserved,output.read_bytes())
            self.assertFalse(output.with_suffix('.zip.tmp').exists())
            self.assertTrue(combined_resources(output,sources))
            with zipfile.ZipFile(output) as archive:self.assertEqual(b'changed',archive.read('shared'))
