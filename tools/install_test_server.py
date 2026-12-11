"""Install a built checkpoint in the persistent local test world."""
import hashlib,json,re,shutil,zipfile,socket,sys
from catalog import ROOT
from nbt_codec import read,encode
from validation import pack_digest


def require_tested_bundle(root,version):
    cnk=json.loads((root/'config/cnk-source.json').read_text(encoding='utf-8'))
    for entry in cnk['packs'].values():
        if hashlib.sha256((root/entry['path']).read_bytes()).hexdigest()!=entry['sha256']:raise RuntimeError('Pinned CNK archive hash mismatch')
    cnk_data=pack_digest(root/cnk['packs']['data']['path'])
    data=pack_digest(root/f'dist/Farmstead-Feast-{version}-Data-Pack.zip')
    resources=pack_digest(root/f'dist/Farmstead-Feast-{version}-Resource-Pack.zip')
    jar=hashlib.sha256((root/f'dist/Farmstead-Feast-{version}-Paper-26.3.jar').read_bytes()).hexdigest()
    for filename in ['paper-runtime-tests.json','reload-runtime-tests.json','crop-runtime-tests.json','unit-tests.json']:
        report=json.loads((root/'reports'/filename).read_text(encoding='utf-8'))
        if report.get('status')!='passed' or report.get('data_pack_content_sha256')!=data:raise RuntimeError('Matching passed validation is required: '+filename)
        if filename in ['paper-runtime-tests.json','reload-runtime-tests.json'] and (report.get('plugin_sha256')!=jar or report.get('runtime_plugin_errors')):raise RuntimeError('The Paper test must pass against this exact plugin JAR')
        if filename in ['paper-runtime-tests.json','reload-runtime-tests.json'] and report.get('cnk_data_pack_content_sha256')!=cnk_data:raise RuntimeError('The Paper test must pass against this exact CNK base pack')
        if filename=='unit-tests.json' and report.get('resource_pack_content_sha256')!=resources:raise RuntimeError('The asset tests must pass against this exact resource pack')



def combined_resources(pack, sources):
    """Reuse a verified merge; publish a complete ZIP only after validation."""
    inputs=[hashlib.sha256(path.read_bytes()).hexdigest() for path in sources]
    receipt=pack.with_suffix(pack.suffix+'.json')
    if pack.exists() and receipt.exists():
        try:
            cached=json.loads(receipt.read_text(encoding='utf-8'))
            if cached.get('inputs')==inputs and cached.get('sha256')==hashlib.sha256(pack.read_bytes()).hexdigest():
                return False
        except (ValueError,OSError):
            pass
    pack.parent.mkdir(parents=True,exist_ok=True)
    temporary=pack.with_suffix(pack.suffix+'.tmp')
    try:
        with zipfile.ZipFile(temporary,'w',zipfile.ZIP_DEFLATED) as output:
            with zipfile.ZipFile(sources[0]) as base,zipfile.ZipFile(sources[1]) as addon:
                names=set(base.namelist())|set(addon.namelist())
                for name in sorted(names):
                    if not name.endswith('/'):
                        output.writestr(name,(addon if name in addon.NameToInfo else base).read(name))
        with zipfile.ZipFile(temporary) as check:
            if check.testzip() is not None:raise RuntimeError('Combined resource pack failed CRC validation')
        digest=hashlib.sha256(temporary.read_bytes()).hexdigest()
        temporary.replace(pack)
        receipt.write_text(json.dumps({'inputs':inputs,'sha256':digest})+'\n',encoding='utf-8')
    finally:
        temporary.unlink(missing_ok=True)
    return True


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
    cnk=json.loads((ROOT/'config/cnk-source.json').read_text(encoding='utf-8'))
    base=destination/'visual-world/datapacks/01-crop-and-kettle.zip'
    base.parent.mkdir(parents=True,exist_ok=True)
    shutil.copy2(ROOT/cnk['packs']['data']['path'],base)
    for source,target in [(f'Farmstead-Feast-{version}-Paper-26.3.jar','plugins/FarmsteadFeast.jar'),(f'Farmstead-Feast-{version}-Data-Pack.zip','visual-world/datapacks/02-farmstead-feast.zip')]:
        src=ROOT/'dist'/source;dst=destination/target
        dst.parent.mkdir(parents=True,exist_ok=True)
        if not dst.exists() or src.read_bytes()!=dst.read_bytes():shutil.copy2(src,dst)
    pack=destination/'Resource-Pack.zip' if running else ROOT/'.cache/client-assets/validation.zip'
    combined_resources(pack,[ROOT/cnk['packs']['resource']['path'],ROOT/f'dist/Farmstead-Feast-{version}-Resource-Pack.zip'])
    if running:
        print('Staged '+version+' in '+str(destination)+'. Stop the server, launch Start Test Server.cmd and reconnect to apply it.')
        return
    repair_test_player(work)
    properties=work/'server.properties';text=properties.read_text(encoding='utf-8')
    text=re.sub(r'^resource-pack-sha1=.*$', 'resource-pack-sha1='+hashlib.sha1(pack.read_bytes()).hexdigest(),text,flags=re.M)
    properties.write_text(text,encoding='utf-8')
    print('Installed '+version+' in local test server. Restart the server and reconnect Minecraft after updates.')

if __name__=='__main__':main()
