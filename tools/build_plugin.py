"""Compile against a local Paper 26.3 distribution; never touch its live world."""
import os
import hashlib
import shutil
from pathlib import Path
import subprocess
import zipfile
from catalog import ROOT,read_json,write_json


def main():
    server=Path(os.environ.get('FARMSTEAD_FEAST_PAPER_HOME',ROOT/'.cache/paper-140/server'))
    libraries=sorted((server/'libraries').rglob('*.jar'))+sorted((server/'versions').rglob('*.jar'))
    if not any('paper-api-26.3' in str(p) for p in libraries):raise RuntimeError('FARMSTEAD_FEAST_PAPER_HOME must contain a Paper 26.3 distribution')
    classes=ROOT/'.cache/plugin-classes'
    if classes.resolve()!=ROOT.resolve()/'.cache/plugin-classes':raise RuntimeError('Refusing to clean a redirected compiler output directory')
    if classes.exists():shutil.rmtree(classes)
    classes.mkdir(parents=True)
    args=['--release','25','-encoding','UTF-8','-classpath',os.pathsep.join(str(p.resolve()).replace('\\','/') for p in libraries),'-d',str(classes.resolve()).replace('\\','/')]
    args.extend(str(p.resolve()).replace('\\','/') for p in sorted((ROOT/'plugin/src/main/java').rglob('*.java')))
    argfile=ROOT/'.cache/plugin-javac.args'
    argfile.write_text('\n'.join('"'+s.replace('"','\\"')+'"' for s in args)+'\n',encoding='utf-8')
    subprocess.run(['javac','@'+str(argfile)],cwd=ROOT,check=True)
    version=read_json(ROOT/'project.json')['version']
    destination=ROOT/f'dist/Farmstead-Feast-{version}-Paper-26.3.jar'
    with zipfile.ZipFile(destination,'w',zipfile.ZIP_DEFLATED) as z:
        z.writestr('META-INF/MANIFEST.MF','Manifest-Version: 1.0\npaperweight-mappings-namespace: mojang\n\n')
        for root in [classes,ROOT/'plugin/src/main/resources']:
            for p in sorted(root.rglob('*')):
                if p.is_file():z.write(p,p.relative_to(root).as_posix())
        from catalog import CNK,FD
        z.write(CNK/'LICENSE','licenses/CropAndKettle-LICENSE')
        z.write(FD/'LICENSE','licenses/FarmersDelight-LICENSE')
        z.write(ROOT/'full repos/Trail-And-Tales-Delight/LICENSE','licenses/TrailAndTalesDelight-LICENSE')
        z.write(ROOT/'full repos/BarbequesDelight/LICENSE','licenses/BarbequesDelight-LICENSE')
    write_json(ROOT/'reports/plugin-build.json',{'status':'compiled','target':'Paper 26.3 / Java 25','version':version,
        'plugin_sha256':hashlib.sha256(destination.read_bytes()).hexdigest(),
        'compiler_paper_api':next(p.name for p in libraries if p.name.startswith('paper-api-26.3')),
        'runtime_validation':'Not implied by compilation. See paper-runtime-tests.json for the isolated full-server checks and rendered-client limitations.'})
    print(destination.name)


if __name__=='__main__':main()
