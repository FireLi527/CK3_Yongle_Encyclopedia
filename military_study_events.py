"""Fieldwork events, activity funding and success calculation."""

import json
from pathlib import Path

from military_study_encounter_catalogue import (
    ENCOUNTER_FILTERS, ENCOUNTER_LOCATIONS, EVENTS, KNIGHT_EVENTS, REGIMENT_TOPICS, TEMPORARY_BONUS_YEARS, TRAIT_REWARD_XP,
)
from military_study_trait_bonuses import MILITARY_TRAIT_STUDIES

FUNDING = (
    ('fieldwork_option', 0, 50, '自备资料', 'Use Existing Materials',
     '带上手头的兵书和抄本，到操练场逐一查验。',
     'Bring the manuals and copies already at hand and check them against the drills.'),
    ('funded_fieldwork', 25, 60, '备齐考察物资', 'Fund the Fieldwork',
     '预备器械和纸墨，好让我边看演练边记下阵式。',
     'Lay in equipment, ink and paper so I can record the formations as they are demonstrated.'),
    ('intensive_fieldwork', 60, 70, '聘请教头', 'Hire Instructors',
     '请熟悉这支兵团的教头讲解阵式，遇到疑处便让兵士再演一遍。',
     'Hire instructors who know the regiment’s formations and can have the soldiers repeat a drill when needed.'),
)
FIELDWORK_LENGTHS = ((90, 4), (120, 5), (150, 6), (180, 7))
PARTICIPANT_FLAVOR_EVENTS = {10, 13, 16, 22, 25, 30, 33}



# These two old bonuses remain defined for saves where their timer is still running.
LEGACY_FIELDWORK_MODIFIERS = {'bow_practice', 'trait_study_forder'}

FIELDWORK_MODIFIERS = {
    'rehearsed_drills': ('icon = prowess_positive prowess = 1', '分组操练的心得', 'Lessons from Divided Drills'),
    'shared_drills': ('icon = prowess_positive prowess = 1', '一同操练', 'Training Together'),
    'late_watch': ('icon = stress_negative stress_gain_mult = 0.10', '夜半校稿', 'Late Hours at the Desk'),
    'drill_mediator': ('icon = diplomacy_positive diplomacy = 1', '演练场上说和', 'Mediator on the Drill Ground'),
    'route_notes': ('icon = travel_speed_positive movement_speed = 0.05', '行军路线笔记', 'Marching Route Notes'),
    'workshop_fatigue': ('icon = martial_negative martial = -1', '军械作坊里的苦工', 'Worn Out in the Workshop'),
    'signal_notes': ('icon = learning_positive learning = 1', '各地军中口令', 'Notes on Military Calls'),
    'public_drill': ('icon = prestige_positive monthly_prestige_gain_mult = 0.05', '当众演练', 'Public Drill'),
    'staff_planning': ('icon = martial_positive martial = 1', '沙盘推演心得', 'Lessons from the Sand Table'),
    'bow_practice': ('icon = prowess_mixed trait_track_bow_xp_gain_mult = 0.15', '侧风射术', 'Shooting in a Crosswind'),
    'shield_practice': ('icon = prowess_positive prowess = 1', '盾列补位心得', 'Lessons from Closing the Shield Line'),
    'marching_studies': ('icon = martial_positive monthly_martial_lifestyle_xp_gain_mult = 0.10', '行军推演心得', 'Lessons from Planning a March'),
    **{f'trait_study_{trait}': fields for trait, fields in MILITARY_TRAIT_STUDIES.items()},
}


def funding_options():
    return '\n'.join(
        f'            yongle_maa_{name} = {{ ' + ('default = yes' if not cost else f'cost = {{ gold = {{ value = {cost} }} }}') + ' }'
        for name, cost, *_ in FUNDING
    )


def chance_tooltip(delta):
    magnitude = abs(delta)
    if magnitude < 5:
        increase = ('略微提高', 'increases slightly')
        decrease = ('略微降低', 'decreases slightly')
    elif magnitude < 10:
        increase = ('提高', 'increases')
        decrease = ('降低', 'decreases')
    else:
        increase = ('大幅提高', 'increases significantly')
        decrease = ('大幅降低', 'decreases significantly')
    zh, en = increase if delta > 0 else decrease
    color = '#positive_value' if delta > 0 else '#negative_value'
    return f'#high 录入成功率#!{color} {zh}#!', f'#high Recording chance#! {color} {en}#!'


