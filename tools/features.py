"""Explicit behavior-class audit; recipe coverage alone cannot establish feature coverage."""
import hashlib
from catalog import ROOT,FD,read_json,write_json

# Classes are grouped by the gameplay system that implements their behavior.
GROUPS={
 'crops':('CabbageBlock OnionBlock RiceBlock RicePaniclesBlock RiceItem', 'tools/build.py tools/cabbage.py tools/rice.py', 'Canonical crop lifecycle, source yields/Fortune, placement, bonemeal, scythes and replanting.'),
 'tomatoes':('BuddingBushBlock BuddingTomatoBlock TomatoBlock TomatoVineBlock HangingTomatoBlock RottenTomatoItem', 'plugin/src/main/java/io/farmsteadfeast/Tomatoes.java plugin/src/main/java/io/farmsteadfeast/TomatoProjectiles.java', 'Source base/budding/fruiting stages, rope climbing/restoration, maximum height, harvesting and rotten-tomato projectile.'),
 'wild_plants':('WildCropBlock WildRiceBlock SandyShrubBlock', 'plugin/src/main/java/io/farmsteadfeast/WildPlants.java plugin/src/main/java/io/farmsteadfeast/WildGeneration.java', 'Original wild patches, ground/biome/rarity rules, paired waterlogged rice, source drops, native flowers/stew/bee/mooshroom behavior.'),
 'soils':('OrganicCompostBlock RichSoilBlock RichSoilFarmlandBlock KeepRichSoilTreeMixin KeepRichSoilGiantTreeMixin KeepRichSoilUntrampledMixin', 'plugin/src/main/java/io/farmsteadfeast/Soils.java', 'Source compost stages/environment chances/comparator, rich-soil boosts, moisture, hoe/trample/spread restrictions and tree preservation.'),
 'colonies':('MushroomColonyBlock MushroomColonyItem', 'plugin/src/main/java/io/farmsteadfeast/Colonies.java', 'Native mushroom planting, colony conversion/ages/bonemeal/harvesting and source drops.'),
 'camp_oven':('CookingPotBlock CookingPotBlockEntity CookingPotItem CookingPotMealSlot CookingPotMenu CookingPotResultSlot CookingPotItemHandler CookingPotSupport', 'plugin/src/main/java/io/farmsteadfeast/CampOvens.java tools/camp_oven.py', 'Six inputs, meal/container/output, source cook times/capacity/remainders, held/portable serving, native sided hoppers, comparator, saved meals, handle/tray and per-recipe XP orbs.'),
 'canonical_stove':('AbstractStoveBlock StoveBlock AbstractStoveBlockEntity StoveBlockEntity', 'tools/skillet.py', 'Source frying recipes extend the canonical CNK stove with its attached pan; original CNK station layout, fuel/interaction and automation remain canonical.'),
 'pan':('SkilletBlock SkilletBlockEntity SkilletItem', 'plugin/src/main/java/io/farmsteadfeast/PanFeedback.java tools/skillet.py', 'Canonical Pan retains source held/placed cooking routes, heat/Fire Aspect timing, sizzling/hissing, progress, optional flipping, cancellation recovery and source tray.'),
 'cutting_board':('CuttingBoardBlock CuttingBoardBlockEntity CuttingBoardDispenseBehavior CuttingBoardDispenserMixin', 'plugin/src/main/java/io/farmsteadfeast/CuttingBoards.java plugin/src/main/java/io/farmsteadfeast/BoardContainer.java', 'Canonical board supports all source food/material/salvaging routes, Fortune, one-slot stack storage, native selected-slot dispensers/tool wear/hoppers and comparator.'),
 'knife':('KnifeItem BackstabbingEnchantment', 'plugin/src/main/java/io/farmsteadfeast/KnifeInteractions.java plugin/src/main/java/io/farmsteadfeast/Backstabbing.java plugin/src/main/java/io/farmsteadfeast/KnifeSmithing.java', 'Canonical knife crafting/smithing, source harvest/carving/cake slicing, reduced knockback, Backstabbing table/anvil/loot/combat and Sweeping exclusion.'),
 'feasts':('FeastBlock GleamingSaladBlock RotatedFeastBlock RiceRollMedleyBlock PieBlock PlaceableItem PlacePumpkinPieMixin', 'plugin/src/main/java/io/farmsteadfeast/Feasts.java', 'Source whole feasts and pies, serving order/containers, hungry eating/knife slicing, stage assets, leftovers, partial drops, source comparator, saved portions and pumpkin-pie placement.'),
 'cabinet':('CabinetBlock CabinetBlockEntity', 'plugin/src/main/java/io/farmsteadfeast/Cabinets.java', 'Eleven source cabinet variants with native storage/hoppers/comparator, facing/open states, persistence and named drops.'),
 'baskets':('BasketBlock BasketBlockEntity Basket BasketInvWrapper', 'plugin/src/main/java/io/farmsteadfeast/Baskets.java', 'Both source baskets, item-collection bounds, native protected storage, hoppers/comparator, waterlogging and persisted contents.'),
 'bales':('RiceBaleBlock StrawBaleBlock CampfireBaleMixin', 'plugin/src/main/java/io/farmsteadfeast/Crates.java tools/crates.py', 'Lossless packing/unpacking, source faces/axes, native hay fall reduction/fire and campfire signal smoke; source fuel values.'),
 'mats':('TatamiBlock TatamiHalfMatBlock TatamiMatBlock CanvasRugBlock HideBlockBreakProgressMixin', 'plugin/src/main/java/io/farmsteadfeast/Mats.java plugin/src/main/java/io/farmsteadfeast/Crates.java', 'Source tatami pairing, separate placement, all rug/mat geometry/patterns/support, reclaiming and source fuel.'),
 'ropes':('RopeBlock RopeItem RopeFenceBlock RopeFenceGateBlock SafetyNetBlock RopeFenceConnectionMixin', 'plugin/src/main/java/io/farmsteadfeast/Ropes.java', 'Source spooling/reeling/connections/climbing/water, bell support, fences/gates/redstone and safety-net bounce/fall rules.'),
 'signs':('StandingCanvasSignBlock WallCanvasSignBlock CeilingHangingCanvasSignBlock WallHangingCanvasSignBlock CanvasSignBlockEntity HangingCanvasSignBlockEntity CanvasSign CanvasSignEditScreenMixin', 'plugin/src/main/java/io/farmsteadfeast/CanvasSigns.java', 'All source colors/forms/recipes, source models, native front/back edit/dye/glow/wax, default text contrast and control-copy.'),
 'consumption':('ConsumableItem DrinkableItem DogFoodItem HorseFeedItem HotCocoaItem MelonJuiceItem MilkBottleItem PopsicleItem CommonEvents CommonModBusEvents', 'plugin/src/main/java/io/farmsteadfeast/ConsumerEffects.java plugin/src/main/java/io/farmsteadfeast/VanillaFoods.java', 'Source food/drink containers and effects, animal feed targets/buffs/creative behavior, single-effect cures, juice healing, fire clearing, vanilla soup stacks and Rabbit Stew buff.'),
 'nourishment':('NourishmentEffect NourishmentAlwaysEatMixin', 'plugin/src/main/java/io/farmsteadfeast/Nourishment.java', 'Exhaustion protection with source saturation-healing exception, always-eat, source durations, longer effects and milk/death clearing.'),
 'villagers':('VillagerEvents VillagersTargetRichSoilMixin', 'plugin/src/main/java/io/farmsteadfeast/Farmers.java plugin/src/main/java/io/farmsteadfeast/TradeIngredients.java plugin/src/main/java/io/farmsteadfeast/AnimalFoods.java', 'Native farmer/trader pools, canonical costs, native pickup/plant/harvest/bonemeal behaviors, rich-soil POIs, mob griefing and protection.'),
 'native_components':('FuelItem FuelBlockItem ItemStackWrapper HeatableBlockEntity SyncedBlockEntity', 'tools/materials.py plugin/src/main/java/io/farmsteadfeast/ContainerEndpoint.java plugin/src/main/java/io/farmsteadfeast/EntityPicks.java', 'Source fuel and heat tags, native component persistence and shared container/event infrastructure; native-range pick bridge for owned display-backed stations.'),
 'deprecated_comfort':('ComfortEffect', 'plugin/src/main/java/io/farmsteadfeast/Nourishment.java', 'Upstream explicitly deprecated and unused: no normal FD item grants Comfort. Do not invent an acquisition route.'),
 'old_mod_save_data':('ItemStackComponentizationFixMixin V1460Mixin V3818_3Mixin', 'tools/catalog.py', 'Old loader-mod NBT migration is inapplicable to a new Paper datapack port. Existing canonical CNK/FSF items and saved blocks retain explicit migrations.'),
}

