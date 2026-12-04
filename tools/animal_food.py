"""Original FD animal-food tags mapped to canonical CNK ingredients."""
from catalog import FD,NS,canonical,read_json


def animal_food(addon,aliases):
    roles={}
    for animal,proxy in [('cat','cod'),('chicken','wheat_seeds'),('parrot','wheat_seeds'),('pig','carrot'),('rabbit','carrot')]:
        source=read_json(FD/f'src/generated/resources/data/minecraft/tags/item/{animal}_food.json')['values']
        roles['minecraft:'+animal]={'proxy':'minecraft:'+proxy,'items':[canonical(item,aliases) for item in source]}
    from wild_plants import STEW
    flowers={NS+':'+name:{'id':'minecraft:'+effect,'duration':duration} for name,(effect,duration) in STEW.items()}
    roles['minecraft:bee']={'proxy':'minecraft:poppy','items':sorted(flowers)}
    roles['minecraft:mooshroom']={'proxy':'minecraft:allium','items':sorted(flowers),'stew_effects':flowers}
    addon.changes.append({'path':'plugin/src/main/java/io/farmsteadfeast/AnimalFoods.java','kind':'source_animal_food_interactions',
        'source':'FD generated cat_food, chicken_food, parrot_food, pig_food and rabbit_food item tags; native Minecraft 26.3 mob interactions and TemptGoal.',
        'detail':'Canonical raw cod/salmon fillets feed cats; cabbage seeds, tomato seeds and rice feed chickens/parrots; whole cabbage and tomatoes feed pigs; whole cabbage feeds rabbits. Keep raw/cooked and whole/leaf distinctions. Extend existing temptation predicates without replacing native goals, speeds, fear, poses or vanilla foods. Bridge only a recognized feeding interaction through a native accepted food type, preserving original item components and restoring the canonical hand stack/count in finally. Native breeding, growth, tame/heal chances, cooldowns, sounds, ownership, creative consumption and cancellable events remain authoritative. Restore predicates on unload/death/plugin disable. No new item, recipe, prose or art; the internal goal hook is specific to the tested 26.3 runtime.'})
    return roles