def fieldwork_days(duration, encounters):
    return tuple(duration * step // (encounters + 1) for step in range(1, encounters + 1))


def render_fieldwork_schedule():
    branches = []
    for duration, encounters in FIELDWORK_LENGTHS:
        timing = '\n'.join(
            f'            trigger_event = {{ on_action = yongle_maa_fieldwork_pulse days = {day} }}'
            for day in fieldwork_days(duration, encounters))
        branches.append(f'''        1 = {{
            scope:activity = {{ progress_activity_phase_after = {{ days = {duration} }} }}
{timing}
            trigger_event = {{ id = yongle_maa.0005 days = {duration - 1} }}
        }}''')
    return '\n'.join(branches)


def encounter_filter(number, choice):
    topic = ENCOUNTER_FILTERS.get(number)
    if topic is None:
        return ''
    filters = ' '.join(
        f'var:{choice} = flag:yongle_maa_{unit}'
        for unit, topics in REGIMENT_TOPICS.items() if topic in topics)
    if not filters:
        raise ValueError(f'No eligible regiments for encounter {number} ({topic})')
    return f' OR = {{ {filters} }}'


def load_encounter_text():
    source = Path(__file__).parent / 'texts' / 'military-encounters.json'
    text = json.loads(source.read_text(encoding='utf-8-sig'))
    expected = {str(number) for number, _ in EVENTS}
    if not isinstance(text, dict) or text.keys() != expected:
        raise ValueError(f'{source.name}: expected exactly these event IDs: {", ".join(sorted(expected))}')
    for number, options in EVENTS:
        event = text[str(number)]
        for language in ('zh', 'en'):
            label = f'{source.name}: event {number}, {language}'
            localized = event.get(language) if isinstance(event, dict) else None
            if not isinstance(localized, dict):
                raise ValueError(f'{label}: missing text')
            fields = ('title', 'description')
            if number in PARTICIPANT_FLAVOR_EVENTS:
                fields += ('participant_description',)
            for field in fields:
                value = localized.get(field)
                if not isinstance(value, str) or not value.strip():
                    raise ValueError(f'{label}: {field} must be nonempty text')
            labels = localized.get('options')
            if not isinstance(labels, list) or len(labels) != len(options):
                raise ValueError(f'{label}: expected {len(options)} option labels')
            if not all(isinstance(value, str) and value.strip() for value in labels):
                raise ValueError(f'{label}: each option label must be nonempty text')
    return text


def render_trait_reward_effect(name, trait, track=''):
    return f'''yongle_maa_grant_study_{name}_effect = {{
    if = {{
        limit = {{ NOT = {{ has_trait = {trait} }} }}
        add_trait = {trait}
    }}
    if = {{
        limit = {{
            has_trait = {trait}
            NOT = {{ has_trait_xp = {{ trait = {trait}{track} value >= 100 }} }}
        }}
        add_trait_xp = {{ trait = {trait}{track} value = {TRAIT_REWARD_XP} }}
    }}
}}'''


def write_fieldwork(write, loc, choice):
    text = load_encounter_text()
    base_chance = FUNDING[0][2]
    funding = '\n'.join(f'''        if = {{
            limit = {{ has_activity_option = {{ category = yongle_maa_program option = yongle_maa_{name} }} }}
            add = {{ value = {chance - base_chance} desc = yongle_maa_{name} }}
        }}''' for name, cost, chance, *_ in FUNDING if cost)
    write('common/script_values/yongle_maa_fieldwork_values.txt', f'''yongle_maa_success_chance = {{
    value = 0
    if = {{
        limit = {{ has_activity_type = activity_yongle_military_study }}
        add = {{ value = {base_chance} desc = yongle_maa_chance_base }}
{funding}
        if = {{
            limit = {{ has_variable = yongle_maa_chance_delta }}
            add = {{ value = var:yongle_maa_chance_delta desc = yongle_maa_chance_encounters }}
        }}
        min = 10
        max = 90
    }}
}}
yongle_maa_failure_chance = {{
    value = 100
    subtract = yongle_maa_success_chance
}}
''', True)
    write('common/scripted_triggers/yongle_maa_fieldwork_triggers.txt', '''yongle_maa_encounter_available_trigger = {
    is_alive = yes
    NOT = { yongle_is_archive_keeper_trigger = yes }
    involved_activity ?= {
        this = scope:yongle_maa_encounter_activity
        has_activity_type = activity_yongle_military_study
        is_current_phase_active = yes
        has_variable = yongle_maa_chance_delta
        NOT = { has_variable = yongle_maa_settled }
    }
}
yongle_maa_attending_knight_trigger = {
    is_alive = yes
    NOR = { yongle_is_archive_keeper_trigger = yes has_trait = yongle_painted_knight_trait }
    this != scope:yongle_maa_encounter_activity.activity_host
    is_knight_of = scope:yongle_maa_encounter_activity.activity_host
    involved_activity ?= scope:yongle_maa_encounter_activity
    location = scope:yongle_maa_encounter_activity.activity_location
}''', True)
    write('common/scripted_effects/yongle_maa_fieldwork_effects.txt', f'''{render_trait_reward_effect('trait', '$TRAIT$')}

{render_trait_reward_effect('tourney', 'tourney_participant', ' track = $TRACK$')}

yongle_maa_grant_temporary_bonus_effect = {{
    hidden_effect = {{ remove_character_modifier = $MODIFIER$ }}
    add_character_modifier = {{ modifier = $MODIFIER$ years = {TEMPORARY_BONUS_YEARS} }}
}}

yongle_maa_schedule_encounters_effect = {{
    scope:activity = {{
        set_variable = {{ name = yongle_maa_chance_delta value = 0 }}
        save_scope_as = yongle_maa_encounter_activity
    }}
    random_list = {{
{render_fieldwork_schedule()}
    }}
}}''', True)
    situational_events = ENCOUNTER_FILTERS.keys() | ENCOUNTER_LOCATIONS.keys()
    pool = '\n'.join(f'        {15 if number in situational_events else 10} = yongle_maa_encounter.{number:04d}'
                     for number, _ in EVENTS)
    write('common/on_action/activities/yongle_maa_fieldwork_on_actions.txt', f'''yongle_maa_fieldwork_pulse = {{
    trigger = {{ yongle_maa_encounter_available_trigger = yes }}
    random_events = {{
{pool}
    }}
}}''', True)
    events = ['namespace = yongle_maa_encounter']
    for number, options in EVENTS:
        key = f'yongle_maa_encounter_{number}'
        zh, en = (text[str(number)][language] for language in ('zh', 'en'))
        loc(f'{key}_title', zh['title'], en['title'])
        loc(f'{key}_desc', zh['description'], en['description'])
        description = f'    desc = {key}_desc'
        if number in PARTICIPANT_FLAVOR_EVENTS:
            participant = f'{key}_participant_desc'
            loc(participant, zh['participant_description'], en['participant_description'])
            description = f'''    desc = {{
        desc = {key}_desc
        triggered_desc = {{
            trigger = {{ exists = scope:yongle_maa_encounter_knight }}
            desc = {participant}
        }}
    }}'''
        choices = []
        for index, ((delta, effect, requirement), chinese, english) in enumerate(
            zip(options, zh['options'], en['options']), 1
        ):
            option = f'{key}_{index}'
            loc(option, chinese, english)
            loc(f'{option}_tt', *chance_tooltip(delta))
            choices.append(f'''    option = {{
        name = {option}
        trigger = {{ yongle_maa_encounter_available_trigger = yes {requirement} }}
        custom_tooltip = {option}_tt
        hidden_effect = {{
            scope:yongle_maa_encounter_activity = {{ change_variable = {{ name = yongle_maa_chance_delta add = {delta} }} }}
        }}
        {effect}
    }}''')
        eligibility = encounter_filter(number, choice)
        if location := ENCOUNTER_LOCATIONS.get(number):
            eligibility += f' activity_location ?= {{ {location} }}'
        knight_gate = ''
        knight_portrait = ''
        knight_setup = ''
        if number in KNIGHT_EVENTS:
            knight_gate = ' any_attending_character = { yongle_maa_attending_knight_trigger = yes }'
            knight_portrait = '    right_portrait = scope:yongle_maa_encounter_knight'
        elif number in PARTICIPANT_FLAVOR_EVENTS:
            knight_portrait = '''    right_portrait = {
        character = scope:yongle_maa_encounter_knight
        trigger = { exists = scope:yongle_maa_encounter_knight }
    }'''
        if number in KNIGHT_EVENTS or number in PARTICIPANT_FLAVOR_EVENTS:
            knight_setup = '''
        clear_saved_scope = yongle_maa_encounter_knight
        scope:yongle_maa_encounter_activity = {
            random_attending_character = {
                limit = { yongle_maa_attending_knight_trigger = yes }
                save_scope_as = yongle_maa_encounter_knight
            }
        }'''
        events.append(f'''yongle_maa_encounter.{number:04d} = {{
    type = activity_event
    title = {key}_title
{description}
    theme = learning
    left_portrait = root
{knight_portrait}
    trigger = {{
        yongle_maa_encounter_available_trigger = yes
        scope:yongle_maa_encounter_activity = {{ NOT = {{ has_variable = {key}_seen }}{eligibility}{knight_gate} }}
    }}
    immediate = {{
        scope:yongle_maa_encounter_activity = {{ set_variable = {{ name = {key}_seen value = yes }} }}{knight_setup}
    }}
{chr(10).join(choices)}
}}''')
    write('events/yongle_maa_encounters.txt', '\n'.join(events), True)
    write('common/modifiers/yongle_maa_fieldwork_modifiers.txt', '\n'.join(
        f'yongle_maa_{key} = {{ {modifier} }}' for key, (modifier, _, _) in FIELDWORK_MODIFIERS.items()), True)
    write('common/opinion_modifiers/yongle_maa_fieldwork_opinions.txt',
          'yongle_maa_trained_together = { opinion = 15 }', True)
    chance = "[Activity.MakeScope.ScriptValue('yongle_maa_success_chance')]"
    breakdown = "[GuiScope.SetRoot(Activity.MakeScope).GetScriptValueBreakdown('yongle_maa_success_chance')]"
    write('gui/activity_window_widgets/yongle_maa_success_chance.gui', f'''hbox = {{
    name = "yongle_maa_success_chance"
    spacing = 5
    datacontext = "[ActivityWindow.GetActivity]"
    visible = "[And(EqualTo_string(ActivityType.GetKey(), 'activity_yongle_military_study'), Not(Activity.IsComplete))]"
    text_single = {{
        text = "yongle_maa_live_success_chance"
        align = nobaseline
        max_width = 200
    }}
    progressbar_standard = {{
        layoutpolicy_horizontal = expanding
        size = {{ 200 30 }}
        value = "{chance}"
        max = 100
        min = 0
        using = Progressbar_Changed_Animation
        datacontext = "{breakdown}"
        tooltip_visible = "[ValueBreakdown.HasTooltip]"
        tooltipwidget = {{
            widget_value_breakdown_tooltip = {{
                datacontext = "{breakdown}"
            }}
        }}
        marker = {{
            name = "current_value"
            widget = {{
                icon = {{
                    size = {{ 25 25 }}
                    position = {{ -20 2 }}
                    texture = "gfx/interface/progressbars/progressbar_center_glow.dds"
                    color = {{ 0.80 0.90 1 0.9 }}
                }}
            }}
        }}
    }}
}}''', True)
    displayed_chance = "[Activity.MakeScope.ScriptValue('yongle_maa_success_chance')|V0]%"
    loc('yongle_maa_live_success_chance', f'#high 录入成功率#!：{displayed_chance}', f'#high Recording chance#!: {displayed_chance}')
    loc('yongle_maa_chance_base', '基础成功率', 'Base chance')
    loc('yongle_maa_chance_encounters', '现场考察事件', 'Fieldwork events')
    for key, (_, chinese, english) in FIELDWORK_MODIFIERS.items():
        loc(f'yongle_maa_{key}', chinese, english)
    loc('yongle_maa_trained_together', '散操后谈心', 'Talked After the Drill')
    loc('yongle_maa_knight_trial_success', '骑士按号令走完了整套阵式', 'The knight follows the calls through the entire formation')
    loc('yongle_maa_knight_trial_failure', '号令乱了，骑士受伤', 'The calls go awry and the knight is wounded')
    funding_effects = {
        'funded_fieldwork': ('少许提升#high 录入成功率#!', 'Slightly improves #high recording chance#!'),
        'intensive_fieldwork': ('显著提升#high 录入成功率#!', 'Significantly improves #high recording chance#!'),
    }
    for name, cost, _, chinese, english, description, description_en in FUNDING:
        loc(f'yongle_maa_{name}', chinese, english)
        text = f'#weak {description}#!'
        text_en = f'#weak {description_en}#!'
        if cost:
            effect, effect_en = funding_effects[name]
            text = f'$BULLET_WITH_TAB${effect}\n\n{text}'
            text_en = f'$BULLET_WITH_TAB${effect_en}\n\n{text_en}'
        loc(f'yongle_maa_{name}_desc', text, text_en)