ADAPTATIONS=[
 'User-requested basket adaptation: both basket types always place and collect facing up, including migration of saved sideways/downward visuals; stored inventory, names and native automation remain intact.',
 'Owned baskets and closed rope fences/gates use conservative invisible client collision envelopes to prevent air-versus-solid movement corrections. Exact hollow/thin collision shapes require client block support. Nets use matching half-slab collision; the technical Petrified Oak Slab is invisible, and opaque supporting floor geometry is restored by a passive display. Ordinary oak slabs and attached natural vines remain unchanged.',
 'Canonical CNK identities, food/combat stats and existing station mechanics remain where integration was explicitly requested. The stove keeps its CNK attached-pan design rather than adding a duplicate six-position FD grill.',
 'Custom client registries, FD HUD overlays/creative tab/particle types, custom held-arm pose and rotating held ingredient require a client mod; the port uses native feedback and the existing cookbook instead. Deprecated Comfort has no survival acquisition upstream.',
 'Native carriers retain some collision/mining/fire/blast/break-particle/prediction behavior. Pot/Pan/head-backed feasts cannot reproduce custom waterlogged voxel shapes; mats retain native carpet collision, wet rope a thin wall strip, and the safety net refuses piston movement to avoid a cached-slab ghost.',
 'Gleaming Salad uses its source particles and display brightness; it does not emit source world light. Native canvas-sign editing retains the vanilla editor background/text offsets. Selective unused chest-slot hover highlighting cannot be removed by a resource pack.',
 'Generated Backstabbing on an unsupported ordinary sword is removed while preserving other enchantments rather than rerolling the complete loader RNG list. World generation uses original filters/weights/geometry with target-version RNG/order differences.',
 'Soup default components are applied to acquired/observed stacks at native event boundaries and player refresh, rather than changing a client registry. Other packs custom soup models are preserved.',
]

