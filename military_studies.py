"""Local military study activity and the Encyclopedia's regiment catalogue."""
from struct import unpack_from

from military_recruitment import INNOVATION_TOOLTIP_UNITS
from military_study_encounter_catalogue import (
    ENCOUNTER_FILTERS, ENCOUNTER_LOCATIONS, KNIGHT_EVENTS, REGIMENT_TOPICS,
    TEMPORARY_BONUS_YEARS, TRAIT_REWARD_XP,
    temporary_bonus, tourney_reward, trait_reward, trait_study,
)
from military_study_catalogue import REGIMENTS
from military_study_events import (
    EVENTS, FIELDWORK_LENGTHS, FIELDWORK_MODIFIERS, FUNDING, LEGACY_FIELDWORK_MODIFIERS, PARTICIPANT_FLAVOR_EVENTS, encounter_filter, fieldwork_days, funding_options, write_fieldwork,
)
from military_study_pages import PAGE_SIZE, page_ids, render_pages
from military_study_references import (
    AUTHORIZED_STUDY, AVAILABLE, BROWSE, CANDIDATES, CHANCE, DESTINATION, LEGACY_TIER_PENALTY, LORD, PERMIT, PERMIT_USE_OPTION, REQUEST, REQUESTER, SOURCE, UNIT,
    REFERENCE_LINK_FLAG, REFERENCE_LINK_GUI, render_reference_link_gui,
    permit_menu_options, reference_choice, reference_menu_option, write_references,
)
from military_study_rewards import (
    BOOK, PENDING, RANKS, THIRD_GRANTED, artifact_modifier_count, children, favorable_terrain,
    rank_value, render_rank_reward, render_terrain_choice, terrain_card_rows, third_reward_descriptions,
)
from military_study_trait_bonuses import COMMANDER_STUDIES, MARTIAL_LIFESTYLE_STUDIES
from script_blocks import body, scalar_fields
from script_patch import PatchContext


# Unit IDs are also the save keys. Keep them stable when expanding the list.
LEGACY_UNITS = (
    ('longbowmen', 'archers', '00_cultural_maa_types', '长弓手', 'Longbowmen'),
    ('huscarl', 'heavy_infantry', '00_cultural_maa_types', '侍卫', 'Huscarls'),
    ('cataphract', 'heavy_cavalry', '00_cultural_maa_types', '铁甲圣骑兵', 'Cataphracts'),
    ('vigmen', 'archers', '01_fp1_maa_types', '维格曼', 'Vigmen'),
    ('bondi', 'pikemen', '01_fp1_maa_types', '邦迪', 'Bondí'),
    ('varangian_veterans', 'heavy_infantry', '01_fp1_maa_types', '瓦兰吉老兵', 'Varangian Veterans'),
    ('zhanmadao_infantry', 'heavy_infantry', '10_tgp_maa_types', '斩马刀队', 'Zhanmadao Infantry'),
    ('burenjia', 'heavy_infantry', '10_tgp_maa_types', '步人甲士', 'Burenjia Infantry'),
    ('black_armor_cavalry', 'heavy_cavalry', '10_tgp_maa_types', '玄甲军', 'Black-Armored Cavalry'),
    ('shenbigong', 'archers', '00_cultural_maa_types', '神臂弓手', 'Shenbigong'),
    ('fire_lancers', 'gunpowder', '10_tgp_maa_types', '飞火枪兵', 'Fire Lancers'),
    ('rocket_carts', 'archers', '10_tgp_maa_types', '火箭战车', 'Rocket Carts'),
)
LEGACY = {row[0]: row for row in LEGACY_UNITS}
UNIT_RULES = {unit: (distinctive, currency, special, reward, amount)
              for unit, _, _, distinctive, currency, special, reward, amount in REGIMENTS}
UNITS = tuple(LEGACY.get(unit, (unit, category, file, f'${unit}$', f'${unit}$'))
              for unit, category, file, _, _, special, _, _ in REGIMENTS if not special)
CATEGORY_CONTRIBUTORS = {
    unit for unit, _, source, distinctive, _, special, _, _ in REGIMENTS
    if not special and (distinctive or source == '00_maa_types')
}
CATEGORIES = {
    'archers': ('弓兵', 'Archers'),
    'heavy_infantry': ('重步兵', 'Heavy Infantry'),
    'heavy_cavalry': ('重骑兵', 'Heavy Cavalry'),
    'pikemen': ('长枪兵', 'Pikemen'),
    'gunpowder': ('火器兵', 'Gunpowder'),
    'light_cavalry': ('轻骑兵', 'Light Cavalry'),
    'skirmishers': ('散兵', 'Skirmishers'),
    'siege_weapon': ('攻城武器', 'Siege Weapons'),
    'archer_cavalry': ('弓骑兵', 'Horse Archers'),
    'elephant_cavalry': ('象骑兵', 'Elephant Cavalry'),
    'camel_cavalry': ('骆驼骑兵', 'Camel Cavalry'),
}
OWN_BROWSE = 'yongle_maa.0011'
ACTIVITY = 'activity_yongle_military_study'
INTENT = 'yongle_maa_study_intent'
CHOICE = 'yongle_maa_choice'
FIELDWORK_STARTED = 'yongle_maa_fieldwork_started'
SETTLED = 'yongle_maa_settled'
OUTCOME = 'yongle_maa_outcome'
CANCEL_GUI = 'yongle_maa_discard_pending_study'
HUD_PATH = 'gui/hud.gui'
PLANNING_CLEANUP = f'''
widget = {{
    name = "{CANCEL_GUI}"
    size = {{ 1 1 }}
    alwaystransparent = yes

    state = {{
        name = discard_pending_study
        trigger_when = "[And(IsDefaultGUIMode, And(Not(IsGameViewOpen('activity_list_detail_host_window')), And(Not(IsGameViewOpen('activity_planner')), GetScriptedGui('{CANCEL_GUI}').IsValid(GuiScope.SetRoot(GetPlayer.MakeScope).End))))]"
        on_start = "[GetScriptedGui('{CANCEL_GUI}').Execute(GuiScope.SetRoot(GetPlayer.MakeScope).End)]"
    }}
}}
'''
DECISION_IMAGE = 'gfx/interface/illustrations/decisions/decision_recruitment.dds'
PHASE_ICON = 'gfx/interface/icons/activity_phases/yongle_maa_fieldwork.dds'
NATIVE_PHASE_ICON = 'gfx/interface/icons/activity_phases/phase_surveying.dds'
ACTIVITY_ART = {
    PHASE_ICON: NATIVE_PHASE_ICON,
    f'gfx/interface/icons/activities/{ACTIVITY}.dds': 'gfx/interface/icons/activities/activity_survey.dds',
    f'gfx/interface/icons/activities/{ACTIVITY}_header.dds': 'gfx/interface/icons/activities/activity_survey_header.dds',
    'gfx/interface/icons/activity_option_categories/yongle_maa_program.dds': 'gfx/interface/icons/activity_option_categories/adult_education_option_books.dds',
    'gfx/interface/icons/activity_types/yongle_maa_fieldwork_option_icon.dds': 'gfx/interface/icons/activity_types/imperial_examination_focus_martial_icon.dds',
    'gfx/interface/illustrations/activity_types/yongle_maa_fieldwork_option.dds': 'gfx/interface/illustrations/activity_types/imperial_examination_focus_martial.dds',
}
for funded_option, cost, *_ in FUNDING:
    if cost:
        ACTIVITY_ART[f'gfx/interface/icons/activity_types/yongle_maa_{funded_option}_icon.dds'] = ACTIVITY_ART['gfx/interface/icons/activity_types/yongle_maa_fieldwork_option_icon.dds']
        ACTIVITY_ART[f'gfx/interface/illustrations/activity_types/yongle_maa_{funded_option}.dds'] = ACTIVITY_ART['gfx/interface/illustrations/activity_types/yongle_maa_fieldwork_option.dds']
INTENT_ICON = 'intent_study_hard'
ILLUSTRATION_SIZE = (170, 100)
REGIMENT_TEXT_WIDTH = 230
HAS_BOOK = 'any_character_artifact = { has_variable = yongle_is_encyclopedia }'
SAVE_BOOK = '''random_character_artifact = {
    limit = { has_variable = yongle_is_encyclopedia }
    save_scope_as = yongle_maa_book
}'''


def write_study_planning_cleanup(write, game):
    native = (game / HUD_PATH).read_text(encoding='utf-8-sig')
    write(HUD_PATH, native + PLANNING_CLEANUP, True)
    return HUD_PATH


