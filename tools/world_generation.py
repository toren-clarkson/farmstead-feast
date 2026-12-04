"""Source-grounded generation inventory and canonical structure-chest additions."""

from copy import deepcopy
import hashlib
import re

from catalog import FD, CNK, ROOT, NS, canonical, generated_resources, read_json, write_json
from advancements import Predicates
from nbt_codec import read as read_nbt


def generation_inventory():
    files = {}
    for directory in ['worldgen/configured_feature', 'worldgen/placed_feature', 'neoforge/biome_modifier']:
        files[directory] = {key:read_json(path) for key,path in sorted(generated_resources(directory).items())}
    village_source = FD / 'src/main/java/vectorwing/farmersdelight/common/world/VillageStructures.java'
    text = village_source.read_text(encoding='utf-8')
    crop_processors = {}
    for name, body in re.findall(r'StructureProcessor (\w+) = new RuleProcessor\(List.of\((.*?)\)\);', text, re.S):
        crop_processors[name] = [{'input':block.lower(),'chance':float(chance),'output':crop.lower()}
            for block,chance,crop in re.findall(r'RandomBlockMatchTest\(Blocks\.(\w+), ([\d.]+)F\).*?ModBlocks\.(\w+)\.get',body)]
    processor_targets = dict(re.findall(r'addNewRuleToProcessorList\(ResourceLocation.parse\("([^"]+)"\), (\w+),',text))
    pools = [{'pool':pool,'structure':'farmersdelight:'+structure,'weight':int(weight),'status':'pending'}
             for pool,structure,weight in re.findall(r'ResourceLocation.parse\("([^"]+)"\), FarmersDelight.MODID \+ ":([^\"]+)", (\d+)\)', text)]
    structures = []
    for path in sorted((FD/'src/main/resources/data/farmersdelight/structure').rglob('*.nbt')):
        _, root = read_nbt(path.read_bytes())
        palette = root.value.get('palette')
        blocks = sorted({row.value['Name'].value for row in palette.value[1]}) if palette else []
        structures.append({'path':path.relative_to(FD).as_posix(),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
                           'blocks':blocks,'required_mod_blocks':[name for name in blocks if name.startswith('farmersdelight:')],
                           'status':'pending_original_blocks_and_behaviors'})
    return {'adds_playable_dimension':False, 'source_generation':files, 'village_pools':pools, 'structures':structures,
        'village_source_sha256':hashlib.sha256(village_source.read_bytes()).hexdigest(),
        'village_projection':'rigid','village_processors':'minecraft:empty',
        'village_crop_rules':crop_processors, 'village_crop_processor_targets':processor_targets,
        'village_defaults':{'generateVillageCompostHeaps':True,'generateFDCropsOnVillageFarms':True},
        'rule_order':'Preserve ordered first-match crop rules. Do not interpret repeated 30% tests as equal unconditional chances.',
        'status':'Wild patches and village compost-pile placement remain pending; source rules are recorded without introducing substitute generation.'}


def structure_loot(addon, aliases, available):
    mapper = Predicates(aliases, available | {'cabbage_seeds'})
    baseline = read_json(ROOT/'config/vanilla-structure-loot.json')
    active, pending, merges = [], [], []
    def prototype(original):
        target = canonical(original, aliases)
        if original == 'farmersdelight:rice':
            target = 'cnk:rice_seeds'
        namespace, name = target.split(':',1)
        if namespace == NS:
            if name not in available | {'cabbage_seeds'}:
                raise ValueError('Missing behavior/acquisition for '+original)
            return target, f'{NS}:' + ('seeds/' if name.endswith('_seeds') else 'food/') + name
        if namespace == 'cnk' and name in mapper.base_loot:
            path = mapper.base_loot[name]
            marker = '/data/cnk/loot_table/'
            return target, 'cnk:' + path.as_posix().split(marker)[-1].removesuffix('.json')
        raise ValueError('Missing canonical item for '+original)
    def convert(value):
        if isinstance(value,list):
            return [convert(part) for part in value]
        if not isinstance(value,dict):
            return value
        result = {}
        for key, part in value.items():
            if key in ['function','condition']:
                result['type'] = convert(part)
            elif key == 'functions':
                result['modifier'] = convert(part)
            elif key == 'conditions':
                terms = convert(part)
                result['condition'] = terms[0] if len(terms)==1 else {'type':'minecraft:all_of','terms':terms}
            else:
                result[key] = convert(part)
        if result.get('type') == 'minecraft:item' and result.get('name','').startswith('farmersdelight:'):
            original = result.pop('name')
            target, loot = prototype(original)
            result.update(type='minecraft:loot_table', value=loot)
            if target.startswith('cnk:'):
                merges.append({'source':original,'target':target,'context':'structure seed/equipment loot',
                    'reason':'Use plantable CNK rice seeds for FD plantable rice in seed pools.' if original.endswith(':rice') else 'Reuse the canonical CNK item and all its components.'})
        return result
    sources = generated_resources('loot_table')
    for identifier,path in sorted(generated_resources('loot_modifiers').items()):
        source = read_json(path)
        if source.get('type') != 'farmersdelight:add_loot_table':
            continue
        vanilla = source['conditions'][0]['loot_table_id']
        conversion_start = len(merges)
        try:
            additions = convert(read_json(sources[source['table']]))
            loot_id = NS + ':' + source['table'].split(':',1)[1]
            addon.json('data/'+NS+'/loot_table/'+loot_id.split(':',1)[1]+'.json', additions)
            native = deepcopy(baseline['tables'][vanilla]['table'])
            namespace, name = vanilla.split(':',1)
            relative = f'data/{namespace}/loot_table/{name}.json'
            if (ROOT/'.cache/compiled-cnk/data-pack'/relative).exists():
                raise ValueError('CNK overrides this native table; an explicit merge is required')
            native.setdefault('pools',[]).append({'rolls':1,'entries':[{'type':'minecraft:loot_table','value':loot_id}]})
            addon.json(relative,native)
            addon.bridges.append({'path':relative,'base_sha256':baseline['tables'][vanilla]['sha256'],
                'replacement':'Preserve every native pool/modifier; append the full FD extra table with source weights, rolls, empty entries, quantities, damage and enchantments.'})
            active.append({'source_modifier':identifier,'source_table':source['table'],'vanilla_table':vanilla,'addon_table':loot_id})
        except (ValueError,KeyError) as error:
            del merges[conversion_start:]
            pending.append({'source_modifier':identifier,'reason':str(error),'policy':'Defer the whole table; never narrow its item pool or redistribute its weights.'})
    return {'implemented':active,'pending':pending,'canonical_conversions':[dict(t) for t in sorted({tuple(sorted(row.items())) for row in merges})],
        'scope':'Adds loot to existing structures; does not place new wild patches, village compost piles or dimensions.'}
