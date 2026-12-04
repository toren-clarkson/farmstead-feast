import sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from nbt_codec import Tag,encode,read
from install_test_server import repair_test_player


class TestPlayerRepairTests(unittest.TestCase):
    def test_only_known_test_boost_changes_with_backup_and_idempotence(self):
        with tempfile.TemporaryDirectory() as folder:
            work=Path(folder);path=work/'visual-world/players/data/b02f56c2-d195-3e31-a19f-dc2506563e92.dat';path.parent.mkdir(parents=True)
            for base in [2.0,100.0]:
                root=Tag(10,{'Inventory':Tag(9,(10,[Tag(10,{'id':Tag(8,'minecraft:diamond'),'count':Tag(3,19)})])),
                             'playerGameType':Tag(3,0),'attributes':Tag(9,(10,[Tag(10,{'id':Tag(8,'minecraft:block_break_speed'),'base':Tag(6,base)})]))})
                original=encode('',root);path.write_bytes(original)
                self.assertEqual(base==100,repair_test_player(work))
                _,actual=read(path.read_bytes())
                self.assertEqual(1.0 if base==100 else base,actual.value['attributes'].value[1][0].value['base'].value)
                self.assertEqual(root.value['Inventory'],actual.value['Inventory'])
                self.assertEqual(Tag(3,0),actual.value['playerGameType'])
                if base==100:self.assertEqual(original,path.with_suffix('.dat.before-mining-speed-fix').read_bytes())
                self.assertFalse(repair_test_player(work))