def write_military_studies(write, mod, game, zh, en):
    def loc(key, chinese, english):
        zh[key] = chinese
        en[key] = english

    write_fieldwork(write, loc, CHOICE)
    write_references(write, loc, (unit for unit, *_ in UNITS), ACTIVITY, CHOICE)
    native_paths = {file: f'common/men_at_arms_types/{file}.txt' for _, _, file, *_ in UNITS}
    native = {file: (game / path).read_text(encoding='utf-8-sig') for file, path in native_paths.items()}
    events = ['namespace = yongle_maa\n']
    values = []
    eligibility = []
    selections = {category: [] for category in CATEGORIES}
    selection_categories = []
    reference_selections = {category: [] for category in CATEGORIES}
    reference_categories = []
    category_eligibility = []
    settlements = []
    contributions = []
    category_options = []
    terrains_by_unit = {}
    unit_cards = {category: [] for category in CATEGORIES}
    for unit, category, file, chinese, english in UNITS:
        key = f'yongle_maa_{unit}'
        modifier = f'{key}_contribution'
        flag = f'flag:{key}'
        loc(modifier, f'兵种编撰 · {chinese}', f'Regiment Study: {english}')
        _, _, _, reward_key, reward_value = UNIT_RULES[unit]
        contributes = unit in CATEGORY_CONTRIBUTORS
        main_stat = 'siege_value' if category == 'siege_weapon' else 'damage'
        contributions.append(f'{modifier} = {{ {category}_{main_stat}_mult = {"0.01" if contributes else "0"} }}')
        third = f'{key}_third_reward'
        contributions.append(f'{third} = {{ {reward_key} = {reward_value} }}')
        loc(third, f'兵种考察 · {chinese}心得', f'Regiment Study: Lessons from the {english}')
        detail = f"[GetModifier('{third}').GetDescWithBulletPointEffects]"
        loc(f'{third}_text', detail, detail)
        loc(f'{key}_third_unlocked', f'第三次考察完成，大典获得以下修正。\n{detail}',
            f'The third study grants the Encyclopedia this modifier.\n{detail}')
        values.append(artifact_modifier_count(f'{third}_applied', (third,)))
        values.append(rank_value(key))
        values.append(f'{modifier}_applied = {{ value = 0 if = {{ limit = {{ has_artifact_modifier = {modifier} }} add = 1 }} }}')
        description = f"[GetModifier('{modifier}').GetDescWithBulletPointEffects]"
        loc(f'{modifier}_text', description, description)
        native_unit = body(native[file], unit, source=native_paths[file])
        terrains = favorable_terrain(native_unit)
        terrains_by_unit[key] = terrains
        count = f"[Artifact.MakeScope.ScriptValue('{key}_rank')|0]"
        loc(f'{key}_rank_text', f'成功考察 {count}/3', f'Successful studies {count}/3')
        terrain_card_rows(key, terrains, values, loc)
        fields = {name: value for name, _, _, value in scalar_fields(native_unit)}
        if fields['type'] != category:
            raise ValueError(f'Unexpected vanilla category for {unit}')
        eligible = f'any_maa_regiment = {{ is_maa_type = {unit} }}'
        eligibility.append(f'{key}_eligible = {{ {eligible} yongle_maa_needs_study = {{ UNIT = {unit} }} }}')
        selections[category].append((f'{key}_eligible = yes', f'''    option = {{
        name = {key}_name
        trigger = {{ {key}_eligible = yes }}
        hidden_effect = {{
            if = {{
                limit = {{ {key}_eligible = yes }}
                remove_variable = {SOURCE}
                set_variable = {{ name = {CHOICE} value = {flag} }}
                open_view_data = {{ view = activity_list_detail_host_window data = activity_type:{ACTIVITY} player = root }}
            }}
        }}
    }}'''))
        reference_selections[category].append((
            f'yongle_maa_can_request_unit = {{ UNIT = {unit} }}', reference_choice(unit, key)))
        settlements.append(f'''    else_if = {{
        limit = {{ scope:activity.var:{CHOICE} = {flag} yongle_maa_needs_study = {{ UNIT = {unit} }} }}
        scope:yongle_maa_book = {{
            random_list = {{
                1 = {{
                    modifier = {{ factor = scope:activity.yongle_maa_success_chance }}
                    scope:activity = {{ set_variable = {{ name = {OUTCOME} value = flag:success }} }}
                    root = {{ yongle_maa_success_reward = {{ UNIT = {key} REGIMENT = {unit} MODIFIER = {modifier} TERRAIN = {'yes' if terrains else 'no'} CATEGORY_BONUS = {'yes' if contributes else 'no'} }} }}
                }}
                1 = {{
                    modifier = {{ factor = scope:activity.yongle_maa_failure_chance }}
                    scope:activity = {{ set_variable = {{ name = {OUTCOME} value = flag:failure }} }}
                    root = {{ yongle_maa_failure_reward = yes }}
                }}
            }}
        }}
    }}''')
        image = regiment_image(game, unit, fields, native_unit)
        image_header = (game / image).read_bytes()
        height, width = unpack_from('<II', image_header, 12)
        render_width, render_height = ILLUSTRATION_SIZE
        if image_header[:4] != b'DDS ' or width * render_height != height * render_width:
            raise ValueError(f'Unexpected regiment illustration aspect ratio: {image}')
        unit_cards[category].append(render_regiment_card(unit, key, image, terrains, contributes))
        stats = [fields.get(stat, '0') for stat in ('damage', 'toughness', 'pursuit', 'screen')]
        loc(f'{key}_name', chinese, english)
        loc(f'{key}_detail', '基础数值\n伤害 {}　坚韧 {}　追击 {}　掩护 {}\n已收录。'.format(*stats),
            'Base stats\nDamage {}   Toughness {}   Pursuit {}   Screen {}\nRecorded.'.format(*stats))

    for index, (category, labels) in enumerate(CATEGORIES.items(), 20):
        counter = f'yongle_maa_count_{category}'
        widget = f'yongle_maa_{category}_view'
        write(f'gui/event_window_widgets/{widget}.gui', render_regiment_list(widget, unit_cards[category]), True)
        terms = '\n'.join(f'    if = {{ limit = {{ has_variable = yongle_maa_{unit} }} add = 1 }}'
                          for unit, unit_category, *_ in UNITS if unit_category == category)
        values.append(f'{counter} = {{\n    value = 0\n{terms}\n}}')
        selection_name = f'yongle_maa_pick_{category}'
        category_trigger = f'{selection_name}_available'
        loc(selection_name, *labels)
        own_event = f'yongle_maa.{index + 80:04d}'
        reference_event = f'yongle_maa.{index + 100:04d}'
        reference_trigger = f'{selection_name}_reference_available'
        category_page = (index - 20) // PAGE_SIZE
        for source, unit_event, available, rows, category_rows, description in (
            (OWN_BROWSE, own_event, category_trigger, selections[category],
             selection_categories, 'yongle_maa_pick_unit_desc'),
            (BROWSE, reference_event, reference_trigger, reference_selections[category],
             reference_categories, 'yongle_maa_reference_pick_desc'),
        ):
            unit_conditions = ' '.join(check for check, _ in rows)
            category_eligibility.append(f'{available} = {{ OR = {{ {unit_conditions} }} }}')
            category_rows.append((f'{available} = yes', f'''    option = {{
        name = {selection_name}
        trigger = {{ {available} = yes }}
        hidden_effect = {{ trigger_event = {unit_event} }}
    }}'''))
            back = page_ids(source, len(CATEGORIES))[category_page]
            events.extend(render_pages(unit_event, rows, f'''    type = character_event
    title = {selection_name}
    desc = {description}
    theme = learning
    trigger = {{ yongle_maa_can_plan = yes {available} = yes }}''', f'''    option = {{
        name = yongle_catalogue_back
        hidden_effect = {{ trigger_event = {back} }}
    }}
    option = {{ name = yongle_close }}'''))
        category_options.append(f'''    option = {{
        name = {selection_name}
        trigger = {{ scope:yongle_maa_book ?= {{ {counter} > 0 }} }}
        trigger_event = yongle_maa.{index:04d}
    }}''')
        events.append(f'''yongle_maa.{index:04d} = {{
    type = character_event
    title = {selection_name}
    desc = yongle_world_people_detail_desc
    theme = learning
    left_portrait = root
    immediate = {{
        {SAVE_BOOK}
        if = {{
            limit = {{ exists = scope:yongle_maa_book }}
            set_variable = {{ name = yongle_display_book value = scope:yongle_maa_book }}
        }}
    }}
    widget = {{ gui = "{widget}" container = "custom_widgets_container" }}
    option = {{ name = yongle_catalogue_back trigger_event = yongle_maa.0010 }}
}}''')

    eligible_choice = '\n'.join(f'        AND = {{ $SELECTION$.var:{CHOICE} = flag:yongle_maa_{unit} any_maa_regiment = {{ is_maa_type = {unit} }} }}'
                                for unit, *_ in UNITS)
    remaining_choices = '\n'.join(
        f'        AND = {{ $CHOICE$ = flag:yongle_maa_{unit} yongle_maa_needs_study = {{ UNIT = {unit} }} }}'
        for unit, *_ in UNITS
    )
    write('common/scripted_triggers/yongle_maa_triggers.txt', '\n'.join(eligibility + category_eligibility) + f'''
yongle_maa_needs_study = {{
    NOT = {{
        any_character_artifact = {{
            has_variable = yongle_is_encyclopedia
            yongle_maa_$UNIT$_rank >= {RANKS[-1]}
        }}
    }}
}}
yongle_maa_choice_needs_study = {{
    OR = {{
{remaining_choices}
    }}
}}
yongle_maa_can_start_selected_study = {{
    yongle_maa_selected_unit_available = {{ SELECTION = $HOST$ REQUESTER = $HOST$ }}
    yongle_maa_choice_needs_study = {{ CHOICE = $HOST$.var:{CHOICE} }}
}}
yongle_maa_can_plan = {{
    is_ai = no
    NOT = {{ yongle_is_archive_keeper_trigger = yes }}
    is_alive = yes
    is_adult = yes
    is_available = yes
    {HAS_BOOK}
    OR = {{ is_landed = yes AND = {{ has_government = landless_adventurer_government exists = domicile }} }}
}}
yongle_maa_selected_unit_available = {{
    trigger_if = {{
        limit = {{ $SELECTION$ = {{ has_variable = {CHOICE} }} }}
        trigger_if = {{
            limit = {{ $SELECTION$ = {{ has_variable = {SOURCE} }} }}
            $REQUESTER$ = {{
                has_variable = {PERMIT}
                var:{UNIT} ?= $SELECTION$.var:{CHOICE}
                yongle_maa_has_reference_destination = yes
            }}
        }}
        trigger_else = {{
            OR = {{
{eligible_choice}
            }}
        }}
    }}
    trigger_else = {{ always = no }}
}}
# The old tier-penalty variable identifies foreign studies started in older saves.
yongle_maa_active_study_available = {{
    scope:activity = {{ has_variable = {CHOICE} }}
    trigger_if = {{
        limit = {{
            scope:activity = {{
                NOR = {{ has_variable = {AUTHORIZED_STUDY} has_variable = {LEGACY_TIER_PENALTY} }}
            }}
        }}
        yongle_maa_selected_unit_available = {{ SELECTION = scope:activity REQUESTER = scope:host }}
    }}
}}
yongle_maa_has_abandoned_choice = {{
    is_ai = no
    NOT = {{ yongle_is_archive_keeper_trigger = yes }}
    has_variable = {CHOICE}
    trigger_if = {{
        limit = {{ exists = involved_activity }}
        NOT = {{ involved_activity = {{ has_activity_type = {ACTIVITY} }} }}
    }}
}}
''', True)
    write('common/scripted_guis/yongle_maa_planning.txt', f'''{CANCEL_GUI} = {{
    scope = character
    is_valid = {{ yongle_maa_has_abandoned_choice = yes }}
    effect = {{
        if = {{
            limit = {{ yongle_maa_has_abandoned_choice = yes }}
            remove_variable = {CHOICE}
            remove_variable = {SOURCE}
        }}
    }}
}}
''', True)
    write('common/script_values/yongle_maa_values.txt', '\n'.join(values), True)
    write('common/decisions/yongle_maa_decisions.txt', f'''yongle_maa_decision = {{
    picture = {{ reference = "{DECISION_IMAGE}" }}
    is_shown = {{ is_ai = no {HAS_BOOK} }}
    is_valid = {{ yongle_maa_can_plan = yes }}
    effect = {{ trigger_event = yongle_maa.0001 }}
    ai_check_interval = 0
}}
''', True)
    write('common/activities/intents/yongle_maa_intents.txt', f'''{INTENT} = {{
    icon = {INTENT_ICON}
    auto_complete = no
    scripted_animation = thinking
}}
''', True)
    for target, source in ACTIVITY_ART.items():
        write(target, (game / source).read_bytes())
    terrain_guard, terrain_event, terrain_descriptions = render_terrain_choice(
        terrains_by_unit, contributions, loc, ACTIVITY, CHOICE, OUTCOME)
    reward_descriptions = terrain_descriptions + '\n' + third_reward_descriptions(unit for unit, *_ in UNITS)
    write('common/activities/activity_types/yongle_maa_activity.txt', render_activity(reward_descriptions), True)
    write('common/scripted_triggers/yongle_maa_reward_triggers.txt', terrain_guard, True)
    write('common/modifiers/yongle_maa_modifiers.txt', '''yongle_maa_field_studies = { icon = martial_positive martial = 2 }
yongle_maa_partial_notes = { icon = martial_positive martial = 1 }
''' + '\n'.join(contributions), True)

    write('common/scripted_effects/yongle_maa_effects.txt', f'''
yongle_maa_settle_once_effect = {{
    if = {{
        limit = {{
            this = scope:host
            scope:activity = {{
                has_variable = {FIELDWORK_STARTED}
                NOT = {{ has_variable = {SETTLED} }}
            }}
            yongle_maa_active_study_available = yes
        }}
        scope:activity = {{ set_variable = {{ name = {SETTLED} value = yes }} }}
        yongle_maa_finish_effect = yes
    }}
}}
yongle_maa_finish_effect = {{
    clear_saved_scope = yongle_maa_book
    {SAVE_BOOK}
    if = {{ limit = {{ NOT = {{ exists = scope:yongle_maa_book }} }} }}
{chr(10).join(settlements)}
}}
yongle_maa_success_reward = {{
    remove_character_modifier = yongle_maa_partial_notes
    scope:activity = {{
        add_activity_log_entry = {{
            key = yongle_maa_success_log
            tags = {{ completed }}
            character = root
            show_in_conclusion = yes
            {render_rank_reward()}
            root = {{
                custom_tooltip = yongle_maa_recorded_tt
                if = {{
                    limit = {{
                        scope:activity.var:{THIRD_GRANTED} ?= flag:$UNIT$
                        has_access_to_maa = $REGIMENT$
                    }}
                    custom_tooltip = yongle_maa_recruitment_available_tt
                }}
                {temporary_bonus('field_studies')}
            }}
        }}
    }}
    if = {{
        limit = {{ has_activity_intent = {INTENT} }}
        complete_activity_intent = yes
    }}
}}
yongle_maa_failure_reward = {{
    scope:activity = {{
        add_activity_log_entry = {{
            key = yongle_maa_failure_log
            tags = {{ completed }}
            character = root
            show_in_conclusion = yes
            root = {{
                if = {{
                    limit = {{ NOT = {{ has_character_modifier = yongle_maa_field_studies }} }}
                    {temporary_bonus('partial_notes')}
                }}
                else = {{ custom_tooltip = yongle_maa_existing_studies_tt }}
            }}
        }}
    }}
}}
''', True)
    own_available = ' '.join(check for check, _ in selection_categories)
    reference_available = ' '.join(check for check, _ in reference_categories)
    browse_footer = '''    option = { name = yongle_catalogue_back trigger_event = yongle_maa.0001 }
    option = { name = yongle_close }'''
    events.append(f'''yongle_maa.0001 = {{
    type = character_event
    title = yongle_maa_decision
    desc = yongle_maa_choose_desc
    theme = learning
    trigger = {{ yongle_maa_can_plan = yes }}
{PERMIT_USE_OPTION}
    option = {{
        name = yongle_maa_own_browse
        trigger_event = {OWN_BROWSE}
    }}
{reference_menu_option()}
    option = {{ name = yongle_close }}
}}''')
    events.extend(render_pages(OWN_BROWSE, selection_categories, f'''    type = character_event
    title = yongle_maa_own_browse
    desc = {{
        first_valid = {{
            triggered_desc = {{
                trigger = {{ OR = {{ {own_available} }} }}
                desc = yongle_maa_own_browse_desc
            }}
            desc = yongle_maa_own_browse_empty
        }}
    }}
    theme = learning
    trigger = {{ yongle_maa_can_plan = yes }}''', browse_footer))
    events.extend(render_pages(BROWSE, reference_categories, f'''    type = character_event
    title = yongle_maa_reference_browse
    desc = {{
        first_valid = {{
            triggered_desc = {{
                trigger = {{ has_variable = {PERMIT} }}
                desc = yongle_maa_reference_permission_ready
            }}
            triggered_desc = {{
                trigger = {{ has_variable = {REQUEST} }}
                desc = yongle_maa_reference_waiting
            }}
            triggered_desc = {{
                trigger = {{ OR = {{ {reference_available} }} }}
                desc = yongle_maa_reference_browse_desc
            }}
            desc = yongle_maa_reference_browse_empty
        }}
    }}
    theme = learning
    trigger = {{ yongle_maa_can_plan = yes }}''',
                               permit_menu_options() + '\n' + browse_footer))
    events.append(f'''yongle_maa.0010 = {{
    type = character_event
    title = yongle_maa_records_title
    desc = yongle_maa_records_desc
    theme = learning
    immediate = {{ {SAVE_BOOK} }}
{chr(10).join(category_options)}
    option = {{ name = yongle_world_back_cover trigger_event = yongle_world.0001 }}
}}''')
    events.append('''yongle_maa.0004 = {
    type = activity_event
    title = yongle_maa_arrival
    desc = yongle_maa_arrival_desc
    theme = learning
    left_portrait = root
    option = { name = yongle_maa_arrival_continue }
}''')
    events.append(f'''yongle_maa.0005 = {{
    hidden = yes
    trigger = {{
        this = scope:host
        involved_activity ?= {{
            this = scope:activity
            has_activity_type = {ACTIVITY}
            is_current_phase_active = yes
            NOT = {{ has_variable = {SETTLED} }}
        }}
    }}
    immediate = {{
        yongle_maa_settle_once_effect = yes
        if = {{
            limit = {{ scope:activity.var:{OUTCOME} ?= flag:success }}
            if = {{
                limit = {{ yongle_maa_can_choose_terrain = yes }}
                trigger_event = yongle_maa.0008
            }}
            else = {{ trigger_event = yongle_maa.0006 }}
        }}
        else_if = {{
            limit = {{ scope:activity.var:{OUTCOME} ?= flag:failure }}
            trigger_event = yongle_maa.0007
        }}
    }}
}}''')
    events.append(terrain_event)
    for eid, outcome, title, animation in (
        ('0006', 'success', 'yongle_maa_result_2', 'writing'),
        ('0007', 'failure', 'yongle_maa_result_3', 'thinking'),
    ):
        desc = f'yongle_maa_{outcome}_scene'
        if outcome == 'success':
            desc = f'''{{
        desc = {desc}
{reward_descriptions}
    }}'''
        events.append(f'''yongle_maa.{eid} = {{
    type = activity_event
    title = {title}
    desc = {desc}
    theme = learning
    left_portrait = {{
        character = root
        animation = {animation}
    }}
    option = {{ name = yongle_maa_{outcome}_continue }}
}}''')
    write('events/yongle_maa_events.txt', '\n'.join(events), True)
    copy = '\n'.join(f'''            if = {{
                limit = {{ scope:yongle_form_source = {{ has_variable = yongle_maa_{unit} }} }}
                scope:yongle_current = {{ set_variable = {{ name = yongle_maa_{unit} value = yes }} }}
            }}
            if = {{
                limit = {{ scope:yongle_form_source = {{ has_variable = yongle_maa_{unit}_successes }} }}
                scope:yongle_current = {{ set_variable = {{ name = yongle_maa_{unit}_successes value = scope:yongle_form_source.var:yongle_maa_{unit}_successes }} }}
            }}''' for unit, *_ in UNITS)
    form_path = 'common/scripted_effects/yongle_form_effects.txt'
    text = (mod / form_path).read_text(encoding='utf-8-sig')
    anchor = '            yongle_catalogue_copy_effect = yes'
    text = PatchContext(form_path, 'military_studies').replace(text, anchor, f'{copy}\n{anchor}', expected=3)
    write(form_path, text, True)
    register_activity_text(loc)


