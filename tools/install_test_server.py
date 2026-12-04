"""Install a built checkpoint in the persistent local test world."""
import hashlib,json,re,shutil,zipfile,socket,sys
from catalog import ROOT
from nbt_codec import read,encode
from validation import pack_digest


def require_tested_bundle(root,version):
    data=pack_digest(root/f'dist/Farmstead-Feast-{version}-Data-Pack.zip')
    resources=pack_digest(root/f'dist/Farmstead-Feast-{version}-Resource-Pack.zip')
    jar=hashlib.sha256((root/f'dist/Farmstead-Feast-{version}-Paper-26.3.jar').read_bytes()).hexdigest()
    for filename in ['paper-runtime-tests.json','crop-runtime-tests.json','unit-tests.json']:
        report=json.loads((root/'reports'/filename).read_text(encoding='utf-8'))
        if report.get('status')!='passed' or report.get('data_pack_content_sha256')!=data:raise RuntimeError('Matching passed validation is required: '+filename)
        if filename=='paper-runtime-tests.json' and (report.get('plugin_sha256')!=jar or report.get('runtime_plugin_errors')):raise RuntimeError('The Paper test must pass against this exact plugin JAR')
        if filename=='unit-tests.json' and report.get('resource_pack_content_sha256')!=resources:raise RuntimeError('The asset tests must pass against this exact resource pack')


def repair_test_player(work):
    path=work/'visual-world/players/data/b02f56c2-d195-3e31-a19f-dc2506563e92.dat'
    if not path.exists():return False
    raw=path.read_bytes();name,root=read(raw)
    attributes=root.value.get('attributes')
    if attributes is None:return False
    for attribute in attributes.value[1]:
        fields=attribute.value
        if fields.get('id') is not None and fields['id'].value=='minecraft:block_break_speed' and fields.get('base') is not None and fields['base'].value==100:
            backup=path.with_suffix('.dat.before-mining-speed-fix')
            if not backup.exists():shutil.copy2(path,backup)
            fields['base'].value=1.0
            temporary=path.with_suffix('.dat.mining-speed-tmp')
            temporary.write_bytes(encode(name,root,compressed=raw[:2]==b'\x1f\x8b'));temporary.replace(path)
            print('Restored Theplatecrafter local-test mining speed from 100 to 1; preserved a player-data backup.')
            return True
    return False

def main():
    version=json.loads((ROOT/'project.json').read_text(encoding='utf-8'))['version']
    require_tested_bundle(ROOT,version)
    work=ROOT/'.cache/client-validation'
    if not (work/'server.properties').exists():raise RuntimeError('Local test server has not been initialized')
    with socket.socket() as probe:
        probe.settimeout(1)
        running=probe.connect_ex(('127.0.0.1',25591))==0
    if running and '--require-stopped' in sys.argv:
        raise SystemExit('The test server is already running. Type stop in its window before starting it again.')
    destination=work/'pending-update' if running else work
    destination.mkdir(exist_ok=True)
    for source,target in [(f'Farmstead-Feast-{version}-Paper-26.3.jar','plugins/FarmsteadFeast.jar'),(f'Farmstead-Feast-{version}-Data-Pack.zip','visual-world/datapacks/02-farmstead-feast.zip')]:
        src=ROOT/'dist'/source;dst=destination/target
        dst.parent.mkdir(parents=True,exist_ok=True)
        if not dst.exists() or src.read_bytes()!=dst.read_bytes():shutil.copy2(src,dst)
    pack=destination/'Resource-Pack.zip' if running else ROOT/'.cache/client-assets/validation.zip'
    files={}
    for folder in [ROOT/'.cache/compiled-cnk/resource-pack']:
        for p in folder.rglob('*'):
            if p.is_file():files[p.relative_to(folder).as_posix()]=p.read_bytes()
    # Serve the exact validated archive; the working build tree may have changed.
    with zipfile.ZipFile(ROOT/f'dist/Farmstead-Feast-{version}-Resource-Pack.zip') as addon:
        files.update({name:addon.read(name) for name in addon.namelist()})
    with zipfile.ZipFile(pack,'w',zipfile.ZIP_DEFLATED) as z:
        for name,payload in sorted(files.items()):z.writestr(name,payload)
    with zipfile.ZipFile(pack) as z:assert z.testzip() is None
    if running:
        print('Staged '+version+' in '+str(destination)+'. Stop the server, launch Start Test Server.cmd and reconnect to apply it.')
        return
    repair_test_player(work)
    properties=work/'server.properties';text=properties.read_text(encoding='utf-8')
    text=re.sub(r'^resource-pack-sha1=.*$', 'resource-pack-sha1='+hashlib.sha1(pack.read_bytes()).hexdigest(),text,flags=re.M)
    properties.write_text(text,encoding='utf-8')
    print('Installed '+version+' in local test server. Restart the server and reconnect Minecraft after updates.')

if __name__=='__main__':main()
