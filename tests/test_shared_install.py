import json,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch,MagicMock
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import install_test_server as installer

class SharedInstallTests(unittest.TestCase):
    def test_stopped_and_staged_installs_preserve_other_projects(self):
        for running in (False,True):
            with self.subTest(running=running),tempfile.TemporaryDirectory() as directory:
                project=Path(directory)/'Farmstead Feast';work=Path(directory)/'Test Server/server'
                for folder in [project/'config',project/'dist',work/'plugins',work/'visual-world/datapacks']:
                    folder.mkdir(parents=True,exist_ok=True)
                (project/'project.json').write_text(json.dumps({'version':'test'}))
                (project/'config/cnk-source.json').write_text(json.dumps({'packs':{'data':{'path':'base-data.zip'},'resource':{'path':'base-resource.zip'}}}))
                (project/'base-data.zip').write_bytes(b'base-data');(project/'base-resource.zip').write_bytes(b'base-resource')
                for suffix in ['Paper-26.3.jar','Data-Pack.zip','Resource-Pack.zip']:
                    (project/'dist'/('Farmstead-Feast-test-'+suffix)).write_bytes(suffix.encode())
                properties=work/'server.properties';properties.write_text('unchanged')
                other=work/'plugins/Other.jar';other.write_bytes(b'other')
                probe=MagicMock();probe.__enter__.return_value.connect_ex.return_value=0 if running else 1
                with patch.object(installer,'ROOT',project),patch.object(installer,'require_tested_bundle'),patch.object(installer.socket,'socket',return_value=probe),patch.object(installer.sys,'argv',['installer']):
                    installer.main()
                destination=work/'pending-update' if running else work
                self.assertEqual((destination/'plugins/FarmsteadFeast.jar').read_bytes(),b'Paper-26.3.jar')
                self.assertEqual((destination/'plugins/ResourcePackManager/mixer/20-farmstead-feast.zip').read_bytes(),b'Resource-Pack.zip')
                self.assertEqual((destination/'plugins/ResourcePackManager/mixer/10-crop-and-kettle.zip').read_bytes(),b'base-resource')
                self.assertEqual(other.read_bytes(),b'other');self.assertEqual(properties.read_text(),'unchanged')
                if running:self.assertFalse((work/'plugins/FarmsteadFeast.jar').exists())