def regiment_image(game, unit, fields, native_unit):
    folder = 'gfx/interface/illustrations/men_at_arms_big'
    names = [fields.get('icon', unit).strip('"')]
    for _, art in children(native_unit, 'illustration'):
        if not children(art, 'trigger'):
            names.extend(value.strip('"') for name, _, _, value in scalar_fields(art) if name == 'reference')
    for name in names:
        image = f'{folder}/{name}.dds'
        if (game / image).is_file():
            return image
    raise ValueError(f'No vanilla illustration for {unit}: {names}')


def render_regiment_card(unit, key, image, terrains, contributes):
    width, height = ILLUSTRATION_SIZE
    artifact = "EventWindowWidget.GetScope.GetRootScope.Char.MakeScope.Var('yongle_display_book').Artifact"
    book = f'{artifact}.MakeScope'
    awarded = f"GreaterThan_CFixedPoint({book}.ScriptValue('{key}_contribution_applied'), '(CFixedPoint)0')"
    terrain_rows = []
    for terrain in terrains:
        total = f'{key}_{terrain}_terrain_total'
        terrain_rows.append(f'''                            text_multi = {{ visible = "[GreaterThan_CFixedPoint(Artifact.MakeScope.ScriptValue('{total}'), '(CFixedPoint)0')]" text = "{total}_text" max_width = {REGIMENT_TEXT_WIDTH} autoresize = yes align = left }}''')
    main_contribution = f'''
                            text_multi = {{ visible = "[{awarded}]" text = "{key}_contribution_text" max_width = {REGIMENT_TEXT_WIDTH} autoresize = yes align = left }}
                            text_multi = {{ visible = "[Not({awarded})]" text = "yongle_maa_no_contribution" max_width = {REGIMENT_TEXT_WIDTH} autoresize = yes align = left }}''' if contributes else ''
    return f'''                vbox = {{
                    visible = "[{book}.Var('{key}').IsSet]"
                    layoutpolicy_horizontal = expanding
                    spacing = 8
                    hbox = {{
                        layoutpolicy_horizontal = expanding
                        spacing = 12
                        vbox = {{
                            icon = {{ size = {{ {width} {height} }} texture = "{image}" }}
                            expand = {{}}
                        }}
                        vbox = {{
                            datacontext = "[{artifact}]"
                            layoutpolicy_horizontal = expanding
                            spacing = 5
                            text_single = {{ text = "{key}_name" max_width = {REGIMENT_TEXT_WIDTH} fontsize = 20 align = left }}
                            text_single = {{ text = "{key}_rank_text" max_width = {REGIMENT_TEXT_WIDTH} align = left }}{main_contribution}
{chr(10).join(terrain_rows)}
                            text_multi = {{ visible = "[GreaterThan_CFixedPoint(Artifact.MakeScope.ScriptValue('{key}_third_reward_applied'), '(CFixedPoint)0')]" text = "{key}_third_reward_text" max_width = {REGIMENT_TEXT_WIDTH} autoresize = yes align = left }}
                            text_multi = {{ text = "{unit}_flavor" max_width = {REGIMENT_TEXT_WIDTH} autoresize = yes align = left }}
                            expand = {{}}
                        }}
                    }}
                    divider_light = {{ layoutpolicy_horizontal = expanding }}
                }}'''


