"""Record the addon pages promised by the public cookbook tags."""
import re
from catalog import NS,ROOT,read_json,write_json

def cookbook_contract(addon):
    names=set()
    for tag in (addon.dp/'data/cnk/tags/function/addons/cookbook').glob('*.json'):
        for entry in read_json(tag)['values']:
            value=entry if isinstance(entry,str) else entry['id']
            if not value.startswith(NS+':'):continue
            function=addon.dp/('data/'+NS+'/function/'+value.split(':',1)[1]+'.mcfunction')
            if not function.exists():raise ValueError('Missing cookbook hook: '+value)
            matches=re.findall(r'register.page_name set value "([^"\n]+)"',function.read_text(encoding='utf-8'))
            if not matches:raise ValueError('Cookbook hook has no stable page name: '+value)
            names.update(matches)
    if NS+'.crop_seeds' not in names:raise ValueError('Seed page not registered through addon hook')
    write_json(ROOT/'plugin/src/main/resources/cookbook-pages.json',sorted(names))
    return sorted(names)
