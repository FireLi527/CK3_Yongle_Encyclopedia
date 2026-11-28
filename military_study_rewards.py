"""Progress and terrain choices for the military study success event."""
from decimal import Decimal

from script_blocks import blocks, scalar_fields


PENDING = 'yongle_maa_terrain_rank'
BOOK = 'yongle_maa_reward_book'
SELECTED = 'yongle_maa_terrain_selected'
THIRD_GRANTED = 'yongle_maa_third_granted'
RANKS = (1, 2, 3)


def children(text, key=None):
    return [(name, text[start + 1:end - 1]) for name, _, start, end in blocks(text)
            if key is None or name == key]


def favorable_terrain(unit_text):
    return tuple(terrain for _, table in children(unit_text, 'terrain_bonus')
                 for terrain, stats in children(table)
                 if any(Decimal(value) > 0 for _, _, _, value in scalar_fields(stats)))


def rank_value(key):
    return f'''{key}_rank = {{
    value = 0
    if = {{
        limit = {{ has_variable = {key}_successes }}
        add = var:{key}_successes
    }}
    else_if = {{
        limit = {{ has_variable = {key} }}
        add = 1
    }}
}}'''


def artifact_modifier_count(value, modifiers):
    terms = '\n'.join(
        f'    if = {{ limit = {{ has_artifact_modifier = {modifier} }} add = 1 }}'
        for modifier in modifiers)
    return f'{value} = {{\n    value = 0\n{terms}\n}}'


def terrain_card_rows(key, terrains, values, loc):
    for terrain in terrains:
        total = f'{key}_{terrain}_terrain_total'
        values.append(artifact_modifier_count(total, (f'{key}_{terrain}_study_{rank}' for rank in RANKS)))
        name = f"[GetTerrain('{terrain}').GetName]"
        score = f"[Artifact.MakeScope.ScriptValue('{total}')|0]"
        loc(f'{total}_text', f'$BULLET_WITH_TAB${name}[advantage|E]：#P +{score}#!',
            f'$BULLET_WITH_TAB${name} [advantage|E]: #P +{score}#!')


def third_reward_descriptions(units):
    return '\n'.join(f'''        triggered_desc = {{
            trigger = {{ scope:activity.var:{THIRD_GRANTED} ?= flag:yongle_maa_{unit} }}
            desc = yongle_maa_{unit}_third_unlocked
        }}''' for unit in units)


def render_rank_reward():
    return f'''scope:yongle_maa_book = {{
                if = {{
                    limit = {{ always = $CATEGORY_BONUS$ NOT = {{ has_artifact_modifier = $MODIFIER$ }} }}
                    add_artifact_modifier = $MODIFIER$
                }}
                if = {{
                    limit = {{ $UNIT$_rank < 3 }}
                    set_variable = {{ name = $UNIT$_successes value = {{ value = $UNIT$_rank add = 1 }} }}
                    if = {{
                        limit = {{ has_variable = $UNIT$_successes }}
                        if = {{
                            limit = {{ var:$UNIT$_successes = 3 NOT = {{ has_artifact_modifier = $UNIT$_third_reward }} }}
                            add_artifact_modifier = $UNIT$_third_reward
                            if = {{
                                limit = {{ has_artifact_modifier = $UNIT$_third_reward }}
                                scope:activity = {{ set_variable = {{ name = {THIRD_GRANTED} value = flag:$UNIT$ }} }}
                            }}
                        }}
                        if = {{
                            limit = {{ always = $TERRAIN$ scope:activity = {{ is_current_phase_active = yes }} }}
                            scope:activity = {{
                                set_variable = {{ name = {BOOK} value = scope:yongle_maa_book }}
                                set_variable = {{ name = {PENDING} value = scope:yongle_maa_book.var:$UNIT$_successes }}
                            }}
                        }}
                    }}
                }}
                set_variable = {{ name = $UNIT$ value = yes }}
            }}'''


