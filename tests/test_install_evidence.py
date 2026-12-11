import hashlib,json,sys,tempfile,unittest,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from install_test_server import require_tested_bundle
from validation import pack_digest


class InstallEvidenceTests(unittest.TestCase):
    def test_install_rejects_stale_or_failed_evidence_before_touching_server(self):
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary);(root/'dist').mkdir();(root/'reports').mkdir()
            for name in ['Data-Pack','Resource-Pack']:
                with zipfile.ZipFile(root/f'dist/Farmstead-Feast-test-{name}.zip','w') as archive:archive.writestr('pack.mcmeta',name)
            jar=root/'dist/Farmstead-Feast-test-Paper-26.3.jar';jar.write_bytes(b'plugin')
            (root/'config').mkdir()
            selection={'packs':{kind:{'path':f'dist/Farmstead-Feast-test-{name}.zip','sha256':hashlib.sha256((root/f'dist/Farmstead-Feast-test-{name}.zip').read_bytes()).hexdigest()} for kind,name in [('data','Data-Pack'),('resource','Resource-Pack')]}}
            (root/'config/cnk-source.json').write_text(json.dumps(selection))
            data=pack_digest(root/'dist/Farmstead-Feast-test-Data-Pack.zip');resources=pack_digest(root/'dist/Farmstead-Feast-test-Resource-Pack.zip')
            reports={name:{'status':'passed','data_pack_content_sha256':data} for name in ['paper-runtime-tests.json','reload-runtime-tests.json','crop-runtime-tests.json','unit-tests.json']}
            reports['paper-runtime-tests.json']['cnk_data_pack_content_sha256']=data
            reports['paper-runtime-tests.json']['plugin_sha256']=hashlib.sha256(jar.read_bytes()).hexdigest()
            reports['reload-runtime-tests.json'].update(plugin_sha256=hashlib.sha256(jar.read_bytes()).hexdigest(),cnk_data_pack_content_sha256=data)
            reports['unit-tests.json']['resource_pack_content_sha256']=resources
            def write():
                for name,report in reports.items():(root/'reports'/name).write_text(json.dumps(report),encoding='utf-8')
            write();require_tested_bundle(root,'test')
            for filename,key,value in [('reload-runtime-tests.json','status','failed'),('reload-runtime-tests.json','plugin_sha256','stale'),('reload-runtime-tests.json','cnk_data_pack_content_sha256','stale'),('paper-runtime-tests.json','cnk_data_pack_content_sha256','stale'),('paper-runtime-tests.json','plugin_sha256','stale'),('unit-tests.json','resource_pack_content_sha256','stale'),('crop-runtime-tests.json','status','failed'),('paper-runtime-tests.json','runtime_plugin_errors',['error'])]:
                old=reports[filename].get(key);reports[filename][key]=value;write()
                with self.assertRaises(RuntimeError):require_tested_bundle(root,'test')
                if old is None:reports[filename].pop(key)
                else:reports[filename][key]=old
            write();require_tested_bundle(root,'test')
