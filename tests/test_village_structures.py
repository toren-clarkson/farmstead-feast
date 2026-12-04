import sys,unittest,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from catalog import FD,read_json
from nbt_codec import read
from village_structures import convert,villages
from build import Addon

class Villages(unittest.TestCase):
    def test_all_original_geometry_and_properties_survive_conversion(self):
        for path in (FD/'src/main/resources/data/farmersdelight/structure').rglob('*.nbt'):
            _,before=read(path.read_bytes());_,after=read(convert(path.read_bytes()))
            for key in ['size','blocks','DataVersion']:self.assertEqual(before.value[key],after.value[key])
            palette=before.value['palette'].value[1]
            expected=[block for block in before.value['blocks'].value[1] if palette[block.value['state'].value].value['Name'].value.startswith('farmersdelight:')]
            self.assertEqual(len(expected),len(after.value['entities'].value[1]))
            for source,entity in zip(expected,after.value['entities'].value[1]):
                self.assertEqual(source.value['pos'],entity.value['blockPos'])
                state=palette[source.value['state'].value].value
                tags=[tag.value for tag in entity.value['nbt'].value['Tags'].value[1]]
                self.assertIn('farmstead_feast.village.'+state['Name'].value.split(':')[1],tags)
                for key,value in state.get('Properties',type(before)(10,{})).value.items():self.assertIn(f'farmstead_feast.village.{key}={value.value}',tags)

    def test_native_pool_elements_are_preserved_with_source_weights(self):
        baseline=read_json(ROOT/'config/vanilla-village-pools.json')['pools']
        with tempfile.TemporaryDirectory() as folder:
            addon=Addon(Path(folder));report=villages(addon)
            self.assertEqual([5,3,4,3,4],[row['weight'] for row in report['pools']])
            for row in report['pools']:
                actual=read_json(addon.dp/('data/minecraft/worldgen/template_pool/'+row['pool'].split(':')[1]+'.json'))
                self.assertEqual(baseline[row['pool']]['elements'],actual['elements'][:-1])
                self.assertEqual(row['weight'],actual['elements'][-1]['weight'])
                self.assertEqual('rigid',actual['elements'][-1]['element']['projection'])