def render_terrain_choice(terrains_by_unit, contributions, loc, activity, choice, outcome):
    options = []
    descriptions = []
    for terrain in sorted({terrain for options in terrains_by_unit.values() for terrain in options}):
        name = f"[GetTerrain('{terrain}').GetName]"
        option = f'yongle_maa_choose_terrain_{terrain}'
        result = f'yongle_maa_chosen_terrain_{terrain}'
        loc(option, f'{name}优势 +1', f'{name} advantage +1')
        loc(result, f'大典载明了在{name}统兵的经验，装备者获得该地形的统帅优势 +1。',
            f'The Encyclopedia records how to command in {name}, granting its wearer +1 advantage there.')
        descriptions.append(f'''        triggered_desc = {{
            trigger = {{ scope:activity.var:{SELECTED} ?= flag:{terrain} }}
            desc = {result}
        }}''')
        units = [unit for unit, choices in terrains_by_unit.items() if terrain in choices]
        flags = ' '.join(f'var:{choice} = flag:{unit}' for unit in units)
        choices = []
        for unit in units:
            for rank in RANKS:
                modifier = f'{unit}_{terrain}_study_{rank}'
                contributions.append(f'{modifier} = {{ {terrain}_advantage = 1 }}')
                loc(modifier, f'考察心得 · {name}', f'Fieldwork Lessons: {name}')
                branch = 'if' if not choices else 'else_if'
                choices.append(f'''            {branch} = {{
                limit = {{ var:{choice} = flag:{unit} var:{PENDING} = {rank} }}
                var:{BOOK} = {{
                    if = {{
                        limit = {{ NOT = {{ has_artifact_modifier = {modifier} }} }}
                        add_artifact_modifier = {modifier}
                    }}
                }}
                remove_variable = {PENDING}
                set_variable = {{ name = {SELECTED} value = flag:{terrain} }}
            }}''')
        options.append(f'''    option = {{
        name = {option}
        trigger = {{
            scope:activity ?= {{
                OR = {{ {flags} }}
            }}
        }}
        if = {{
            limit = {{ yongle_maa_can_choose_terrain = yes }}
            scope:activity = {{
                add_activity_log_entry = {{
                    key = yongle_maa_terrain_log
                    tags = {{ completed }}
                    character = root
                    show_in_conclusion = yes
{chr(10).join(choices)}
                }}
            }}
            if = {{
                limit = {{ scope:activity.var:{SELECTED} ?= flag:{terrain} }}
                trigger_event = yongle_maa.0006
            }}
        }}
    }}''')
    guard = f'''yongle_maa_can_choose_terrain = {{
    this = scope:host
    scope:activity ?= {{
        has_activity_type = {activity}
        var:{outcome} ?= flag:success
        has_variable = {PENDING}
        var:{BOOK} ?= {{ artifact_owner = scope:host has_variable = yongle_is_encyclopedia }}
    }}
}}'''
    event = f'''yongle_maa.0008 = {{
    type = activity_event
    title = yongle_maa_terrain_title
    desc = yongle_maa_terrain_desc
    theme = learning
    left_portrait = root
    trigger = {{ yongle_maa_can_choose_terrain = yes }}
{chr(10).join(options)}
}}'''
    loc('yongle_maa_terrain_title', '择一地形记入大典', 'A Lesson in Terrain')
    loc('yongle_maa_terrain_desc', '此番考察已足以成稿。就这支兵团最擅长作战的地形而言，哪一种经验最值得收入大典？',
        'There is enough here for a manuscript. Which of the regiment’s favored terrains offers the lesson most worth recording?')
    loc('yongle_maa_terrain_log_title', '录入地形心得', 'Terrain Lessons Recorded')
    loc('yongle_maa_terrain_log', '[CHARACTER.GetShortUIName|U]将一项地形心得收入大典。',
        '[CHARACTER.GetShortUIName|U] recorded a lesson in terrain in the Encyclopedia.')
    return guard, event, '\n'.join(descriptions)
