"""Keep public Farmstead Feast progress and hidden book flags in separate roots."""

from copy import deepcopy
from itertools import product

from catalog import CNK, FD, NS, ROOT, canonical, generated_resources, read_json, write_json


class Predicates:
    def __init__(self, aliases, available):
        self.aliases, self.available = aliases, available
        self.base_loot = {}
        ranks = {}
        for root in [CNK / 'cnk/data/cnk/loot_table', ROOT / '.cache/compiled-cnk/data-pack/data/cnk/loot_table',ROOT/'build/data-pack/data/cnk/loot_table']:
            for path in root.rglob('*.json'):
                rank = {'food':0,'seeds':1,'tools':2,'zzz_secret':3,'other':4}.get(path.relative_to(root).parts[0],99)
                if rank <= ranks.get(path.stem,100):
                    self.base_loot[path.stem] = path
                    ranks[path.stem] = rank

    def item(self, identifier):
        target = canonical(identifier, self.aliases)
        namespace, name = target.split(':', 1)
        if namespace == 'minecraft':
            return {'items': target}, {'id': target}
        if namespace == NS:
            if name not in self.available:
                raise ValueError('Unimplemented item: ' + identifier)
            carrier='minecraft:poisonous_potato';model=f'{NS}:{name}'
            path=ROOT/f'build/data-pack/data/{NS}/loot_table/food/{name}.json'
            if not path.exists():path=ROOT/f'build/data-pack/data/{NS}/loot_table/materials/{name}.json'
            if not path.exists():path=ROOT/f'build/data-pack/data/{NS}/loot_table/tools/{name}.json'
            if not path.exists():path=ROOT/f'build/data-pack/data/{NS}/loot_table/seeds/{name}.json'
            if path.exists():
                entry=read_json(path)['pools'][0]['entries'][0];carrier=entry['name']
                model=next(m['components'] for m in entry['modifier'] if isinstance(m,dict) and m.get('type')=='minecraft:set_components').get('minecraft:item_model',model)
            return {'items': carrier, 'predicates': {'minecraft:custom_data': {NS: {'id': name}}}}, {'id':carrier,'components':{'minecraft:item_model':model}}
        path = self.base_loot.get(name)
        if not path:
            raise ValueError('Missing canonical loot: ' + target)
        data = read_json(path)
        entry = next((entry for pool in data.get('pools', []) for entry in pool.get('entries', []) if entry.get('type') == 'minecraft:item'), None)
        if not entry:
            raise ValueError('No direct canonical item: ' + target)
        components = next((modifier['components'] for modifier in entry.get('modifier', []) if modifier.get('type') == 'minecraft:set_components'), {})
        predicate = {'items': entry['name']}
        if components.get('minecraft:custom_data'):
            predicate['predicates'] = {'minecraft:custom_data': components['minecraft:custom_data']}
        if components.get('minecraft:item_model'):
            predicate['components'] = {'minecraft:item_model': components['minecraft:item_model']}
        icon = {'id': entry['name']}
        if components.get('minecraft:item_model'):
            icon['components'] = {'minecraft:item_model': components['minecraft:item_model']}
        return predicate, icon

    def alternatives(self, predicate):
        ids = predicate.get('items')
        if not ids or (isinstance(ids, str) and ids.startswith('#')):
            raise ValueError('Advancement tag/special predicate needs its own integration')
        ids = [ids] if isinstance(ids, str) else ids
        options = []
        for identifier in ids:
            converted, _ = self.item(identifier)
            for key, value in predicate.items():
                if key != 'items':
                    if key in converted and isinstance(value, dict):
                        converted[key].update(value)
                    else:
                        converted[key] = deepcopy(value)
            options.append(converted)
        return options


