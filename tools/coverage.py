"""Account for every FD source recipe without counting aliases as gameplay."""
from collections import Counter
import hashlib
from catalog import ROOT,FD,inventory,write_json,read_json
from validation import pack_digest


def recipe_coverage(food):
    methods={}
    def add(rows,method,key='source_recipe'):
        for row in rows:
            if isinstance(row,dict) and row.get(key):
                methods.setdefault(row[key],[]).append(method)
    add(food['implemented_pot_recipes'],'CNK cooking pot')
    add(food['cutting']['implemented'],'CNK cutting board')
    add(food['cutting']['retained_cnk_with_secondary_outputs'],'Canonical CNK cut with FD byproducts')
    add(food['materials']['implemented'],'CNK cutting board: material processing')
    add(food['assembly']['implemented'],'CNK mixing bowl')
    add(food['pan']['recipes'],'Canonical CNK Pan and attached stove skillet','source')
    add(food.get('basic_tools',{}).get('recipes',[]),'Canonical CNK tool native crafting')
    add(food.get('shared_food',{}).get('implemented',[]),'FD alternative for canonical CNK dish')
    add(food.get('native_food',{}).get('implemented',[]),'Native Java station')
    add(food.get('station_recipes',{}).get('implemented',[]),'Native crafting of canonical CNK station')
    companion=food.get('paper_recipes',{}).get('implemented',[])+food.get('camp_oven',{}).get('implemented_definitions',[])+food.get('basic_tools',{}).get('smithing',[])+food.get('special_recipes',[])
    partial={r['source_recipe']:r for r in food.get('consumer_effects',{}).get('recipes',[]) if r.get('status')=='partial_recipe'}
    checked=set();runtime_path=ROOT/'reports/paper-runtime-tests.json'
    if runtime_path.exists():
        runtime=read_json(runtime_path);version=read_json(ROOT/'project.json')['version'];jar=ROOT/f'dist/Farmstead-Feast-{version}-Paper-26.3.jar';pack=ROOT/f'dist/Farmstead-Feast-{version}-Data-Pack.zip'
        if runtime.get('status')=='passed' and jar.exists() and pack.exists() and runtime.get('plugin_sha256')==hashlib.sha256(jar.read_bytes()).hexdigest() and runtime.get('data_pack_content_sha256')==pack_digest(pack):
            checked=set(runtime.get('validated_source_recipes',[]))
    for row in companion:
        if row['source_recipe'] in checked:add([row],'Paper native route / Camp Oven; matching runtime artifact verified')
    methods.setdefault('farmersdelight:skillet',[]).append('Canonical CNK Pan native crafting')
    reasons={}
    for group in [food['recipe_decisions'],food['cutting']['pending'],food['materials']['pending'],food['assembly']['pending'],food.get('shared_food',{}).get('pending',[])]:
        for row in group:
            if isinstance(row,dict) and row.get('source_recipe') and row.get('reason'):
                reasons[row['source_recipe']]=row['reason']
    rows=[]
    compiled={r['source_recipe'] for r in companion}
    for row in inventory()['recipes']:
        identifier=row['id']
        dependencies=[]
        if identifier.startswith('farmersdelight:integration/'):
            source=read_json(FD/row['source'])
            dependencies=sorted({condition['modid'] for condition in source.get('neoforge:conditions',[]) if condition.get('type')=='neoforge:mod_loaded'})
        status='implemented_recipe' if identifier in methods else 'partial_recipe' if identifier in partial else 'companion_definition' if identifier in compiled else 'pending'
        if dependencies:status='not_applicable_optional_integration'
        rows.append({'source_recipe':identifier,'source_type':row['type'],
            'status':status,
            'required_external_mods':dependencies,
            'methods':list(dict.fromkeys(methods.get(identifier,[]))),
            'remaining':['Source recipe loads only with '+', '.join(dependencies)+'. These loader mods and their machines/materials are absent from the Paper target; retain the original conditional recipe as provenance.'] if dependencies else [] if identifier in methods else partial[identifier]['remaining'] if identifier in partial else ['Companion definition exists; matching per-source Paper test evidence is required.'] if identifier in compiled else [reasons.get(identifier,'Requires implementation of the complete source recipe and associated item/block behavior.') ]})
    counts=dict(Counter(row['status'] for row in rows))
    report={'companion_source_recipe_definitions':len(compiled),'companion_validated_source_recipes':len(compiled&checked),'companion_validation':'Only source IDs from a passed Paper run matching the current JAR and datapack are promoted. Full rendered-client and feature parity remain separate.', 'scope':'All 333 unique FD source recipes. Canonical aliases and item definitions do not count as implemented recipes. Implemented methods can include documented CNK adaptations; this is not a claim of complete item, effect, discovery, structure or client parity.',
        'counts':counts,'applicable_core_recipes':len(rows)-counts.get('not_applicable_optional_integration',0),'remaining_applicable_recipes':sum(row['status'] not in {'implemented_recipe','not_applicable_optional_integration'} for row in rows),'recipes':rows,'complete_port':False}
    write_json(ROOT/'reports/recipe-coverage.json',report)
    lines=['# Farmer\'s Delight recipe coverage','','This tracks complete recipe routes, not item names or full feature parity. See implementation-status.json for runtime and client limitations.','',
        f'Implemented applicable core recipes: **{counts.get("implemented_recipe",0)} / {report["applicable_core_recipes"]}**. Remaining applicable recipes: **{report["remaining_applicable_recipes"]}**. Optional external-mod integrations: **{counts.get("not_applicable_optional_integration",0)}**; their original mod-loaded conditions do not apply to this Paper target. All {len(rows)} source recipes remain accounted for.','',
        '| Source recipe | Status | Methods / remaining work |','| --- | --- | --- |']
    lines += [f'| {row["source_recipe"]} | {row["status"]} | '+ '; '.join(row['methods'] or row['remaining']).replace('|','/')+' |' for row in rows]
    (ROOT/'RECIPE-COVERAGE.md').write_text('\n'.join(lines)+'\n')
    return counts