def render_regiment_list(name, cards):
    return f'''vbox = {{
    name = "{name}"
    layoutpolicy_horizontal = expanding
    scrollbox = {{
        size = {{ 460 330 }}
        layoutpolicy_horizontal = expanding
        blockoverride "scrollbox_content" {{
            vbox = {{
                layoutpolicy_horizontal = expanding
                ignoreinvisible = yes
                margin = {{ 8 5 }}
                spacing = 12
{chr(10).join(cards)}
            }}
        }}
    }}
}}'''


def render_activity(reward_descriptions):
    return f'''{ACTIVITY} = {{
    is_shown = {{ is_ai = no has_variable = {CHOICE} }}
    can_always_plan = no
    can_start_showing_failures_only = {{
        yongle_maa_can_plan = yes
        custom_tooltip = {{
            text = yongle_maa_valid_selection_tt
            yongle_maa_can_start_selected_study = {{ HOST = root }}
        }}
    }}
    province_filter = all
    ai_province_filter = domicile_domain
    is_location_valid = {{
        trigger_if = {{
            limit = {{ exists = scope:host }}
            trigger_if = {{
                limit = {{ scope:host = {{ has_variable = {SOURCE} }} }}
                trigger_if = {{
                    limit = {{ exists = scope:host.var:{DESTINATION} }}
                    this = scope:host.var:{DESTINATION}
                }}
                trigger_else_if = {{
                    limit = {{ scope:host = {{ yongle_maa_has_legacy_reference_destination = yes }} }}
                    this = scope:host.var:{REQUEST}.capital_province
                }}
                trigger_else = {{ always = no }}
            }}
            trigger_else_if = {{
                limit = {{ scope:host = {{ is_landed = no }} }}
                trigger_if = {{
                    limit = {{ exists = scope:host.domicile }}
                    trigger_if = {{
                        limit = {{ exists = scope:host.domicile.domicile_location }}
                        this = scope:host.domicile.domicile_location
                    }}
                    trigger_else = {{ always = no }}
                }}
                trigger_else = {{ always = no }}
            }}
            trigger_else = {{
                trigger_if = {{
                    limit = {{ is_county_capital = yes exists = county }}
                    trigger_if = {{
                        limit = {{ exists = county.holder }}
                        county.holder = scope:host
                    }}
                    trigger_else = {{ always = no }}
                }}
                trigger_else = {{ always = no }}
            }}
        }}
        trigger_else = {{ always = no }}
    }}
    can_be_activity_guest = {{
        OR = {{
            this = scope:host
            AND = {{
                is_alive = yes
                is_adult = yes
                is_knight_of = scope:host
                is_commanding_army = no
                bannable_serving_diarch_trigger = no
                NOR = {{ yongle_is_archive_keeper_trigger = yes has_trait = yongle_painted_knight_trait }}
            }}
        }}
    }}
    guest_invite_rules = {{
        defaults = {{ 1 = activity_invite_rule_knights }}
    }}
    guest_join_chance = {{
        base = 80
        base_activity_modifier = yes
        activity_guest_shared_ai_accept_modifier = yes
    }}
    host_intents = {{
        default = {INTENT}
        intents = {{ {INTENT} }}
    }}
    guest_intents = {{
        default = {INTENT}
        intents = {{ {INTENT} }}
    }}
    max_guests = 50
    allow_zero_guest_invites = yes
    open_invite = no
    header_background = "gfx/interface/illustrations/activity_header_backgrounds/activity_survey.dds"
    ai_will_do = {{ value = 0 }}
    options = {{
        yongle_maa_program = {{
{funding_options()}
        }}
    }}
    activity_window_widgets = {{
        yongle_maa_success_chance = "activity_plugin_widgets_summary"
    }}
    conclusion_description = {{
        first_valid = {{
            triggered_desc = {{
                trigger = {{ scope:activity.var:{OUTCOME} ?= flag:success }}
                desc = yongle_maa_result_2
            }}
            triggered_desc = {{
                trigger = {{ scope:activity.var:{OUTCOME} ?= flag:failure }}
                desc = yongle_maa_result_3
            }}
            desc = {ACTIVITY}_conclusion_desc
        }}
{reward_descriptions}
    }}
    background = {{
        texture = "gfx/interface/illustrations/event_scenes/genericcamp.dds"
        environment = "environment_event_genericcamp"
        ambience = "event:/SFX/Events/Backgrounds/camp_generic_day"
    }}
    window_characters = {{
        host = {{
            camera = camera_body
            effect = {{
                scope:host = {{
                    if = {{
                        limit = {{ is_alive = yes NOT = {{ yongle_is_archive_keeper_trigger = yes }} }}
                        add_to_list = characters
                    }}
                }}
            }}
            scripted_animation = {{ animation = writing }}
        }}
        guest = {{
            camera = camera_body_right
            effect = {{
                ordered_attending_character = {{
                    limit = {{
                        this != scope:host
                        is_alive = yes
                        is_knight_of = scope:host
                        location = scope:activity.activity_location
                        NOR = {{ yongle_is_archive_keeper_trigger = yes has_trait = yongle_painted_knight_trait }}
                    }}
                    order_by = prowess
                    max = 2
                    check_range_bounds = no
                    add_to_list = characters
                }}
            }}
            scripted_animation = {{ animation = admiration }}
        }}
    }}
    on_start = {{
        if = {{
            limit = {{
                NOT = {{ has_variable = {CHOICE} }}
                scope:host = {{ yongle_maa_can_start_selected_study = {{ HOST = scope:host }} }}
            }}
            set_variable = {{ name = {CHOICE} value = scope:host.var:{CHOICE} }}
            if = {{
                limit = {{ scope:host = {{ has_variable = {SOURCE} }} }}
                set_variable = {{ name = {AUTHORIZED_STUDY} value = yes }}
                scope:host = {{
                    yongle_maa_reference_clear = yes
                    remove_variable = {SOURCE}
                }}
            }}
            if = {{
                limit = {{ has_variable = {CHOICE} }}
                scope:host = {{ remove_variable = {CHOICE} }}
            }}
        }}
    }}
    is_valid = {{
        scope:host = {{
            NOT = {{ yongle_is_archive_keeper_trigger = yes }}
            is_physically_able = yes
            {HAS_BOOK}
            # The engine may validate a newly created activity before on_start.
            trigger_if = {{
                limit = {{ scope:activity = {{ has_variable = {CHOICE} }} }}
                yongle_maa_active_study_available = yes
            }}
            trigger_else = {{
                yongle_maa_can_start_selected_study = {{ HOST = scope:host }}
            }}
        }}
    }}
    on_invalidated = {{
        invalidation_incapable_effect = yes
        invalidation_imprisoned_effect = yes
        invalidation_host_isolated_effect = yes
        remove_variable = {CHOICE}
    }}
    on_host_death = {{ invalidation_host_death_effect = yes }}
    phases = {{
        yongle_maa_fieldwork = {{
            is_predefined = yes
            location_source = pickable
            on_phase_active = {{
                if = {{
                    limit = {{
                        this = scope:host
                        scope:activity = {{
                            has_variable = {CHOICE}
                            NOT = {{ has_variable = {FIELDWORK_STARTED} }}
                        }}
                    }}
                    scope:activity = {{
                        set_variable = {{ name = {FIELDWORK_STARTED} value = yes }}
                    }}
                    yongle_maa_schedule_encounters_effect = yes
                    trigger_event = yongle_maa.0004
                }}
            }}
        }}
    }}
    on_complete = {{
        yongle_maa_settle_once_effect = yes
    }}
}}
'''