def own_advancements(addon, aliases, available):
    # Cookbook flags/toasts remain invisible roots; they do not become hundreds
    # of visible nodes in either cookbook's public advancement tab.
    moved = 0
    for path in (addon.dp / f'data/{NS}/advancement').rglob('*.json'):
        data = read_json(path)
        if data.get('parent') and not data['parent'].startswith(NS + ':'):
            data['parent'] = f'{NS}:discovery/toasts' if data['parent'].endswith('/toasts') else f'{NS}:discovery/root'
            write_json(path, data)
            moved += 1
    for root in ['root', 'toasts']:
        addon.json(f'data/{NS}/advancement/discovery/{root}.json', {'criteria': {'requirement': {'trigger': 'minecraft:impossible'}}})
    addon.bridge('cookbook/reset.mcfunction', f'advancement revoke @s from {NS}:discovery/root\nadvancement revoke @s from {NS}:discovery/toasts')
    # Put extension unlocks inside the existing no-toast unlock lifecycle.
    from assembly import bridge
    relative = 'cookbook/unlock.mcfunction'
    source = (CNK / 'cnk/data/cnk/function' / relative).read_text(encoding='utf-8')
    source = source.replace('advancement grant @s from cnk:cookbook/root', f'advancement grant @s from cnk:cookbook/root\nadvancement grant @s from {NS}:discovery/root')
    bridge(addon, relative, source, 'Unlock extension book flags alongside the original book without moving public advancements into CNK.')

    sources = {name: read_json(path) for name, path in generated_resources('advancement').items() if name.startswith('farmersdelight:main/')}
    mapper = Predicates(aliases, available)
    selected, pending = {}, []
    root = deepcopy(sources['farmersdelight:main/root'])
    root['display']['title'] = {'text': 'Farmstead Feast'}
    root['display']['description'] = {'translate': f'advancements.{NS}.root.description'}
    root['display']['icon'] = mapper.item('farmersdelight:skillet')[1]
    root.pop('sends_telemetry_event', None)
    selected['farmersdelight:main/root'] = root
    for identifier, source in sources.items():
        if identifier.endswith('/root'):
            continue
        try:
            criteria, names = {}, {}
            for key, criterion in source.get('criteria', {}).items():
                try:
                    trigger = criterion['trigger']
                    conditions = deepcopy(criterion.get('conditions', {}))
                    if identifier == 'farmersdelight:main/place_feast':
                        criteria[key]={'trigger':'minecraft:impossible'};names[key]=[key];continue
                    elif trigger == 'minecraft:placed_block':
                        block=conditions['location'][0]['block']
                        if block.startswith('minecraft:'):
                            criteria[key]={'trigger':'minecraft:impossible'}
                        elif identifier in [f'farmersdelight:main/{name}' for name in ['place_cooking_pot','place_skillet','plant_rice','plant_all_crops','place_organic_compost']]:
                            criteria[key]={'trigger':'minecraft:impossible'}
                        else:
                            raise ValueError('Unimplemented placed block: '+block)
                        names[key]=[key];continue
                    elif identifier in ['farmersdelight:main/use_cutting_board','farmersdelight:main/harvest_ropelogged_tomato','farmersdelight:main/hit_raider_with_rotten_tomato']:
                        criteria[key]={'trigger':'minecraft:impossible'};names[key]=[key];continue
                    elif trigger == 'minecraft:inventory_changed':
                        choices = [mapper.alternatives(p) for p in conditions.get('items', [])]
                        variants = list(product(*choices))
                    elif trigger == 'minecraft:consume_item':
                        variants = [(p,) for p in mapper.alternatives(conditions['item'])]
                    elif identifier in ['farmersdelight:main/eat_nourishing_food','farmersdelight:main/place_feast']:
                        criteria[key]={'trigger':'minecraft:impossible'};names[key]=[key];continue
                    else:
                        raise ValueError('Special gameplay trigger: ' + trigger)
                    names[key] = []
                    for number, variant in enumerate(variants):
                        new_key = key + '_' + str(number)
                        converted = deepcopy(conditions)
                        converted['items' if trigger == 'minecraft:inventory_changed' else 'item'] = list(variant) if trigger == 'minecraft:inventory_changed' else variant[0]
                        criteria[new_key] = {'trigger': trigger, 'conditions': converted}
                        names[key].append(new_key)
                except (ValueError, KeyError):
                    names[key] = []
            requirements = [[variant for key in group for variant in names.get(key, [])] for group in source.get('requirements', [[key] for key in source['criteria']])]
            if not requirements or any(not group for group in requirements):
                raise ValueError('Some required source criteria still need their gameplay integration')
            converted = deepcopy(source)
            converted.update(criteria=criteria, requirements=requirements)
            if identifier == 'farmersdelight:main/craft_knife':
                converted['criteria'] = {'knife': {'trigger': 'minecraft:inventory_changed', 'conditions': {'items': [{'predicates': {'minecraft:custom_data': {'cnk': {'knife': True}}}}]}}}
                converted['requirements'] = [['knife']]
            try:
                converted['display']['icon'] = mapper.item('farmstead_feast:camp_oven' if identifier=='farmersdelight:main/place_cooking_pot' else source['display']['icon']['id'])[1]
            except ValueError:
                predicate = next(iter(criteria.values()))['conditions']
                predicate = predicate['items'][0] if 'items' in predicate else predicate['item']
                converted['display']['icon'] = {'id': predicate['items'], 'components': predicate.get('components', {})}
            if identifier == 'farmersdelight:main/craft_knife':
                converted['display']['icon'] = mapper.item('farmersdelight:iron_knife')[1]
            for field in ['title', 'description']:
                if 'translate' in converted['display'][field]:
                    converted['display'][field]['translate'] = converted['display'][field]['translate'].replace('farmersdelight', NS)
            converted.pop('sends_telemetry_event', None)
            selected[identifier] = converted
        except (ValueError, KeyError) as error:
            pending.append({'source_advancement': identifier, 'reason': str(error)})
    for identifier, data in selected.items():
        if "background" in data.get("display",{}):
            data["display"]["background"]=data["display"]["background"].replace(":textures/",":").removesuffix(".png")
        parent = data.get('parent')
        while parent and parent not in selected:
            parent = sources.get(parent, {}).get('parent', 'farmersdelight:main/root')
        if parent:
            data['parent'] = parent.replace('farmersdelight:', NS + ':')
        addon.json(f'data/{NS}/advancement/' + identifier.split(':', 1)[1] + '.json', data)
    if 'farmersdelight:main/use_skillet' in selected:
        # FD explicitly fires consume_item for a successful held-skillet cook.
        # The datapack keeps the Pan intact, so grant that milestone at the same
        # successful cooking callback rather than waiting for tool consumption.
        path = addon.dp / f'data/{NS}/function/pan/held/finish.mcfunction'
        content = path.read_text(encoding='utf-8')
        content = content.replace('kill @s', f'advancement grant @p[tag=ff.pan_user] only {NS}:main/use_skillet\nkill @s')
        path.write_text(content, encoding='utf-8')
    for crop in ['onion','cabbage','rice','tomato']:
        commands=f'execute if entity @s[type=minecraft:player] run advancement grant @s only {NS}:main/plant_all_crops {crop}'
        if crop=='rice':commands+=f'\nexecute if entity @s[type=minecraft:player] run advancement grant @s only {NS}:main/plant_rice'
        if crop in ['rice','tomato']:
            addon.bridge(f'seeds/{crop}/place.mcfunction',commands)
        else:
            path=addon.dp/f'data/{NS}/function/crops/{crop}/place.mcfunction'
            path.write_text(path.read_text(encoding='utf-8').rstrip()+'\n'+commands+'\n',encoding='utf-8')
    addon.function('advancements/cutting_board',f'advancement grant @s only {NS}:main/use_cutting_board')
    addon.tag('cnk','function','addons/on_chef/cutting_board',[f'{NS}:advancements/cutting_board'])
    path=addon.dp/f'data/{NS}/function/pan/place.mcfunction'
    path.write_text(path.read_text(encoding='utf-8').rstrip()+f'\nadvancement grant @s only {NS}:main/place_skillet\n',encoding='utf-8')
    addon.changes.append({'path':f'data/{NS}/advancement/main/plant_all_crops.json','kind':'source_gameplay_milestones',
        'source':'FD place_campfire, place_cooking_pot, place_skillet, use_cutting_board, plant_rice and plant_all_crops advancements and successful placement/cutting callbacks.',
        'detail':'Keep original titles, descriptions, frames, rewards, crop checklist and parents. Vanilla planting/campfires use successful native BlockPlaceEvent callbacks: the vanilla advancement trigger runs before Paper rolls back cancelled placements. Successful player-only custom planting awards the matching criterion; harvest replant entities and failed placements do not. Successful Pan/Camp Oven placement and completed cutting award their original milestones. Camp Oven uses its canonical icon. No new wording or artwork.'})
    for path in (FD / 'src/main/resources/assets/farmersdelight/lang').glob('*.json'):
        target = addon.rp / f'assets/{NS}/lang/{path.name}'
        language = read_json(target) if target.exists() else {}
        language.update({key.replace('farmersdelight', NS): value for key, value in read_json(path).items() if key.startswith('advancements.farmersdelight.')})
        write_json(target, language)
    addon.changes.append({'path': f'data/{NS}/advancement/main/root.json', 'kind': 'user_requested_advancement_tab',
        'source': 'User-provided name Farmstead Feast; original FD advancement descriptions, titles and root background',
        'detail': 'Create a separate Farmstead Feast advancement tab. Keep imported FD milestone wording, use canonical item predicates/icons, and move hidden book flags/toasts under separate invisible extension roots.'})
    placements=[{'advancement':identifier.replace('farmersdelight:',NS+':'),'criterion':key,'block':criterion['conditions']['location'][0]['block']}
        for identifier in selected for key,criterion in sources[identifier]['criteria'].items()
        if criterion['trigger']=='minecraft:placed_block' and criterion['conditions']['location'][0]['block'].startswith('minecraft:')]
    return {'tab': 'Farmstead Feast', 'visible_nodes': len(selected), 'imported_source_advancements': sorted(selected), 'pending': pending, 'hidden_parents_separated': moved,'placements':placements}
