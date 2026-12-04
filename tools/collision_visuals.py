"""Invisible client colliders and the unattached vine state used only by owned ropes."""
from catalog import ROOT,NS,read_json

def collision_visuals(addon):
    vine=read_json(ROOT/'config/client-collision-visuals.json')['vine']
    vine['multipart']=[part for part in vine['multipart'] if not (isinstance(part.get('when'),dict) and all(part['when'].get(face)=='false' for face in ['north','east','south','west','up']))]
    addon.json('assets/minecraft/blockstates/vine.json',vine,asset=True)
    addon.json(f'assets/{NS}/models/block/invisible_collider.json',{'textures':{'particle':'minecraft:block/stone'},'elements':[]},asset=True)
    addon.json('assets/minecraft/blockstates/petrified_oak_slab.json',{'variants':{'':{'model':f'{NS}:block/invisible_collider'}}},asset=True)
    addon.changes.append({'path':'assets/minecraft/blockstates/petrified_oak_slab.json','kind':'owned_collision_prediction','source':'Native 26.3 barrier/slab collision and original vine multipart rules; user-reported basket/fence/net jitter and rope overlay.',
     'detail':'Owned baskets use an invisible full-cube client collision envelope. Closed fences/gates use that envelope plus a hidden half-slab above when the space is empty; open gates clear both. Nets retain matching native half-slab collision. Petrified Oak Slab is reserved as a client-only invisible technical collider; ordinary oak slabs are unchanged. Remove only the unattached all-false vine fallback, preserving every attached vanilla vine rule. Exact hollow basket/thin fence voxel shapes still require client block support.'})