def register_activity_text(loc):
    for unit in INNOVATION_TOOLTIP_UNITS:
        name = f"[GetMaA('{unit}').GetName]"
        loc(f'yongle_maa_innovation_recruits_{unit}', f'可以招募{name}[men_at_arms|E]',
            f'Can recruit {name} as [men_at_arms|E]')
    loc('yongle_maa_decision', '考察当地军事文化', 'Study Local Military Traditions')
    loc('yongle_maa_decision_desc', '选择实际拥有的兵种，前往考察地整理操练方法。也可向拥有目标兵种的领主请求军事参考。',
        'Choose a regiment you own and travel to study its drills. You may also request military references from a ruler who commands the regiment.')
    loc('yongle_maa_decision_tooltip', '选择要考察的兵种', 'Choose a regiment to study')
    loc('yongle_maa_decision_confirm', '选择兵种', 'Choose a regiment')
    loc('yongle_maa_has_eligible_unit_tt', '你至少拥有一种符合考察条件的兵种', 'You own at least one regiment eligible for study')
    loc('yongle_maa_own_browse', '自有兵种', 'Own Regiments')
    loc('yongle_maa_own_browse_desc', '选择要考察的自有兵种大类。', 'Choose a category of your own regiments to study.')
    loc('yongle_maa_own_browse_empty', '我目前没有符合考察条件的兵种。', 'I have no regiments eligible for study.')
    loc('yongle_maa_reference_browse_empty', '目前没有可请求协助考察的兵种。', 'There are currently no regiments available for a reference request.')
    loc('yongle_maa_reference_browse', '外部军事参考', 'External Military References')
    loc('yongle_maa_reference_browse_desc', '按大类查找封臣和外交范围内领主拥有的兵种。可以请求协助的大类会列在下方。',
        'Browse regiments held by vassals and rulers within diplomatic range. Categories with available assistance appear below.')
    loc('yongle_maa_reference_pick_desc', '选择要考察的兵种，再挑选一位持有该兵种的领主。',
        'Choose a regiment to study, then choose a ruler who commands it.')
    loc('yongle_maa_pick_unit_desc', '从这一类中选择实际拥有的兵种。', 'Choose a regiment you own from this category.')
    loc('yongle_maa_reference_waiting', '请求军事参考的信已经送出，我仍在等答复。', 'My request for military references is awaiting a reply.')
    loc('yongle_maa_valid_selection_tt', '已选择仍可考据的本部兵种，或持有该兵种的观操许可', 'You selected an eligible regiment you own or have permission to observe it')
    loc('yongle_maa_reference_permission_ready', '我已有一封准许信，可以按约定安排考察。', 'I have a letter of permission and can plan the authorized study.')
    loc('yongle_maa_choose_desc', '选择一支兵团。抵达目的地后考察约三至六个月。考察经费和途中选择会影响录入成功率。', 'Choose a regiment. The study lasts roughly three to six months after arrival. Funding and field decisions affect the chance of recording it.')
    loc(ACTIVITY, '军事文化考察', 'Military Traditions Study')
    travel_name = '$TRAVEL_NAME_FOR_activity_tournament$'
    loc(f'TRAVEL_NAME_FOR_{ACTIVITY}', travel_name, travel_name)
    loc(f'{ACTIVITY}_host_an_a', '$host_activity_a$', '$host_activity_a$')
    loc(f'{ACTIVITY}_destination_selection',
        '选择直属领地的伯爵领首府。无地冒险者可在自己的营地考察。获准外出考察时，目的地为协助领主的首府。',
        'Choose a county capital in your domain. Landless adventurers can study at their camp. If a ruler granted permission, the destination is their capital.')
    loc(f'{ACTIVITY}_predicted_cost', '活动花费取决于所选的考察经费。', 'The activity cost depends on your choice of study funding.')
    loc(f'{ACTIVITY}_guest_help_text', '受邀的骑士可随行参与考察。', 'Invited knights can accompany the host and take part in the study.')
    loc(f'{ACTIVITY}_desc', '抵达目的地后考察约三至六个月。经费决定基础录入成功率，考察中的选择可改变结果。', 'Study for roughly three to six months after arrival. Funding sets the base recording chance, and choices during the study can change the result.')
    loc(f'{ACTIVITY}_province_desc', '在此地观察操练并整理资料。', 'Observe drills and compile notes at this location.')
    loc(f'{ACTIVITY}_conclusion_desc', '实地考察结束。', 'The field study has ended.')
    for suffix in ('selection_tooltip', 'host_desc', 'guest_desc'):
        loc(f'{ACTIVITY}_{suffix}', '抵达后考察约三至六个月，成功后在大典中留下记录。', 'Study for roughly three to six months after arrival. A success records the regiment in the Encyclopedia.')
    loc('yongle_maa_fieldwork', '实地考察', 'Field Study')
    loc('yongle_maa_fieldwork_desc', '观摩演练并撰写记录。', 'Observe the drills and write up the findings.')
    loc(INTENT, '观摩操练', 'Observe the Drills')
    loc(f'{INTENT}_desc', '观摩选定兵种的操练，并将见闻整理成稿。', 'Observe the selected regiment’s drills and compile your notes.')
    loc('yongle_maa_program', '考察安排', 'Study Programme')
    loc('yongle_maa_arrival', '抵达考察地', 'Arrival at the Study Site')
    loc('yongle_maa_arrival_desc',
        '才到营地，我便听见操练场上传来号令。行李还没卸完，兵士们已经开始列队。\n\n接下来的几个月，我要把他们的操练看明白，再将所见整理成可供大典收录的文稿。',
        'I have barely reached camp when I hear orders from the drill ground. The soldiers are forming up before my baggage is even unloaded.\n\nOver the next few months, I will study their drills and put what I learn into a manuscript for the Encyclopedia.')
    loc('yongle_maa_arrival_continue', '到操练场去。', 'To the drill ground.')
    loc('yongle_maa_field_studies', '军中所学', 'Lessons from the Field')
    loc('yongle_maa_partial_notes', '零星军学见闻', 'Fragmentary Military Notes')
    loc('yongle_maa_records', '兵种篇', 'Regiment Catalogue')
    loc('yongle_maa_records_desc', '按兵种类型查阅已收录的条目。', 'Browse recorded regiments by unit category.')
    loc('yongle_maa_no_contribution', '尚无大典修正。', 'No Encyclopedia modifiers yet.')
    loc('yongle_maa_result_2', '考察成稿', 'The Study Is Complete')
    loc('yongle_maa_result_2_desc', f'我已将这支兵团的操练方法编入大典。这次所学让我在{TEMPORARY_BONUS_YEARS}年内获得+2军事。',
        f'I have recorded the regiment’s drills in the Encyclopedia. These lessons grant +2 Martial for {TEMPORARY_BONUS_YEARS} years.')
    loc('yongle_maa_result_3', '未能成稿', 'The Study Falls Short')
    loc('yongle_maa_result_3_desc', f'这回只整理出些零星见闻。若身上没有考察成稿的修正，这些见闻会在{TEMPORARY_BONUS_YEARS}年内提供+1军事。',
        f'I gathered scattered notes. They grant +1 Martial for {TEMPORARY_BONUS_YEARS} years when I have no active bonus from a successful study.')
    loc('yongle_maa_success_scene', '我把操练的记录从头读了一遍。鼓声何时响起，队列如何换位，兵士又在何处停步，都一一对得上。我提笔补齐最后一笔，将这份稿子收入《永乐大典》。', 'I read through my account of the drills. Each drumbeat, change of formation and halt matches what I saw. I add the final stroke and put the manuscript into the Yongle Encyclopedia.')
    loc('yongle_maa_success_continue', '可以收入大典了。', 'This belongs in the Encyclopedia.')
    loc('yongle_maa_failure_scene', '我把抄本和操练笔记摊开核对。同一声号令，纸上却记了两套走法。眼下已来不及请兵士再演，只好先收起这几页笔记，等日后查证。', 'I lay the manual beside my notes. For the same command, the two give different movements. There is no time to ask the soldiers to run the drill again, so I put the notes away until I can check them.')
    loc('yongle_maa_failure_continue', '先把笔记留着。', 'I’ll keep the notes for now.')
    loc('yongle_maa_success_log_title', '$yongle_maa_result_2$', '$yongle_maa_result_2$')
    loc('yongle_maa_success_log', '[CHARACTER.GetShortUIName|U]完成了兵种考察。', '[CHARACTER.GetShortUIName|U] completed the field study.')
    loc('yongle_maa_failure_log_title', '$yongle_maa_result_3$', '$yongle_maa_result_3$')
    loc('yongle_maa_failure_log', '[CHARACTER.GetShortUIName|U]只整理出些零星见闻。', '[CHARACTER.GetShortUIName|U] gathered only fragmentary notes.')
    loc('yongle_maa_recorded_tt', '本次考察的兵种已收入《永乐大典》。', 'The studied regiment is recorded in the Yongle Encyclopedia.')
    loc('yongle_maa_recruitment_available_tt', '这支兵种已完成三次考察，你可以在军事界面招募。', 'Three successful studies are complete. You can recruit this regiment in the Military window.')
    loc('yongle_maa_existing_studies_tt', '继续享有「军中所学」修正。', 'The Lessons from the Field modifier continues.')


