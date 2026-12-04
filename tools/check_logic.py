"""Run pure Java assignment regressions without opening a server socket."""
import subprocess
from catalog import ROOT,write_json


def main():
    directory=ROOT/'.cache/logic-test-classes';directory.mkdir(parents=True,exist_ok=True)
    source=ROOT/'plugin/src/main/java/io/farmsteadfeast/SlotMatcher.java'
    fixture=ROOT/'tests/paper/SlotMatcherChecks.java'
    subprocess.run(['javac','--release','25','-d',str(directory),str(source),str(fixture)],check=True)
    result=subprocess.run(['java','-cp',str(directory),'io.farmsteadfeast.SlotMatcherChecks'],check=True,text=True,capture_output=True)
    checks=int(result.stdout.strip().split(':')[-1])
    write_json(ROOT/'reports/plugin-logic-tests.json',{'status':'passed','checks':checks,'scope':'Pure ingredient-slot matching logic only; no Bukkit server, player UI, block interaction or network packets exercised.'})
    print(result.stdout.strip())


if __name__=='__main__':main()
