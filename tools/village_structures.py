"""Retain FD village geometry, deferring owned block/crop initialization to Paper."""
from copy import deepcopy
from catalog import ROOT,FD,NS,read_json
from nbt_codec import Tag,read,encode
from world_generation import generation_inventory

def marker(position,name,properties):
    xyz=[part.value for part in position.value[1]]
    tags=[f'{NS}.village.{name}']+[f'{NS}.village.{key}={value}' for key,value in properties.items()]
    return Tag(10,{'pos':Tag(9,(6,[Tag(6,xyz[0]+.5),Tag(6,float(xyz[1])),Tag(6,xyz[2]+.5)])),
        'blockPos':deepcopy(position),'nbt':Tag(10,{'id':Tag(8,'minecraft:marker'),'Tags':Tag(9,(8,[Tag(8,value) for value in tags]))})})

def convert(data):
    name,root=read(data);value=root.value;custom={}
    for index,row in enumerate(value['palette'].value[1]):
        state=row.value;identifier=state['Name'].value
        if not identifier.startswith('farmersdelight:'):continue
        block=identifier.split(':')[1];props={key:tag.value for key,tag in state.get('Properties',Tag(10,{})).value.items()}
        custom[index]=(block,props)
        target={'organic_compost':'barrel','rich_soil':'dirt','rich_soil_farmland':'farmland','brown_mushroom_colony':'brown_mushroom','cabbages':'air','onions':'air','tomatoes':'air'}[block]
        state.clear();state['Name']=Tag(8,'minecraft:'+target)
        if block=='rich_soil_farmland':state['Properties']=Tag(10,{'moisture':Tag(8,props['moisture'])})
    entities=value['entities'].value[1]
    value['entities'].value=(10,entities)
    for block in value['blocks'].value[1]:
        row=block.value
        if row['state'].value not in custom:continue
        kind,props=custom[row['state'].value]
        if kind in {'cabbages','onions','tomatoes'} and props['age']!='0':raise ValueError('Village crop initialization requires the original source age zero')
        entities.append(marker(row['pos'],kind,props));row.pop('nbt',None)
    return encode(name,root)

def villages(addon):
    inventory=generation_inventory();baseline=read_json(ROOT/'config/vanilla-village-pools.json')
    for row in inventory['village_pools']:
        pool=deepcopy(baseline['pools'][row['pool']]);location=row['structure'].replace('farmersdelight:',NS+':')
        pool['elements'].append({'weight':row['weight'],'element':{'element_type':'minecraft:single_pool_element','location':location,'processors':'minecraft:empty','projection':'rigid'}})
        addon.json('data/minecraft/worldgen/template_pool/'+row['pool'].split(':')[1]+'.json',pool)
        path=row['structure'].split(':')[1]+'.nbt';source=FD/'src/main/resources/data/farmersdelight/structure'/path
        destination=addon.dp/f'data/{NS}/structure'/path;destination.parent.mkdir(parents=True,exist_ok=True);destination.write_bytes(convert(source.read_bytes()))
    addon.changes.append({'path':'tools/village_structures.py','kind':'source_village_structures','source':'FD VillageStructures.java and five original village compost-pile NBT templates; native 26.3 house pools.',
        'detail':'Preserve every source block position, jigsaw, pool weight and rigid projection. Custom block palettes use functional native carriers with generation markers initialized into existing owned blocks/canonical crops when entities load. Village crop processors retain source ordered first-match chances; native village elements remain intact.'})
    return {'pools':inventory['village_pools'],'rules':inventory['village_crop_rules'],'targets':inventory['village_crop_processor_targets']}
