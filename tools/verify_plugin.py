"""Run native Paper recipe checks in an isolated disposable test server."""
import hashlib,json,os,shutil,subprocess,zipfile,queue,threading,time,sys
from pathlib import Path
from catalog import ROOT,read_json,write_json
from validation import pack_digest


def main():
    probe='--reload-probe' in sys.argv
    harness='ReloadChecks' if probe else 'RecipeChecks'
    report_name='reload-runtime-tests' if probe else 'paper-runtime-tests'
    report_dir=ROOT/('.cache/diagnostic-paper' if '--diagnostic' in sys.argv else 'reports');report_dir.mkdir(parents=True,exist_ok=True)
    source=Path(os.environ.get('FARMSTEAD_FEAST_PAPER_HOME',ROOT/'.cache/paper-265/server'))
    work=ROOT/'.cache/paper-recipe-test';work.mkdir(parents=True,exist_ok=True)
    # Preserve previous runs; partially generated 26.3 worlds cannot be reused.
    world='validation-'+str(time.time_ns())
    for name in ['libraries','versions','cache']:
        if (source/name).exists():shutil.copytree(source/name,work/name,dirs_exist_ok=True)
    if (source/'config').exists():shutil.copytree(source/'config',work/'config',dirs_exist_ok=True)
    if 'eula=true' not in (source/'eula.txt').read_text().lower():raise RuntimeError('Existing local Paper test EULA acceptance is required')
    shutil.copy2(source/'eula.txt',work/'eula.txt')
    (work/'server.properties').write_text('server-ip=127.0.0.1\nserver-port=0\nonline-mode=false\nspawn-protection=0\nview-distance=2\nsimulation-distance=2\nmax-tick-time=120000\npause-when-empty-seconds=-1\nallow-nether=false\nlevel-type=minecraft:flat\ngenerator-settings={"layers":[{"block":"minecraft:bedrock","height":1}],"biome":"minecraft:plains"}\n',encoding='utf-8')
    with (work/'server.properties').open('a',encoding='utf-8') as config:config.write('level-name='+world+'\n')
    (work/'bukkit.yml').write_text('settings:\n  allow-end: false\n')
    libraries=sorted((source/'libraries').rglob('*.jar'))+sorted((source/'versions').rglob('*.jar'))
    classes=ROOT/'.cache/paper-check-classes';classes.mkdir(parents=True,exist_ok=True)
    args=['--release','25','-encoding','UTF-8','-classpath',os.pathsep.join(str(p.resolve()).replace('\\','/') for p in libraries),'-d',str(classes).replace('\\','/'),str(ROOT/('tests/paper/'+harness+'.java')).replace('\\','/')]
    argfile=ROOT/'.cache/paper-check-javac.args';argfile.write_text('\n'.join('"'+v+'"' for v in args)+'\n',encoding='utf-8')
    subprocess.run(['javac','@'+str(argfile)],check=True)
    plugins=work/'plugins';plugins.mkdir(exist_ok=True)
    version=read_json(ROOT/'project.json')['version'];artifact=Path(os.environ.get('FARMSTEAD_FEAST_PLUGIN_JAR',ROOT/f'dist/Farmstead-Feast-{version}-Paper-26.3.jar'))
    shutil.copy2(artifact,plugins/'FarmsteadFeast.jar')
    with zipfile.ZipFile(plugins/'RecipeChecks.jar','w',zipfile.ZIP_DEFLATED) as z:
        z.writestr('META-INF/MANIFEST.MF','Manifest-Version: 1.0\npaperweight-mappings-namespace: mojang\n\n')
        z.writestr('plugin.yml',f"name: FarmsteadRecipeChecks\nmain: io.farmsteadfeast.tests.{harness}\nversion: '1'\napi-version: '26.3'\ndepend: [FarmsteadFeast]\n")
        for p in classes.rglob('*.class'):z.write(p,p.relative_to(classes).as_posix())
    packs=work/world/'datapacks';packs.mkdir(parents=True,exist_ok=True)
    shutil.copy2(ROOT/f'dist/Farmstead-Feast-{version}-Data-Pack.zip',packs/'02-farmstead-feast.zip')
    if probe:
        with zipfile.ZipFile(packs/'00-reload-progress-fixture.zip','w',zipfile.ZIP_DEFLATED) as z:
            z.writestr('pack.mcmeta',json.dumps({'pack':{'min_format':[121,0],'max_format':[121,0],'description':'Private reload progress regression fixture'}}))
            for i in range(1500):z.writestr(f'data/farmstead_reload_probe/advancement/entry_{i}.json',json.dumps({'criteria':{'saved':{'trigger':'minecraft:impossible'}}}))
    base=ROOT/'.cache/compiled-cnk/data-pack'
    with zipfile.ZipFile(packs/'01-crop-and-kettle.zip','w',zipfile.ZIP_DEFLATED) as z:
        for p in base.rglob('*'):
            if p.is_file():z.write(p,p.relative_to(base))
    launcher=Path(os.environ.get('FARMSTEAD_FEAST_PAPER_JAR',source.parent/'paper-26.3-265.jar'))
    result_path=work/'paper-tests.json'
    if result_path.exists():result_path.unlink()
    print('Starting isolated Paper 26.3 native-recipe validation',flush=True)
    proc=subprocess.Popen(['java','-Xms512M','-Xmx1500M','-jar',str(launcher.resolve()),'nogui'],cwd=work,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf-8',errors='replace')
    log=[];output=queue.Queue();deadline=time.monotonic()+300;stop_at=None
    def collect():
        for line in proc.stdout:output.put(line)
    reader=threading.Thread(target=collect,daemon=True);reader.start()
    while proc.poll() is None or reader.is_alive() or not output.empty():
        try:line=output.get(timeout=1)
        except queue.Empty:line=None
        if line is not None:
            log.append(line.rstrip())
            if any(v in line for v in ['Farmstead','FF_PAPER','Exception','ERROR','Done (']):print(line.rstrip(),flush=True)
            if not probe and '[FarmsteadFeast] Disabling FarmsteadFeast' in line and not any('FF_PAPER_COMPLETE passed' in v for v in log):deadline=0
        if proc.poll() is None and time.monotonic()>deadline and stop_at is None:
            print('Stopping isolated test server: startup failed or validation exceeded five minutes.',flush=True)
            try:proc.stdin.write('stop\n');proc.stdin.flush()
            except (BrokenPipeError,OSError):pass
            stop_at=time.monotonic()
        if stop_at is not None and proc.poll() is None and time.monotonic()-stop_at>15:proc.terminate()
    reader.join(timeout=2)
    code=proc.wait();(report_dir/(report_name+'.log')).write_text('\n'.join(log)+'\n',encoding='utf-8')
    result=read_json(work/'paper-tests.json') if (work/'paper-tests.json').exists() else {'status':'failed','checks':0}
    result.update(exit_code=code,test_harness_sha256=hashlib.sha256((plugins/'RecipeChecks.jar').read_bytes()).hexdigest(),plugin_sha256=hashlib.sha256((plugins/'FarmsteadFeast.jar').read_bytes()).hexdigest(),data_pack_content_sha256=pack_digest(packs/'02-farmstead-feast.zip'),limitations=['Native player probes capture real dialog/inventory/feedback packets; no rendered client. Real mouse/keyboard, shift-drag, multiplayer, reconnect and resource-pack rendering acceptance remain pending.'])
    errors=[line for line in log if ('Could not pass event ' in line and ' to FarmsteadFeast v' in line) or ('for FarmsteadFeast v' in line and 'generated an exception' in line) or 'Error occurred while enabling FarmsteadFeast v' in line or 'Cannot update chunk status for entity ' in line or 'is currently prevented from being removed from the world' in line]
    errors.extend(line for line in log if 'EntityDataAccessor] Serialization errors:' in line)
    errors.extend(line for line in log if 'java.util.NoSuchElementException: packet_handler' in line)
    if any('FF_SHOULD_BE_SILENT' in line for line in log):errors.append('Automated command success feedback leaked into console/admin output')
    result['runtime_plugin_errors']=list(dict.fromkeys(errors))
    result['cnk_data_pack_content_sha256']=pack_digest(packs/'01-crop-and-kettle.zip')
    result['cnk_release']=read_json(ROOT/'config/cnk-source.json')
    result['paper_version']=next((line for line in log if 'This server is running Paper version ' in line),'Unknown')
    result['paper_launcher_sha256']=hashlib.sha256(launcher.read_bytes()).hexdigest()
    if errors:result['status']='failed'
    if code!=0 or not any('FF_PAPER_COMPLETE passed' in v for v in log):result['status']='failed'
    if result['checks']==0 and any('Unable to establish loopback connection' in v for v in log):
        result.update(status='blocked_environment',blocker='The execution sandbox denies the loopback selector connection required by Paper before plugin enable. No plugin assertions ran.')
    write_json(report_dir/(report_name+'.json'),result);print(json.dumps(result),flush=True)
    if result['status']!='passed':raise SystemExit(1)


if __name__=='__main__':main()