def feature_coverage(native_validated):
    source=FD/'src/main/java/vectorwing/farmersdelight/common'
    mapping={name:key for key,(names,_,_) in GROUPS.items() for name in names.split()}
    rows=[]
    for folder in ['block','item','effect','event','mixin']:
        for path in sorted((source/folder).rglob('*.java')):
            if path.stem=='package-info':continue
            if path.stem not in mapping:raise ValueError('Unaudited source behavior: '+str(path))
            rows.append({'source':str(path.relative_to(FD)).replace('\\','/'),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'feature':mapping[path.stem]})
    features=[]
    for key,(_,owners,behavior) in GROUPS.items():
        actual=owners.split()
        for owner in actual:
            if not (ROOT/owner).is_file():raise ValueError('Missing feature owner: '+owner)
        features.append({'feature':key,'status':'not_applicable_deprecated_or_mod_save' if key in {'deprecated_comfort','old_mod_save_data'} else 'native_validated_with_documented_adaptations' if native_validated else 'implemented_awaiting_matching_native_validation','implementation':actual,'behavior':behavior})
    report={'scope':'All upstream block/item/effect/event/mixin behavior classes, plus recipe/registry/data coverage in the linked reports. Validation is tied to the matching Paper JAR/datapack by status.py. Rendered client acceptance remains separate.',
        'source_classes':rows,'features':features,'source_behavior_classes':len(rows),'adaptations':ADAPTATIONS,
        'additional_coverage':['reports/recipe-coverage.json','reports/world-generation.json','reports/food-integrations.json','reports/player-facing-changes.json','reports/source-inventory.json']}
    write_json(ROOT/'reports/feature-coverage.json',report)
    lines=['# Farmer\'s Delight feature coverage','','Recipes alone do not establish feature coverage. All '+str(len(rows))+' source behavior classes are mapped below. Canonical integrations and platform differences are explicit.','','| System | Status | Behavior |','| --- | --- | --- |']
    lines += [f'| {r["feature"]} | {r["status"]} | {r["behavior"]} |' for r in features]
    lines += ['','## Canonical and platform adaptations','']+['- '+s for s in ADAPTATIONS]
    (ROOT/'FEATURE-COVERAGE.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    return report
