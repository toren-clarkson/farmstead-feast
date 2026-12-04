"""Place extension preparations in the existing six culinary sections."""
from catalog import CNK, NS, read_json

SECTIONS={'staple','snacks','light','hearty','feasts','desserts'}
MOREDELIGHT_SECTIONS={
    **dict.fromkeys(['diced_potatoes','bread_slice','toast','omelette','mashed_potatoes'],'staple'),
    **dict.fromkeys(['toast_with_honey','toast_with_sweet_berries','toast_with_glow_berries','toast_with_chocolate'],'snacks'),
    **dict.fromkeys(['potato_salad','chicken_salad','tomato_sandwich','toast_with_egg'],'light'),
    **dict.fromkeys(['cooked_rice_with_chicken_cuts','cooked_rice_with_beef','cooked_rice_with_porkchop','creamy_pasta_with_ham','creamy_pasta_with_chicken_cuts','diced_potatoes_with_chicken_cuts','diced_potatoes_with_beef','diced_potatoes_with_porkchop','diced_potatoes_with_egg_and_tomato','carrot_soup','simple_hamburger','hamburger_with_egg','loaded_hamburger','chicken_sandwich_with_egg_and_tomato','steak_sandwich','porkchop_sandwich','egg_with_bacon_sandwich'],'hearty'),
    'chocolate_popsicle':'desserts',
}


def category(addon,result,requested):
    namespace,name=result.split(':',1)
    if namespace=='cnk':
        source=CNK/f'cnk/data/cnk/cnk_recipe/{name}.json'
        if source.exists():
            original=read_json(source).get('category')
            if original in SECTIONS:return original
    if namespace==NS and name in MOREDELIGHT_SECTIONS:return MOREDELIGHT_SECTIONS[name]
    if namespace==NS:
        from dumplings_delight import available_names as dumpling_names,section as dumpling_section
        if name in dumpling_names():return dumpling_section(name)
        from veggies_delight import available_names as veggie_names,section as veggie_section
        if name in veggie_names():return veggie_section(name)
        from vintage_delight import available_names as vintage_names,section as vintage_section
        if name in vintage_names():return vintage_section(name)
        from barbeques_delight import SECTIONS as barbeque_sections
        if name in barbeque_sections:return barbeque_sections[name]
        from ends_delight import SECTIONS as end_sections
        if name in end_sections:return end_sections[name]
    if any(word in name for word in ['shepherd','stuffed_pumpkin','stuffed_hoglin','stuffed_sniffer_egg_block','roast_chicken_block','honey_glazed_ham_block','gleaming_salad_block','rice_roll_medley_block']):
        return 'feasts' if name.startswith('whole_') or name.endswith('_block') or name=='stuffed_hoglin' else 'hearty'
    if any(word in name for word in ['cake','pie','cookie','gelatin']):return 'desserts'
    if any(word in name for word in ['_tea','coffee','cider','juice','chocolate','popsicle','fruit','skewer']):
        if name.endswith('_seeds'):return 'staple'
        return 'snacks'
    if any(word in name for word in ['soup','stew','pasta','noodle_soup','grilled_strider','moldy_meat','plate_of_']):return 'hearty'
    if any(word in name for word in ['salad','sandwich','wrap','roll','toast']):return 'light'
    if any(word in name for word in ['seed','petal','taro','pod','cheese','rice','dough','crust','noodles','slice','cut','patty','ham','loin','ear','bark','straw','cabbage','onion','egg']):return 'staple'
    return requested if requested in SECTIONS else 'staple'
