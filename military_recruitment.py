"""Allow the owner of a completed regiment record to recruit its vanilla type."""
from military_study_catalogue import REGIMENTS
from military_study_rewards import RANKS
from script_blocks import blocks, body, scalar_fields
from script_patch import PatchContext


RECRUIT = 'yongle_maa_can_recruit_recorded'
INNOVATION_FILES = (
    '00_cultural_maa_innovations', '00_tribal_innovations', 'tgp_innovations',
)
INNOVATION_TOOLTIP_UNITS = (
    'landsknecht', 'goedendag', 'gendarme', 'picchieri', 'praetorian', 'chasseur',
    'caballero', 'hobelar', 'schiltron', 'paiks', 'sahel_horsemen', 'sarawit',
    'shenbigong', 'guanch_vaulter', 'camel_rider', 'rocket_carts', 'tiefutu',
)
GUNPOWDER_LIMIT = 'gunpowder_raise_limit_existing_gunpowder_units < gunpowder_raise_limit_existing_gunpowder_buildings'
ADDITIONAL_LIMITS = {
    'fire_lancers': GUNPOWDER_LIMIT,
    'handgunners': GUNPOWDER_LIMIT,
    'condottieri': 'has_gdp_dlc_trigger = yes',
    'torch_bearers': 'government_has_flag = government_is_nomadic',
}
ALLOW_RECORDED = f'''{RECRUIT} = {{
    is_ai = no
    is_alive = yes
    NOT = {{ exists = scope:title }}
    any_character_artifact = {{
        has_variable = yongle_is_encyclopedia
        yongle_maa_$REGIMENT$_rank >= {RANKS[-1]}
    }}
}}
'''


def recruitment_gate(unit, native, innovation):
    # Keep the entire native route and distinguish restrictions that must
    # also apply to the book route, such as powder storage and hard bans.
    if native is None:
        if not innovation:
            raise ValueError(f'Missing native recruitment route for {unit}')
        native = f'culture = {{ has_innovation = {innovation} }}'
    elif innovation:
        raise ValueError(f'{unit} has both native recruitment mechanisms')
    restrictions = [native[start:end].strip() for name, start, _, end in blocks(native)
                    if name in ('NOT', 'NOR')]
    if any(name == 'valid_for_maa_trigger' for name, *_ in blocks(native)):
        restrictions.append('NOT = { government_has_flag = government_is_merchant }')
    if unit in ('zhanmadao_infantry', 'cataphract_archers'):
        restrictions.append('OR = {' + body(native, 'OR', source=unit) + '}')
    if unit in ADDITIONAL_LIMITS:
        limit = ADDITIONAL_LIMITS[unit]
        if limit not in native:
            raise ValueError(f'Native recruitment restriction changed for {unit}')
        restrictions.append(limit)
    if unit == 'war_elephant':
        camp_access = 'domicile ?= { has_domicile_parameter = camp_reinforce_elephant_regiments_anywhere }'
        if camp_access not in native:
            raise ValueError('Native camp restriction changed for war_elephant')
        restrictions.append(f'trigger_if = {{ limit = {{ is_landless_adventurer = yes }} {camp_access} }}')
    additional = '\n            '.join(restrictions)
    return f'''
        OR = {{
            AND = {{
                {native.strip()}
            }}
            AND = {{
                {RECRUIT} = {{ REGIMENT = {unit} }}
                {additional}
            }}
        }}
    '''


def native_recruitment_overrides(game):
    """Produce exact-address mirrors so changed vanilla definitions cannot coexist."""
    innovations = {}
    outputs = {}
    for filename in INNOVATION_FILES:
        path = f'common/culture/innovations/{filename}.txt'
        original = (game / path).read_text(encoding='utf-8-sig')
        text = original
        for innovation, _, opening, end in blocks(original):
            fields = scalar_fields(original[opening + 1:end - 1])
            for name, _, _, unit in fields:
                if name != 'unlock_maa':
                    continue
                if unit in innovations:
                    raise ValueError(f'Duplicate recruitment innovation for {unit}')
                innovations[unit] = innovation
                text = PatchContext(path, 'military_recruitment.innovation').replace_in_block(
                    text, innovation, f'unlock_maa = {unit}',
                    f'custom = yongle_maa_innovation_recruits_{unit}', expected=1)
        outputs[path] = text
    if innovations.keys() != set(INNOVATION_TOOLTIP_UNITS):
        raise ValueError('Check the native innovation regiment list')

    for unit, _, filename, _, _, special, *_ in REGIMENTS:
        if special:
            continue
        path = f'common/men_at_arms_types/{filename}.txt'
        if path not in outputs:
            outputs[path] = (game / path).read_text(encoding='utf-8-sig')
        text = outputs[path]
        patch = PatchContext(path, 'military_recruitment.unit')
        definition = body(text, unit, source=path)
        has_gate = any(name == 'can_recruit' for name, *_ in blocks(definition))
        native = body(definition, 'can_recruit', source=path) if has_gate else None
        gate = recruitment_gate(unit, native, innovations.get(unit))
        if has_gate:
            definition = patch.replace_block(definition, 'can_recruit', gate, body_only=True)
        else:
            definition += f'\n    can_recruit = {{{gate}}}\n'
        outputs[path] = patch.replace_block(text, unit, definition, body_only=True)
    return outputs


def write_military_recruitment(write, game):
    outputs = native_recruitment_overrides(game)
    for path, text in outputs.items():
        write(path, text, True)
    write('common/scripted_triggers/yongle_maa_recruitment.txt', ALLOW_RECORDED, True)
    return outputs.keys()


def check_military_recruitment(mod, game, mirrors):
    overrides = native_recruitment_overrides(game)
    assert {path for path in mirrors if path.startswith((
        'common/men_at_arms_types/', 'common/culture/innovations/'))} == overrides.keys()
    for path, text in overrides.items():
        assert (mod / path).read_text(encoding='utf-8-sig').strip() == text.strip(), path
    gate = (mod / 'common/scripted_triggers/yongle_maa_recruitment.txt').read_text(encoding='utf-8-sig')
    assert gate.strip() == ALLOW_RECORDED.strip()