def check_military_studies(mod, game, zh, en):
    def read(path):
        return (mod / path).read_text(encoding='utf-8-sig')

    activity = body(read('common/activities/activity_types/yongle_maa_activity.txt'), ACTIVITY)
    for group in ('host_intents', 'guest_intents'):
        intents = body(activity, group)
        assert any(key == 'default' and value == INTENT for key, _, _, value in scalar_fields(intents))
        assert body(intents, 'intents').split() == [INTENT]
    fields = {key: value for key, _, _, value in scalar_fields(activity)}
    assert fields['max_guests'] == '50' and fields['allow_zero_guest_invites'] == 'yes'
    assert 'activity_invite_rule_knights' in body(body(activity, 'guest_invite_rules'), 'defaults')
    guests = body(activity, 'can_be_activity_guest')
    assert all(check in guests for check in ('is_knight_of = scope:host', 'is_commanding_army = no',
                                             'yongle_is_archive_keeper_trigger', 'yongle_painted_knight_trait'))
    portraits = body(body(activity, 'window_characters'), 'guest')
    assert 'ordered_attending_character' in portraits and 'location = scope:activity.activity_location' in portraits
    program = body(body(activity, 'options'), 'yongle_maa_program')
    assert 'default = yes' in body(program, 'yongle_maa_fieldwork_option')
    for option, cost, *_ in FUNDING:
        key = f'yongle_maa_{option}_desc'
        for catalog in (zh, en):
            assert '#weak ' in catalog[key] and '%' not in catalog[key]
            assert ('$BULLET_WITH_TAB$' in catalog[key]) == bool(cost)
        if cost:
            paid = body(body(program, f'yongle_maa_{option}'), 'cost')
            assert f'value = {cost}' in body(paid, 'gold')
    host_valid = body(body(activity, 'is_valid'), 'scope:host')
    saved = body(host_valid, 'trigger_if')
    assert f'has_variable = {CHOICE}' in body(saved, 'limit')
    assert 'yongle_maa_active_study_available = yes' in saved
    assert 'yongle_maa_can_start_selected_study = { HOST = scope:host }' in body(host_valid, 'trigger_else')
    start = body(body(activity, 'on_start'), 'if')
    assert start.index(f'value = scope:host.var:{CHOICE}') < start.index(f'remove_variable = {CHOICE}')
    phase = body(body(activity, 'phases'), 'yongle_maa_fieldwork')
    active = body(body(phase, 'on_phase_active'), 'if')
    assert 'this = scope:host' in body(active, 'limit')
    assert 'trigger_event = yongle_maa.0004' in active
    assert 'yongle_maa_schedule_encounters_effect = yes' in active
    schedule = read('common/scripted_effects/yongle_maa_fieldwork_effects.txt')
    bonus_effect = body(schedule, 'yongle_maa_grant_temporary_bonus_effect')
    assert 'remove_character_modifier = $MODIFIER$' in body(bonus_effect, 'hidden_effect')
    assert f'years = {TEMPORARY_BONUS_YEARS}' in body(bonus_effect, 'add_character_modifier')
    for route, trait, tracks in (
        ('trait', '$TRAIT$', ''),
        ('tourney', 'tourney_participant', ' track = $TRACK$'),
    ):
        train = body(schedule, f'yongle_maa_grant_study_{route}_effect')
        unlock, experience = (effect for _, effect in children(train, 'if'))
        assert f'add_trait = {trait}' in unlock
        assert f'has_trait = {trait}' in body(experience, 'limit')
        assert f'trait = {trait}{tracks} value >= 100' in experience
        assert f'trait = {trait}{tracks} value = {TRAIT_REWARD_XP}' in experience
    timer = body(schedule, 'yongle_maa_schedule_encounters_effect')
    branches = children(body(timer, 'random_list'))
    assert len(branches) == len(FIELDWORK_LENGTHS)
    for (_, branch), (duration, event_count) in zip(branches, FIELDWORK_LENGTHS):
        assert f'progress_activity_phase_after = {{ days = {duration} }}' in branch
        assert f'trigger_event = {{ id = yongle_maa.0005 days = {duration - 1} }}' in branch
        days = fieldwork_days(duration, event_count)
        assert len(set(days)) == event_count and 0 < min(days) < max(days) < duration - 1
        assert branch.count('on_action = yongle_maa_fieldwork_pulse') == event_count
        for day in days:
            assert f'on_action = yongle_maa_fieldwork_pulse days = {day} }}' in branch
    encounters = read('events/yongle_maa_encounters.txt')
    pool = read('common/on_action/activities/yongle_maa_fieldwork_on_actions.txt')
    assert len(EVENTS) >= 21 and len({number for number, _ in EVENTS}) == len(EVENTS)
    assert ENCOUNTER_FILTERS.keys() <= {number for number, _ in EVENTS}
    categories_by_unit = {unit: category for unit, category, *_ in UNITS}
    assert REGIMENT_TOPICS.keys() == categories_by_unit.keys()
    for number, topic in ENCOUNTER_FILTERS.items():
        gate = body(body(encounters, f'yongle_maa_encounter.{number:04d}'), 'trigger')
        actual = {
            value.removeprefix('flag:yongle_maa_')
            for key, _, _, value in scalar_fields(body(body(gate, 'scope:yongle_maa_encounter_activity'), 'OR'))
            if key == f'var:{CHOICE}'
        }
        assert actual == {unit for unit, tags in REGIMENT_TOPICS.items() if topic in tags}
    bow_units = {unit for unit, topics in REGIMENT_TOPICS.items() if 'bow_drill' in topics}
    assert {categories_by_unit[unit] for unit in bow_units} == {'archers', 'archer_cavalry'}
    assert {'bowmen', 'crossbowmen', 'horse_archers'} <= bow_units
    assert not {'rocket_carts', 'ballistrai', 'ballista_elephant', 'cataphract_archers'} & bow_units
    assert {unit for unit, topics in REGIMENT_TOPICS.items() if 'religious' in topics} == {
        'mulaththamun', 'warrior_monks'
    }

    assert encounters.count('remove_short_term_gold =') == 2
    assert 'change_provisions = minor_provisions_loss' in encounters
    assert 'increase_wounds_no_death_effect' in encounters
    assert 'modifier = yongle_maa_trained_together' in encounters
    native_formats = (game / 'common/modifier_definition_formats/00_definitions.txt').read_text(encoding='utf-8-sig')
    for field in ('trait_track_lifestyle_blademaster_xp_gain_mult', 'trait_track_foot_xp_gain_mult',
                  'trait_track_bow_xp_gain_mult', 'trait_track_horse_xp_gain_mult', 'trait_track_wit_xp_gain_mult',
                  'military_engineer_xp_gain_mult', 'forder_xp_gain_mult'):
        body(native_formats, field)
    trait_categories = {}
    for file in sorted((game / 'common/traits').glob('*.txt')):
        for trait, definition in children(file.read_text(encoding='utf-8-sig')):
            for field, _, _, value in scalar_fields(definition):
                if field == 'category':
                    trait_categories[trait] = value
    assert COMMANDER_STUDIES.keys() == {
        trait for trait, category in trait_categories.items() if category in ('commander', 'winter_commander')
    }
    assert all(trait_categories[trait] == 'lifestyle' for trait in MARTIAL_LIFESTYLE_STUDIES)
    assert all(trait_study(trait) in encounters for trait in COMMANDER_STUDIES.keys() | MARTIAL_LIFESTYLE_STUDIES.keys())
    assert all(trait_reward(trait) in encounters for trait in ('forder', 'military_engineer', 'lifestyle_blademaster'))
    assert all(tourney_reward(track) in encounters for track in ('foot', 'bow', 'horse', 'wit'))
    for modifier, (effect, _, _) in FIELDWORK_MODIFIERS.items():
        if modifier in LEGACY_FIELDWORK_MODIFIERS:
            assert temporary_bonus(modifier) not in encounters
        elif modifier in ('late_watch', 'workshop_fatigue'):
            assert f'add_character_modifier = {{ modifier = yongle_maa_{modifier} days =' in encounters
        else:
            assert temporary_bonus(modifier) in encounters, (modifier, effect)

    for number, options in EVENTS:
        event = f'yongle_maa_encounter.{number:04d}'
        assert event in pool
        encounter = body(encounters, event)
        gate = body(encounter, 'trigger')
        assert f'NOT = {{ has_variable = yongle_maa_encounter_{number}_seen }}' in gate
        eligibility = encounter_filter(number, CHOICE)
        if eligibility:
            assert eligibility.strip() in gate
        if location := ENCOUNTER_LOCATIONS.get(number):
            assert f'activity_location ?= {{ {location} }}' in gate
        if number in KNIGHT_EVENTS:
            assert 'any_attending_character = { yongle_maa_attending_knight_trigger = yes }' in gate
            assert 'random_attending_character' in body(encounter, 'immediate')
            assert 'right_portrait = scope:yongle_maa_encounter_knight' in encounter
        if number in PARTICIPANT_FLAVOR_EVENTS:
            chapter = body(encounter, 'desc')
            flavor = body(chapter, 'triggered_desc')
            assert f'desc = yongle_maa_encounter_{number}_desc' in chapter
            assert f'desc = yongle_maa_encounter_{number}_participant_desc' in flavor
            assert 'exists = scope:yongle_maa_encounter_knight' in body(flavor, 'trigger')
            assert 'exists = scope:yongle_maa_encounter_knight' in body(body(encounter, 'right_portrait'), 'trigger')
            immediate = body(encounter, 'immediate')
            assert immediate.index('clear_saved_scope = yongle_maa_encounter_knight') < immediate.index('random_attending_character')
            assert 'yongle_maa_attending_knight_trigger = yes' in immediate
            assert 'any_attending_character' not in gate
        rendered_options = children(encounter, 'option')
        assert len(rendered_options) == len(options)
        assert any(not requirement for *_, requirement in options)
        for index, ((_, rendered), (_, effect, _)) in enumerate(zip(rendered_options, options), 1):
            assert 'change_variable = { name = yongle_maa_chance_delta' in body(rendered, 'hidden_effect')
            assert 'custom_tooltip = ' in rendered
            for reward, _, _, amount in scalar_fields(rendered):
                if reward in ('add_prestige', 'add_piety') or reward.endswith('_lifestyle_xp'):
                    assert amount in ('50', '100')
                    assert f'{reward} = {amount}' in effect
                if reward == 'add_piety':
                    assert eligibility and 'flag:yongle_maa_' in eligibility
            key = f'yongle_maa_encounter_{number}_{index}_tt'
            for catalog in (zh, en):
                assert any(tag in catalog[key] for tag in ('#positive_value', '#negative_value'))
                assert not any(char.isdigit() for char in catalog[key])
    arrival = body(read('events/yongle_maa_events.txt'), 'yongle_maa.0004')
    assert 'type = activity_event' in arrival
    assert 'name = yongle_maa_arrival_continue' in body(arrival, 'option')
    widget = body(read('gui/activity_window_widgets/yongle_maa_success_chance.gui'), 'hbox')
    assert f"EqualTo_string(ActivityType.GetKey(), '{ACTIVITY}')" in widget
    progress = body(widget, 'progressbar_standard')
    assert "value = \"[Activity.MakeScope.ScriptValue('yongle_maa_success_chance')]\"" in progress
    assert "GetScriptValueBreakdown('yongle_maa_success_chance')" in body(progress, 'tooltipwidget')
    values = read('common/script_values/yongle_maa_fieldwork_values.txt')
    chance = body(values, 'yongle_maa_success_chance')
    activity_guard = body(chance, 'if')
    assert f'has_activity_type = {ACTIVITY}' in body(activity_guard, 'limit')
    assert 'has_activity_option' in activity_guard
    assert 'yongle_maa_settle_once_effect = yes' in body(activity, 'on_complete')
    native_hud = (game / HUD_PATH).read_text(encoding='utf-8-sig')
    assert read(HUD_PATH) == (native_hud + PLANNING_CLEANUP).strip() + '\n'
    for view in ('activity_list_detail_host_window', 'activity_planner'):
        assert f"Not(IsGameViewOpen('{view}'))" in PLANNING_CLEANUP
    gui = body(read('common/scripted_guis/yongle_maa_planning.txt'), CANCEL_GUI)
    assert 'yongle_maa_has_abandoned_choice = yes' in body(gui, 'is_valid')
    remove_pending = body(body(gui, 'effect'), 'if')
    assert 'yongle_maa_has_abandoned_choice = yes' in body(remove_pending, 'limit')
    assert f'remove_variable = {CHOICE}' in remove_pending
    triggers = read('common/scripted_triggers/yongle_maa_triggers.txt')
    pending_guard = body(body(triggers, 'yongle_maa_has_abandoned_choice'), 'trigger_if')
    assert f'NOT = {{ involved_activity = {{ has_activity_type = {ACTIVITY} }} }}' in pending_guard
    intent = body(read('common/activities/intents/yongle_maa_intents.txt'), INTENT)
    assert 'has_dlc' not in intent and 'auto_complete = no' in intent
    required_text = (INTENT, f'{INTENT}_desc', f'{ACTIVITY}_province_desc', f'{ACTIVITY}_conclusion_desc')
    assert all(strings.get(key) for strings in (zh, en) for key in required_text)
    decision = body(read('common/decisions/yongle_maa_decisions.txt'), 'yongle_maa_decision')
    assert f'"{DECISION_IMAGE}"' in body(decision, 'picture') and (game / DECISION_IMAGE).is_file()
    assert body(decision, 'is_valid').strip() == 'yongle_maa_can_plan = yes'
    for target, source in ACTIVITY_ART.items():
        assert (mod / target).read_bytes() == (game / source).read_bytes()
    assert (game / f'gfx/interface/icons/activity_intents/{INTENT_ICON}.dds').is_file()
    events = read('events/yongle_maa_events.txt')
    picker = body(events, 'yongle_maa.0001')
    assert 'yongle_maa_can_plan = yes' in body(picker, 'trigger')
    assert 'yongle_maa_reference_index_units = yes' in picker
    assert 'immediate =' not in picker
    assert picker.count('yongle_maa_reference_index_units = yes') == 1
    def listing_pages(entry, count, extra_options=0):
        ids = page_ids(entry, count)
        pages = [body(events, event) for event in ids]
        if len(ids) > 1:
            router = body(events, entry)
            assert 'hidden = yes' in router and 'option =' not in router
            assert all(f'trigger_event = {event}' in router for event in ids)
        for index, page in enumerate(pages):
            options = [option for key, option in children(page) if key == 'option']
            directions = index > 0, index + 1 < len(ids)
            row_count = min(PAGE_SIZE, count - index * PAGE_SIZE)
            assert len(options) == row_count + sum(directions) + 2 + extra_options
            assert ('name = yongle_world_previous_page' in page) == directions[0]
            assert ('name = yongle_world_next_page' in page) == directions[1]
            for key, candidates in (
                ('yongle_world_previous_page', ids[:index][::-1]),
                ('yongle_world_next_page', ids[index + 1:]),
            ):
                if candidates:
                    option = next(option for option in options if f'name = {key}' in option)
                    destinations = [option.index(f'trigger_event = {event}') for event in candidates]
                    assert destinations == sorted(destinations)
        return pages

    reference_pages = listing_pages(BROWSE, len(CATEGORIES), extra_options=2)
    browse = '\n'.join(reference_pages)
    assert 'immediate =' not in browse
    own_browse = '\n'.join(listing_pages(OWN_BROWSE, len(CATEGORIES)))
    assert f'trigger_event = {OWN_BROWSE}' in picker
    assert f'trigger_event = {BROWSE}' in picker
    assert picker.count('option = {') == 4
    assert 'yongle_maa_reference_open_planner = yes' in picker
    assert 'yongle_maa_reference_index_units' not in own_browse
    assert 'yongle_maa_reference_can_plan = yes' in browse
    for page in reference_pages:
        assert all(text in body(page, 'desc') for text in (
            'yongle_maa_reference_waiting', 'yongle_maa_reference_permission_ready',
            'yongle_maa_reference_browse_empty'))
    location = body(body(activity, 'is_location_valid'), 'trigger_if')
    assert 'exists = scope:host' in body(location, 'limit')
    external_location = body(location, 'trigger_if')
    source_location = body(external_location, 'trigger_if')
    assert f'exists = scope:host.var:{DESTINATION}' in body(source_location, 'limit')
    assert f'this = scope:host.var:{DESTINATION}' in source_location
    legacy_location = body(external_location, 'trigger_else_if')
    assert 'scope:host = { yongle_maa_has_legacy_reference_destination = yes }' in body(legacy_location, 'limit')
    assert f'this = scope:host.var:{REQUEST}.capital_province' in legacy_location
    local_county = body(body(location, 'trigger_else'), 'trigger_if')
    assert 'exists = county' in body(local_county, 'limit')
    assert 'exists = county.holder' in body(body(local_county, 'trigger_if'), 'limit')
    local_camp = body(body(location, 'trigger_else_if'), 'trigger_if')
    assert 'exists = scope:host.domicile' in body(local_camp, 'limit')
    assert 'exists = scope:host.domicile.domicile_location' in body(body(local_camp, 'trigger_if'), 'limit')
    assert f'set_variable = {{ name = {AUTHORIZED_STUDY} value = yes }}' in start
    assert f'remove_variable = {SOURCE}' in remove_pending
    assert LEGACY_TIER_PENALTY not in chance and CHANCE not in chance
    study_rules = read('common/scripted_triggers/yongle_maa_triggers.txt')
    active_study = body(study_rules, 'yongle_maa_active_study_available')
    local_study = body(active_study, 'trigger_if')
    assert f'has_variable = {AUTHORIZED_STUDY} has_variable = {LEGACY_TIER_PENALTY}' in body(local_study, 'limit')
    assert 'yongle_maa_selected_unit_available = ' in local_study
    assert SOURCE not in active_study
    validate_reference_events(read, (zh, en))
    assert read(REFERENCE_LINK_GUI).strip() == render_reference_link_gui(game).strip()
    effects = read('common/scripted_effects/yongle_maa_effects.txt')
    assert 'trigger_event' not in effects
    settlement = body(body(effects, 'yongle_maa_settle_once_effect'), 'if')
    assert all(field in body(settlement, 'limit') for field in (FIELDWORK_STARTED, SETTLED, 'yongle_maa_active_study_available = yes'))
    assert settlement.index(f'name = {SETTLED}') < settlement.index('yongle_maa_finish_effect = yes')
    result = body(events, 'yongle_maa.0005')
    assert 'hidden = yes' in result and 'this = scope:activity' in body(result, 'trigger')
    dispatch = body(result, 'immediate')
    assert dispatch.index('yongle_maa_settle_once_effect = yes') < dispatch.index('flag:success')
    for eid, outcome in (('0006', 'success'), ('0007', 'failure')):
        result_event = body(events, f'yongle_maa.{eid}')
        assert 'type = activity_event' in result_event
        assert f'desc = yongle_maa_{outcome}_scene' in result_event
        assert f'name = yongle_maa_{outcome}_continue' in body(result_event, 'option')
        branch = body(dispatch, 'if' if outcome == 'success' else 'else_if')
        assert f'flag:{outcome}' in body(branch, 'limit')
        assert f'trigger_event = yongle_maa.{eid}' in branch
    choice_branch = body(body(dispatch, 'if'), 'if')
    assert 'yongle_maa_can_choose_terrain = yes' in body(choice_branch, 'limit')
    assert 'trigger_event = yongle_maa.0008' in choice_branch
    choose_terrain = body(events, 'yongle_maa.0008')
    assert 'type = activity_event' in choose_terrain and 'random_list' not in choose_terrain
    assert f'remove_variable = {PENDING}' in choose_terrain
    reward_triggers = read('common/scripted_triggers/yongle_maa_reward_triggers.txt')
    terrain_guard = body(reward_triggers, 'yongle_maa_can_choose_terrain')
    assert f'has_variable = {PENDING}' in terrain_guard and f'var:{BOOK} ?= {{ artifact_owner = scope:host' in terrain_guard
    assert effects.count(f'name = {OUTCOME} value = flag:success') == len(UNITS)
    assert effects.count(f'name = {OUTCOME} value = flag:failure') == len(UNITS)
    assert effects.count('factor = scope:activity.yongle_maa_success_chance') == len(UNITS)
    assert effects.count('factor = scope:activity.yongle_maa_failure_chance') == len(UNITS)
    conclusion = body(activity, 'conclusion_description')
    assert all(key in conclusion for key in ('yongle_maa_result_2', 'yongle_maa_result_3'))
    host_portrait = body(body(activity, 'window_characters'), 'host')
    assert 'add_to_list = characters' in body(host_portrait, 'effect')
    assert 'activity_plugin_widgets_conclusion' not in activity
    for outcome in ('success', 'failure'):
        reward = body(effects, f'yongle_maa_{outcome}_reward')
        entry = body(body(reward, 'scope:activity'), 'add_activity_log_entry')
        assert 'show_in_conclusion = yes' in entry and 'yongle_maa_grant_temporary_bonus_effect' in entry
        assert f'key = yongle_maa_{outcome}_log' in entry
    success = body(effects, 'yongle_maa_success_reward')
    failure = body(effects, 'yongle_maa_failure_reward')
    assert 'complete_activity_intent = yes' in success and 'complete_activity_intent' not in failure
    grant = body(body(body(success, 'scope:activity'), 'add_activity_log_entry'), 'scope:yongle_maa_book')
    assert 'limit = { always = $CATEGORY_BONUS$ NOT = { has_artifact_modifier = $MODIFIER$ } }' in grant
    assert 'add_artifact_modifier = $MODIFIER$' in grant and 'set_variable = { name = $UNIT$ value = yes }' in grant
    assert grant.index('add_artifact_modifier = $UNIT$_third_reward') < grant.index(f'name = {THIRD_GRANTED}')
    event_text = body(body(events, 'yongle_maa.0006'), 'desc')
    modifiers = read('common/modifiers/yongle_maa_modifiers.txt')
    values = read('common/script_values/yongle_maa_values.txt')
    native_units = {}
    for source in {source for _, _, source, *_ in REGIMENTS}:
        original = (game / f'common/men_at_arms_types/{source}.txt').read_text(encoding='utf-8-sig')
        native_units.update(children(original))
    assert len(native_units) == len(REGIMENTS) == len(UNIT_RULES) == 112
    assert native_units.keys() == UNIT_RULES.keys()
    assert {'light_horsemen', 'bowmen', 'armored_footmen'} <= CATEGORY_CONTRIBUTORS
    assert 'accolade_maa_outriders' not in CATEGORY_CONTRIBUTORS
    assert all(unit in CATEGORY_CONTRIBUTORS for unit, _, source, *_ in UNITS if source == '00_maa_types')
    active_ids = {unit for unit, *_ in UNITS}
    for unit, native_unit in native_units.items():
        fields = {name: value for name, _, _, value in scalar_fields(native_unit)}
        assert (fields.get('special_recruit_only') != 'yes') == (unit in active_ids), unit
    for unit, category, source, *_ in UNITS:
        key = f'yongle_maa_{unit}'
        award = f'{key}_contribution'
        assert zh.get(award) and en.get(award)
        assert f'has_artifact_modifier = {award}' in body(values, f'{award}_applied')
        _, currency, _, reward_type, amount = UNIT_RULES[unit]
        contributes = unit in CATEGORY_CONTRIBUTORS
        stat = 'siege_value' if category == 'siege_weapon' else 'damage'
        assert body(modifiers, award).strip() == f'{category}_{stat}_mult = {"0.01" if contributes else "0"}'
        assert body(modifiers, f'{key}_third_reward').strip() == f'{reward_type} = {amount}'
        unlocked = f'{key}_third_unlocked'
        assert all(unlocked in desc for desc in (event_text, conclusion))
        assert f'has_artifact_modifier = {key}_third_reward' in body(values, f'{key}_third_reward_applied')
        assert all(f"[Artifact.MakeScope.ScriptValue('{key}_rank')|0]" in catalog[f'{key}_rank_text']
                   for catalog in (zh, en))
        assert f'has_variable = {key}' in body(values, f'{key}_rank')
        terrains = favorable_terrain(native_units[unit])
        assert f'UNIT = {key} REGIMENT = {unit} MODIFIER = {award} TERRAIN = {"yes" if terrains else "no"} CATEGORY_BONUS = {"yes" if contributes else "no"}' in effects
        assert body(triggers, f'{key}_eligible').strip() == f'any_maa_regiment = {{ is_maa_type = {unit} }} yongle_maa_needs_study = {{ UNIT = {unit} }}'
        for terrain in terrains:
            total = body(values, f'{key}_{terrain}_terrain_total')
            for rank in RANKS:
                assert body(modifiers, f'{key}_{terrain}_study_{rank}').strip() == f'{terrain}_advantage = 1'
                assert f'has_artifact_modifier = {key}_{terrain}_study_{rank}' in total
        assert read('common/scripted_effects/yongle_form_effects.txt').count(f'name = {key}_successes value =') == 3
    assert 'limit = { $UNIT$_rank < 3 }' in grant and 'add_$CURRENCY$' not in grant
    assert 'yongle_maa_$UNIT$_rank >= 3' in body(triggers, 'yongle_maa_needs_study')
    assert 'var:$UNIT$_successes = 3 NOT = { has_artifact_modifier = $UNIT$_third_reward }' in grant
    for index, category in enumerate(CATEGORIES, 20):
        unit_count = sum(group == category for _, group, *_ in UNITS)
        category_picker = '\n'.join(listing_pages(f'yongle_maa.{index + 80:04d}', unit_count))
        external_picker = '\n'.join(listing_pages(f'yongle_maa.{index + 100:04d}', unit_count))
        assert f'trigger_event = yongle_maa.{index + 80:04d}' in own_browse
        assert f'trigger_event = yongle_maa.{index + 100:04d}' in browse
        category_page = (index - 20) // PAGE_SIZE
        assert f'trigger_event = {page_ids(OWN_BROWSE, len(CATEGORIES))[category_page]}' in category_picker
        assert f'trigger_event = {page_ids(BROWSE, len(CATEGORIES))[category_page]}' in external_picker
        assert 'yongle_maa_can_request_unit' not in category_picker
        entry = body(events, f'yongle_maa.{index:04d}')
        assert 'window =' not in entry and 'left_portrait = root' in entry
        assert 'container = "custom_widgets_container"' in entry
        assert entry.count('option = {') == 1
        artwork = read(f'gui/event_window_widgets/yongle_maa_{category}_view.gui')
        assert 'size = { 460 330 }' in artwork and 'CenterCrop' not in artwork
        for unit, unit_category, *_ in UNITS:
            if category == unit_category:
                assert f'trigger = {{ yongle_maa_{unit}_eligible = yes }}' in category_picker
                assert f'yongle_maa_can_request_unit = {{ UNIT = {unit} }}' in external_picker
                assert f"Var('yongle_maa_{unit}').IsSet" in artwork
                assert f'text = "{unit}_flavor"' in artwork
                assert f'text = "yongle_maa_{unit}_detail"' not in artwork
        assert 'size = { 170 100 }' in artwork
        assert ('text = "yongle_maa_no_contribution"' in artwork) == any(
            unit in CATEGORY_CONTRIBUTORS for unit, group, *_ in UNITS if group == category)


