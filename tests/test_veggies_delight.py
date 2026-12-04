import hashlib,re,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from catalog import NS,read_json
from veggies_delight import SOURCE,ASSETS,CROPS,FEASTS,WILD,available_names,metadata,recipe_sources,source_json,target


class VeggieTests(unittest.TestCase):
    def test_complete_cooking_recipe_dispositions(self):
        report=read_json(ROOT/'reports/food-integrations.json')['veggies_delight']
        self.assertEqual(87,len(available_names()))
        self.assertEqual(99,len(report['recipes']))
        self.assertEqual(113,len(report['recipes'])+len(report['excluded_recipes']))
        self.assertEqual(set(recipe_sources()),{r['source_recipe'] for r in report['recipes']}|{'veggiesdelight:'+Path(r['source']).stem for r in report['excluded_recipes']})
        for row in report['excluded_recipes']:self.assertIn('crate',row['source'])
        self.assertEqual(NS+':mixed_mashed_potatoes',target('veggiesdelight:mashed_potatoes'))
        water=next(r for r in report['recipes'] if r['source_recipe'].endswith('sweet_potato_dough_from_water'))
        self.assertEqual(3,water['quantity']);self.assertTrue(water['keep_water'])
        self.assertEqual([[NS+':sweet_potato'],[NS+':sweet_potato'],['minecraft:wheat'],['minecraft:water_bucket']],water['ingredient_groups'])

    def test_source_stages_and_food_properties(self):
        from veggies_delight import Resolver
        resolver=Resolver()
        self.assertEqual({NS+':cabbage',NS+':cabbage_leaf'},set(resolver.resolve({'tag':'forge:crops/cabbage'})))
        self.assertTrue({'minecraft:wheat','cnk:rice'}<=set(resolver.resolve({'tag':'forge:grain'})))
        self.assertIn(NS+':dandelion_leaf',resolver.resolve({'tag':'forge:salad_ingredients'}))
        self.assertIn(NS+':cauliflower_bread',resolver.resolve({'tag':'forge:bread'}))
        info=metadata()
        self.assertEqual(0,info['carrot_juice']['food']['nutrition'])
        self.assertEqual('drink',info['carrot_juice']['consumable']['animation'])
        self.assertEqual('minecraft:stick',info['turnip_mutton_skewer']['remainder'])
        for name,(_,maximum) in CROPS.items():
            setup=(ROOT/f'build/data-pack/data/{NS}/function/crops/{name}/setup.mcfunction').read_text(encoding='utf-8')
            self.assertIn(f'cnk.max_age {maximum}',setup)
            definition=read_json(ROOT/f'build/resource-pack/assets/{NS}/items/{name}_crop.json')
            self.assertEqual(list(range(maximum+1)),[e['threshold'] for e in definition['model']['fallback']['entries']])

    def test_texture_pixels_and_atlas_paths(self):
        root=ROOT/f'build/resource-pack/assets/{NS}'
        for path in (root/'models/veggies').rglob('*.json'):
            for value in read_json(path).get('textures',{}).values():
                self.assertTrue(value.startswith(('minecraft:',NS+':','#')),f'Unported model dependency: {value}')
                if value.startswith(NS+':'):
                    sprite=value.split(':',1)[1];self.assertTrue(sprite.startswith(('item/','block/')))
                    parts=sprite.split('/',2);kind=parts[0]
                    if len(parts)==3 and parts[1]=='veggies':
                        name=parts[2];self.assertEqual((ASSETS/f'textures/{kind}/{name}.png').read_bytes(),(root/f'textures/{sprite}.png').read_bytes())
        for path in (root/'models/veggies/block').glob('lasagna_pan_*.json'):
            self.assertEqual('#4',read_json(path)['textures']['missing'])
        font=read_json(root/'font/icons.json');chars=[c for p in font['providers'] for row in p.get('chars',[]) for c in row]
        self.assertEqual(len(chars),len(set(chars)),'Duplicate icon glyph hides an earlier item')

    def test_wild_filters_rarity_and_feast_servings(self):
        report=read_json(ROOT/'reports/food-integrations.json');wild=report['wild_plants']
        for name in WILD:
            feature='patch_'+name;self.assertIn(feature,wild['configured'])
            rule=wild['modifiers']['veggiesdelight:'+name];self.assertIn('allowed_biomes',rule)
            steps=wild['placed'][feature]['placement']
            self.assertEqual(1,len([s for s in steps if s['type']=='minecraft:rarity_filter']))
            self.assertFalse(any('configurable' in s['type'] for s in steps))
        for name,(part,count,pie) in FEASTS.items():
            row=next(r for r in report['feasts']['definitions'] if r['item']==NS+':'+name)
            self.assertEqual([NS+':'+part]*count,row['servings']);self.assertEqual(set(map(str,range(count+1))),set(row['models']))

    def test_actual_book_tabs_and_source_immutability(self):
        root=ROOT/'build/data-pack/data/cnk/tags/function/addons/cookbook'
        tags={p.stem:read_json(p)['values'] for p in root.glob('*.json')}
        for name in ['carrot_juice','dandelion_juice','turnip_water']:
            path=NS+':cookbook/recipes/veggies_delight/cooking/'+name+'/register'
            self.assertEqual(['snacks'],[key for key,values in tags.items() if path in values])
        snapshot=read_json(ROOT/'reports/veggies-delight-source.json')
        self.assertEqual(snapshot['files'],{p.relative_to(SOURCE).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in SOURCE.rglob('*') if p.is_file()})
