"""Exercise native JSON item decoding without a network listener."""
import os,subprocess,zipfile
from catalog import ROOT,write_json


def main():
    server=ROOT/'.cache/crop-test-server'
    with zipfile.ZipFile(server/'server.jar') as bundle:
        dependencies=[line.split('\t')[2] for line in bundle.read('META-INF/libraries.list').decode().splitlines() if line]
    jars=[server/'versions/26.3/server-26.3.jar']+[server/'libraries'/path for path in dependencies]
    classes=ROOT/'.cache/manifest-codec-classes';classes.mkdir(parents=True,exist_ok=True)
    classpath=os.pathsep.join(str(p.resolve()) for p in jars)
    source=ROOT/'tests/paper/ManifestCodecChecks.java'
    args=['--release','25','-encoding','UTF-8','-classpath',classpath,'-d',str(classes),str(source)]
    argfile=ROOT/'.cache/manifest-codec-javac.args';argfile.write_text('\n'.join('"'+v.replace('\\','/')+'"' for v in args))
    subprocess.run(['javac','@'+str(argfile)],check=True)
    result=subprocess.run(['java','-cp',str(classes)+os.pathsep+classpath,'io.farmsteadfeast.tests.ManifestCodecChecks',str(ROOT/'plugin/src/main/resources/recipes.json')],cwd=ROOT/'.cache',text=True,encoding='utf-8',errors='replace',capture_output=True)
    log=result.stdout+result.stderr;(ROOT/'reports/manifest-codec-tests.log').write_text(log,encoding='utf-8')
    lines=[line for line in log.splitlines() if 'FF_CODEC' in line]
    print('\n'.join(lines[-30:]))
    write_json(ROOT/'reports/manifest-codec-tests.json',{'status':'passed' if result.returncode==0 else 'failed','exit_code':result.returncode,'results':lines,'scope':'Actual target JSON DataComponentPatch codec; full ItemStack construction requires loaded data-bound item defaults. Custom dynamic jukebox songs require a loaded datapack/server and are reported separately.'})
    if result.returncode:print(log[-4000:]);raise SystemExit(1)


if __name__=='__main__':main()