def validate_reference_events(read, languages):
    rules = read('common/scripted_triggers/yongle_maa_reference_triggers.txt')
    candidate = body(rules, 'yongle_maa_reference_candidate')
    assert 'yongle_is_archive_keeper_trigger' in candidate
    assert 'is_vassal_or_below_of = $REQUESTER$ in_diplomatic_range = $REQUESTER$' in candidate
    assert 'county.holder = prev' in body(candidate, 'custom_tooltip')
    assert 'hidden_trigger' not in rules
    requestable = body(rules, 'yongle_maa_can_request_unit')
    assert 'yongle_maa_needs_study = { UNIT = $UNIT$ }' in requestable
    assert f'name = {AVAILABLE}' in requestable and 'any_in_list' not in requestable
    effects = read('common/scripted_effects/yongle_maa_reference_effects.txt')
    indexer = body(effects, 'yongle_maa_reference_index_units')
    assert indexer.count('every_ruler =') == 1
    rulers = body(indexer, 'every_ruler')
    assert f'name = {CANDIDATES} target = scope:yongle_maa_indexed_lord' in rulers
    assert body(rulers, 'every_maa_regiment').count('add_to_variable_list =') == len(UNITS)
    owns = body(rules, 'yongle_maa_reference_owns_unit')
    assert owns.count('any_maa_regiment =') == len(UNITS)
    for unit, *_ in UNITS:
        assert f'$UNIT$ = flag:yongle_maa_{unit} any_maa_regiment = {{ is_maa_type = {unit} }}' in owns
    events = read('events/yongle_maa_reference_events.txt')
    listing = body(events, 'yongle_maa_reference.0001')
    prepare = body(body(events, 'yongle_maa_reference.0005'), 'immediate')
    assert f'variable = {CANDIDATES}' in body(prepare, 'every_in_list')
    assert prepare.count('order_by = yongle_maa_reference_chance') == 4
    assert prepare.count('max = 1') == 4
    send_options = children(listing, 'option')[:4]
    assert len(send_options) == 4
    assert listing.count(f"add_internal_flag = {REFERENCE_LINK_FLAG}") == 4
    for index in range(1, 5):
        slot = f'yongle_maa_reference_slot_{index}'
        option = send_options[index - 1][1]
        key = f'yongle_maa_send_reference_{index}'
        assert f'name = {key}' in option
        assert f'add_internal_flag = {REFERENCE_LINK_FLAG}' in option
        for loc in languages:
            assert f'[{slot}.GetShortUIName]' == loc[key]
        assert prepare.count(f'save_scope_as = {slot}') == 2
        assert f'scope:{slot} ?= {{ yongle_maa_reference_matches_selection = yes }}' in listing
    assert 'yongle_maa_reference_matches_selection = yes' in body(listing, 'trigger')
    assert 'trigger_event = yongle_maa_reference.0001' in body(prepare, 'if')
    assert f'name = {AVAILABLE} target = scope:yongle_maa_reference_selected_unit' in body(prepare, 'else')
    assert listing.count('trigger_event = { id = yongle_maa_reference.0002 days = 30 }') == 4
    reply = body(events, 'yongle_maa_reference.0002')
    assert f'var:{REQUEST} ?= scope:{LORD}' in reply and f'var:{UNIT} ?= scope:yongle_maa_reference_selected_unit' in reply
    assert f'chance = {CHANCE}' in reply
    assert f'name = {DESTINATION} value = scope:{LORD}.capital_province' in reply
    plan = body(rules, 'yongle_maa_reference_can_plan')
    assert 'yongle_maa_has_reference_destination = yes' in plan
    destinations = body(rules, 'yongle_maa_has_reference_destination')
    fallback = body(destinations, 'trigger_if')
    assert f'NOT = {{ exists = var:{DESTINATION} }}' in body(fallback, 'limit')
    assert 'yongle_maa_has_legacy_reference_destination = yes' in fallback
    legacy = body(rules, 'yongle_maa_has_legacy_reference_destination')
    resolve = body(legacy, 'trigger_if')
    assert body(resolve, 'limit').strip() == f'exists = var:{REQUEST}'
    assert body(resolve, f'var:{REQUEST}').strip() == 'exists = capital_province'
    assert body(legacy, 'trigger_else').strip() == 'always = no'
    planner = body(body(effects, 'yongle_maa_reference_open_planner'), 'if')
    save_legacy = body(planner, 'if')
    assert 'yongle_maa_has_legacy_reference_destination = yes' in body(save_legacy, 'limit')
    assert f'name = {DESTINATION} value = var:{REQUEST}.capital_province' in save_legacy
    assert 'yongle_maa_reference_candidate' not in plan and 'yongle_maa_reference_owns_unit' not in plan
    acceptance = body(read('common/script_values/yongle_maa_reference_values.txt'), CHANCE)
    modifiers = body(acceptance, 'if')
    assert f'add = "opinion(scope:{REQUESTER})"' in modifiers
    tier_gap = body(modifiers, 'add')
    assert f'value = scope:{REQUESTER}.highest_held_title_tier' in tier_gap
    assert 'subtract = highest_held_title_tier' in tier_gap and 'multiply = 5' in tier_gap
    assert all('type = letter_event' in body(events, f'yongle_maa_reference.{number}') for number in ('0003', '0004'))
