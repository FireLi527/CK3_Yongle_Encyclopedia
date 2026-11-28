"""Generate the painted-world ledger, intake, passive rewards and reader."""
from script_patch import PatchContext

from decimal import Decimal
from textwrap import indent
from world_rules import STEWARD_AWARD_LIMIT, STEWARD_BONUS_FIELDS, CATEGORIES, CATEGORY_IDS, REWARD_CATEGORY_IDS, NEW_CATEGORIES, PEOPLE_PAGES, QUALITY_THRESHOLDS, NAMES, EN_NAMES, POOLS, ICONS, BITS, notification_reward_units, reward_line, trait_data, any_traits, qualification_rules

from world_integer_rewards import VERSION_VARIABLE, LEGACY_VERSION_VARIABLE, upgrade_effect, roll_conversion

# Reuse the same native effect for final settlement and preview. A voluntary
# request never becomes a dread award, even if its surrounding context changes.
PRISONER_DREAD_EFFECT = '''if = {
    limit = {
        NOT = { exists = scope:yongle_persuasion_consent }
        scope:yongle_world_subject = { NOT = { this = root } is_alive = yes is_imprisoned = yes imprisoner = root }
    }
    add_dread = 2
}'''


def write_world(write, mod, game, zh, en):
    from localization_layout import LAYOUT
    groups = []
    zh['yongle_manage_decision_tooltip'] = '选择查阅人物卷或宝物卷'
    en['yongle_manage_decision_tooltip'] = 'Choose the volume of lives or artifacts'

    def loc(key, chinese, english, section='事件、选项与说明'):
        zh[key] = chinese
        en[key] = english
        groups.append((section, key))
        return key

    traits = trait_data(game, mod)
    rules = qualification_rules(traits)
    genetic = [name for name, meta in traits.items() if meta['genetic']]
    for cat in CATEGORIES:
        loc('yongle_world_cat_' + cat, NAMES[cat], EN_NAMES[cat], '人物卷分类')

    _write_qualification_triggers(write, rules, genetic, traits)
    recorded_keys = _recorded_person_keys()
    refresh = _write_reward_values_and_modifiers(write, genetic, recorded_keys, loc)
    effects = (
        _render_book_ledger(refresh)
        + _render_reward_draws()
        + _render_person_capture(recorded_keys)
    )
    write('common/scripted_effects/yongle_world_effects.txt', effects, True)
    _write_intake_entry_points(write, loc)
    _write_world_events(write, loc)
    _write_effects_widget(write, loc)
    _write_custom_loc(write, loc)
    _register_world_layout(LAYOUT, groups)
    _patch_book_integration(write, mod)
    return {'genetic_traits': genetic, 'traits': traits, 'rules': rules}



def _write_qualification_triggers(write, rules, genetic, traits):
    triggers = '''
yongle_world_has_book_trigger = { any_character_artifact = { has_variable = yongle_is_encyclopedia } }
yongle_world_capture_valid_trigger = {
    is_alive = yes
    NOT = { yongle_is_archive_keeper_trigger = yes }
    yongle_world_has_book_trigger = yes
    exists = scope:yongle_world_subject
    exists = scope:yongle_world_book
    any_character_artifact = { this = scope:yongle_world_book has_variable = yongle_is_encyclopedia }
    scope:yongle_world_subject = {
        is_alive = yes
        NOT = { yongle_is_archive_keeper_trigger = yes }
        NOT = { has_character_flag = yongle_world_recorded }
        NOT = { has_variable = yongle_world_category }
        OR = {
            this = root
            AND = { is_imprisoned = yes imprisoner = root }
        }
    }
}
'''
    for level in (2, 3):
        choices = [name for name in genetic if traits[name]['level'] >= level]
        triggers += f'yongle_world_genetic_level_{level}_trigger = {{ {any_traits(choices, traits)} }}\n'
    for cat, tiers in rules.items():
        for tier, condition in tiers.items():
            triggers += f'yongle_world_{cat}_tier_{tier}_trigger = {{ {condition} }}\n'
    triggers += 'yongle_world_selected_category_valid_trigger = {\n trigger_if = {\n  limit = { exists = scope:yongle_world_subject exists = scope:yongle_world_category }\n  OR = {\n'
    for n, cat in enumerate(CATEGORIES, 1):
        condition = f'yongle_world_{cat}_tier >= 1' if cat in POOLS else 'always = yes'
        triggers += f'  AND = {{ scope:yongle_world_category = {n} scope:yongle_world_subject = {{ {condition} }} }}\n'
    triggers += '  }\n }\n trigger_else = { always = no }\n}\n'
    write('common/scripted_triggers/yongle_world_triggers.txt', triggers, True)


def _recorded_person_keys():
    recorded_keys = ['yongle_world_entry_prowess', 'yongle_world_category', 'yongle_world_tier', 'yongle_world_quality', 'yongle_world_total_units', 'yongle_world_reward_count', 'yongle_world_order']
    recorded_keys += [f'yongle_world_reward_{cat}_{i}' for cat, rewards in POOLS.items() for i in range(len(rewards))]
    return recorded_keys


def _write_reward_values_and_modifiers(write, genetic, recorded_keys, loc):
    values = 'yongle_world_genetic_count = {\n    value = 0\n'
    for name in genetic:
        values += f'    if = {{ limit = {{ has_trait = {name} }} add = 1 }}\n'
    values += '}\n'
    for cat in POOLS:
        values += f'yongle_world_{cat}_tier = {{\n value = 0\n'
        for tier in (3, 2, 1):
            values += f' {"if" if tier == 3 else "else_if"} = {{ limit = {{ yongle_world_{cat}_tier_{tier}_trigger = yes }} value = {tier} }}\n'
        values += '}\n'
    values += '''
yongle_world_highest_ability = { value = diplomacy min = learning }
'''
    for name, axis in (
        ('ability', 'yongle_world_highest_ability'),
        ('martial', 'martial'),
        ('stewardship', 'stewardship'),
        ('intrigue', 'intrigue'),
        ('prowess', 'prowess'),
    ):
        thresholds = (15, 25, 35, 45, 60) if name == 'prowess' else QUALITY_THRESHOLDS
        values += _render_quality_value(name, axis, thresholds)
    values += '''
yongle_world_combat_quality = { value = yongle_world_martial_quality min = yongle_world_prowess_quality }
yongle_world_rebel_quality = { value = yongle_world_combat_quality }
yongle_world_down_chance = {
    value = 80
    if = { limit = { scope:yongle_world_subject = { var:yongle_world_quality >= 5 } } value = 10 }
    else_if = { limit = { scope:yongle_world_subject = { var:yongle_world_quality >= 4 } } value = 20 }
    else_if = { limit = { scope:yongle_world_subject = { var:yongle_world_quality >= 3 } } value = 35 }
    else_if = { limit = { scope:yongle_world_subject = { var:yongle_world_quality >= 2 } } value = 50 }
    else_if = { limit = { scope:yongle_world_subject = { var:yongle_world_quality >= 1 } } value = 65 }
}
yongle_world_second_down_chance = {
    value = 40
    if = { limit = { scope:yongle_world_subject = { var:yongle_world_quality >= 5 } } value = 5 }
    else_if = { limit = { scope:yongle_world_subject = { var:yongle_world_quality >= 4 } } value = 10 }
    else_if = { limit = { scope:yongle_world_subject = { var:yongle_world_quality >= 3 } } value = 15 }
    else_if = { limit = { scope:yongle_world_subject = { var:yongle_world_quality >= 2 } } value = 20 }
    else_if = { limit = { scope:yongle_world_subject = { var:yongle_world_quality >= 1 } } value = 30 }
}
'''

    for key in recorded_keys:
        values += f'''{key}_recorded = {{
    value = 0
    if = {{ limit = {{ is_alive = yes has_variable = {key} }} value = var:{key} }}
    else_if = {{ limit = {{ is_alive = no has_dead_character_variable = {key} }} value = dead_var:{key} }}
}}
'''

    # All ledger totals are integers. One unit is 0.02% (or 0.02 advantage).
    # This represents 0.5/0.4/0.3 and their one-fifth diminished contributions
    # exactly, without multiplying, copying or recalculating an old reward.
    modifiers = ''
    refresh = ''
    for cat_index, (cat, rewards) in enumerate(POOLS.items()):
        for i, reward in enumerate(rewards):
            slot = f'{cat}_{i}'
            values += f'yongle_world_person_{slot}_display = {{ value = yongle_world_reward_{slot}_recorded multiply = 0.02 }}\n'
            values += f'yongle_world_total_{slot}_display = {{ value = var:yongle_world_score_{slot} multiply = 0.02 }}\n'
            for bit in range(BITS):
                key = f'yongle_world_{slot}_b{bit}'
                base = Decimal('0.02' if reward.points else '0.0002')
                amount = base * (1 << bit) * reward.sign
                modifiers += f'{key} = {{ icon = {ICONS[cat_index]} {reward.field} = {amount:f} }}\n'
                loc(key, '画中世界 · ' + reward.zh, 'Painted World: ' + reward.en, '内部累计修正：二进制分量；数值由名录汇总，不手改')
                values += f'yongle_world_{slot}_bit_{bit} = {{ value = var:yongle_world_score_{slot} divide = {1 << bit} floor = yes modulo = 2 }}\n'
            slot_refresh = _render_reward_refresh(slot, cat in NEW_CATEGORIES)
            if slot == 'schemers_2':
                secrecy = slot_refresh + 'set_variable = { name = yongle_world_secrecy_modifier_v1 value = yes }\n'
                refresh += 'yongle_world_refresh_secrecy_effect = yes\n'
            else:
                refresh += slot_refresh
    write('common/modifiers/yongle_world_modifiers.txt', modifiers, True)
    write('common/script_values/yongle_world_values.txt', values, True)
    return (
        'yongle_world_refresh_modifiers_effect = {\n    hidden_effect = {\n'
        + indent(refresh, '        ') + '    }\n}\n'
        + 'yongle_world_refresh_secrecy_effect = {\n    hidden_effect = {\n'
        + indent(secrecy, '        ') + '    }\n}\n'
    )


def _render_reward_refresh(slot, optional_score):
    # Modifier removals without a matching bit are unnecessary. Keep both
    # the removals and the reattachment out of effect descriptions.
    removals = ''
    additions = ''
    for bit in range(BITS):
        modifier = f'yongle_world_{slot}_b{bit}'
        removals += f'''if = {{
    limit = {{ has_artifact_modifier = {modifier} }}
    remove_artifact_modifier = {modifier}
}}
'''
        additions += f'if = {{ limit = {{ yongle_world_{slot}_bit_{bit} >= 1 }} add_artifact_modifier = {modifier} }}\n'
    if optional_score:
        # An old deployed host may return before the book is prepared.
        additions = (f'if = {{ limit = {{ has_variable = yongle_world_score_{slot} }}\n'
                     + indent(additions, '    ') + '}\n')
    return removals + additions


def _render_quality_value(name, axis, thresholds):
    text = f'yongle_world_{name}_quality = {{\n    value = 0\n'
    for quality, threshold in reversed(tuple(enumerate(thresholds, 1))):
        branch = 'if' if quality == len(thresholds) else 'else_if'
        text += f'    {branch} = {{ limit = {{ {axis} >= {threshold} }} value = {quality} }}\n'
    return text + '}\n'


def _render_book_ledger(refresh):
    effects = '''
yongle_world_prepare_book_effect = {
    if = {
        limit = { NOT = { has_variable = yongle_world_people_count } }
        set_variable = { name = yongle_world_people_count value = 0 }
'''
    data_vars = ['yongle_world_people_count', VERSION_VARIABLE, LEGACY_VERSION_VARIABLE, 'yongle_world_display_cache']
    for cat in CATEGORIES:
        effects += f'        set_variable = {{ name = yongle_world_count_{cat} value = 0 }}\n'
        data_vars.append('yongle_world_count_' + cat)
        if cat in POOLS:
            effects += f'        set_variable = {{ name = yongle_world_draws_{cat} value = 0 }}\n'
            data_vars.append('yongle_world_draws_' + cat)
            for i in range(len(POOLS[cat])):
                effects += f'        set_variable = {{ name = yongle_world_score_{cat}_{i} value = 0 }}\n'
                data_vars.append(f'yongle_world_score_{cat}_{i}')
    effects += '    }\n'
    # Existing books skip the main initializer. Seed only missing new counters.
    for cat in NEW_CATEGORIES:
        for key in (f'yongle_world_count_{cat}', f'yongle_world_draws_{cat}',
                    *(f'yongle_world_score_{cat}_{i}' for i in range(len(POOLS[cat])))):
            effects += f'    if = {{ limit = {{ NOT = {{ has_variable = {key} }} }} set_variable = {{ name = {key} value = 0 }} }}\n'
    effects += '''    yongle_world_upgrade_integer_rewards_effect = yes
    if = {
        limit = {
            NOT = { has_variable = yongle_world_secrecy_modifier_v1 }
            has_variable = yongle_world_score_schemers_2
        }
        if = {
            limit = { var:yongle_world_score_schemers_2 > 0 }
            yongle_world_refresh_secrecy_effect = yes
        }
        else = { set_variable = { name = yongle_world_secrecy_modifier_v1 value = yes } }
    }
    if = {
        limit = {
            has_variable = yongle_world_host_active
            NOT = { has_variable = yongle_world_deployed_rewards_restored }
        }
        yongle_world_refresh_modifiers_effect = yes
        set_variable = { name = yongle_world_deployed_rewards_restored value = yes }
    }
}
''' + refresh + upgrade_effect()
    # Reader lists are derived views. Rebuild from the authoritative references,
    # including dead people without a personal reward snapshot.
    effects += '''
yongle_world_refresh_reader_effect = {
    save_scope_as = yongle_world_reader_book
    set_variable = { name = yongle_world_people_count value = 0 }
'''
    for cat in CATEGORIES:
        effects += f'''    set_variable = {{ name = yongle_world_count_{cat} value = 0 }}
    clear_variable_list = yongle_world_people_{cat}_sorted
    every_in_list = {{
        variable = yongle_world_people_{cat}
        limit = {{ NOT = {{ yongle_is_archive_keeper_trigger = yes }} }}
        scope:yongle_world_reader_book = {{
            change_variable = {{ name = yongle_world_count_{cat} add = 1 }}
            change_variable = {{ name = yongle_world_people_count add = 1 }}
        }}
    }}
    if = {{
        limit = {{ var:yongle_world_count_{cat} > 0 }}
'''
        for tier in (3, 2, 1, 0):
            order = '{ value = yongle_world_order_recorded multiply = -1 }' if cat == 'ordinary' else 'yongle_world_total_units_recorded'
            effects += f'''        ordered_in_list = {{
            variable = yongle_world_people_{cat}
            limit = {{ NOT = {{ yongle_is_archive_keeper_trigger = yes }} yongle_world_tier_recorded = {tier} }}
            order_by = {order}
            max = scope:yongle_world_reader_book.var:yongle_world_count_{cat}
            check_range_bounds = no
            save_scope_as = yongle_world_sort_person
            scope:yongle_world_reader_book = {{ add_to_variable_list = {{ name = yongle_world_people_{cat}_sorted target = scope:yongle_world_sort_person }} }}
        }}
'''
        effects += '    }\n'
    effects += '}\n'
    effects += '''
yongle_world_copy_book_effect = {
    scope:yongle_form_source = {
'''
    for key in data_vars + ['yongle_world_host_active', 'yongle_world_host_roster_count', 'yongle_world_host_owner', 'yongle_world_ever_raised', 'yongle_world_cooldown_days', 'yongle_world_cooldown_until']:
        effects += f'        if = {{ limit = {{ has_variable = {key} }} scope:yongle_current = {{ set_variable = {{ name = {key} value = scope:yongle_form_source.var:{key} }} }} }}\n'
    for cat in CATEGORIES:
        for suffix in ('', '_sorted'):
            key = f'yongle_world_people_{cat}{suffix}'
            effects += f'''        every_in_list = {{
            variable = {key}
            save_scope_as = yongle_world_copy_person
            scope:yongle_current = {{ add_to_variable_list = {{ name = {key} target = scope:yongle_world_copy_person }} }}
        }}
'''
    effects += '''    }
    scope:yongle_current = {
        yongle_world_prepare_book_effect = yes
        if = {
            limit = { has_variable = yongle_world_cooldown_until }
            set_variable = { name = yongle_world_cooldown_days value = yongle_world_cooldown_remaining }
            if = {
                limit = { var:yongle_world_cooldown_days > 0 }
                set_variable = { name = yongle_world_cooldown_due value = yes days = yongle_world_cooldown_remaining }
            }
            else = {
                remove_variable = yongle_world_cooldown_days
                remove_variable = yongle_world_cooldown_until
                remove_variable = yongle_world_cooldown_due
            }
        }
        yongle_world_start_watch_effect = yes
    }
}
'''
    return effects


def _render_award_picker(cat, rewards, indent):
    text = f'{indent}random_list = {{\n'
    for i in range(len(rewards)):
        text += f'''{indent}    1 = {{
{indent}        trigger = {{ scope:yongle_world_subject = {{ NOT = {{ has_variable = yongle_world_reward_{cat}_{i} }} }} }}
{indent}        yongle_world_award_{cat}_{i}_effect = yes
{indent}    }}
'''
    return text + f'{indent}}}\n'


def _render_steward_bonus_draw(rewards):
    triggers = ' '.join(f'has_variable = yongle_world_reward_stewards_{i}'
                        for i, reward in enumerate(rewards) if reward.field in STEWARD_BONUS_FIELDS)
    return f'''    if = {{
        limit = {{
            scope:yongle_world_subject = {{
                var:yongle_world_reward_count < {STEWARD_AWARD_LIMIT}
                OR = {{ {triggers} }}
            }}
        }}
''' + _render_award_picker('stewards', rewards, '        ') + '    }\n'


def _render_reward_draws():
    effects = ''
    for cat, rewards in POOLS.items():
        effects += f'yongle_world_draw_{cat}_effect = {{\n'
        effects += '''    set_variable = { name = yongle_world_draw_remaining value = 1 }
    if = {
        limit = { scope:yongle_world_subject = { var:yongle_world_tier = 3 } }
        random_list = {
            50 = { set_variable = { name = yongle_world_draw_remaining value = 2 } }
            50 = { set_variable = { name = yongle_world_draw_remaining value = 3 } }
        }
    }
    else_if = {
        limit = { scope:yongle_world_subject = { var:yongle_world_tier = 2 } }
        random_list = {
            50 = { set_variable = { name = yongle_world_draw_remaining value = 1 } }
            50 = { set_variable = { name = yongle_world_draw_remaining value = 2 } }
        }
    }
    while = {
        limit = { var:yongle_world_draw_remaining > 0 }
'''
        effects += _render_award_picker(cat, rewards, '        ')
        effects += '''        change_variable = { name = yongle_world_draw_remaining subtract = 1 }
    }
    remove_variable = yongle_world_draw_remaining
'''
        if cat == 'stewards':
            effects += _render_steward_bonus_draw(rewards)
        effects += '}\n'
        for i, reward in enumerate(rewards):
            effects += f'''yongle_world_award_{cat}_{i}_effect = {{
    set_variable = {{ name = yongle_world_roll_units value = 25 }}
    random = {{
        chance = yongle_world_down_chance
        set_variable = {{ name = yongle_world_roll_units value = 20 }}
        random = {{ chance = yongle_world_second_down_chance set_variable = {{ name = yongle_world_roll_units value = 15 }} }}
    }}
    if = {{
        limit = {{ var:yongle_world_draws_{cat} >= 20 }}
        set_variable = {{ name = yongle_world_roll_units value = {{ value = var:yongle_world_roll_units divide = 5 }} }}
    }}
{roll_conversion(reward)}    change_variable = {{ name = yongle_world_score_{cat}_{i} add = var:yongle_world_roll_units }}
    change_variable = {{ name = yongle_world_draws_{cat} add = 1 }}
    scope:yongle_world_subject = {{
        set_variable = {{ name = yongle_world_reward_{cat}_{i} value = scope:yongle_world_book.var:yongle_world_roll_units }}
        change_variable = {{ name = yongle_world_total_units add = scope:yongle_world_book.var:yongle_world_roll_units }}
        change_variable = {{ name = yongle_world_reward_count add = 1 }}
    }}
    remove_variable = yongle_world_roll_units
}}
'''
    return effects


def _render_person_capture(recorded_keys):
    effects = '''
yongle_world_record_person_effect = {
    if = {
        limit = { yongle_world_capture_valid_trigger = yes yongle_world_selected_category_valid_trigger = yes }
        save_scope_as = yongle_world_collector
        scope:yongle_world_subject = {
            add_character_flag = yongle_world_recorded
            set_variable = { name = yongle_world_entry_date value = current_date }
            set_variable = { name = yongle_world_category value = scope:yongle_world_category }
            set_variable = { name = yongle_world_tier value = 0 }
            set_variable = { name = yongle_world_quality value = 0 }
            set_variable = { name = yongle_world_total_units value = 0 }
            set_variable = { name = yongle_world_reward_count value = 0 }
'''
    qualities = {
        'wanghou': 'value = prestige_level min = 0 max = 5',
        'religion': 'value = piety_level min = 0 max = 5',
        'heroes': 'value = yongle_world_combat_quality',
        'scholars': 'value = yongle_world_ability_quality',
        'wonders': 'value = var:yongle_world_tier multiply = 2 subtract = 1',
        'rebels': 'value = yongle_world_rebel_quality',
        'stewards': 'value = yongle_world_stewardship_quality',
        'schemers': 'value = yongle_world_intrigue_quality',
    }
    for cat, n in REWARD_CATEGORY_IDS.items():
        effects += f'''            if = {{
                limit = {{ var:yongle_world_category = {n} }}
                set_variable = {{ name = yongle_world_tier value = yongle_world_{cat}_tier }}
                set_variable = {{ name = yongle_world_quality value = {{ {qualities[cat]} }} }}
            }}
'''
    effects += '''        }
        scope:yongle_world_book = {
            yongle_world_prepare_book_effect = yes
            change_variable = { name = yongle_world_people_count add = 1 }
            scope:yongle_world_subject = { set_variable = { name = yongle_world_order value = scope:yongle_world_book.var:yongle_world_people_count } }
'''
    for n, cat in enumerate(CATEGORIES, 1):
        effects += f'''            if = {{
                limit = {{ scope:yongle_world_subject = {{ var:yongle_world_category = {n} }} }}
                change_variable = {{ name = yongle_world_count_{cat} add = 1 }}
                add_to_variable_list = {{ name = yongle_world_people_{cat} target = scope:yongle_world_subject }}
'''
        if cat in POOLS:
            effects += f'                yongle_world_draw_{cat}_effect = yes\n'
        effects += '            }\n'
    effects += '''            yongle_world_refresh_modifiers_effect = yes
        }
        if = {
            limit = { NOT = { scope:yongle_world_subject = root } }
            scope:yongle_world_subject = {
                every_close_family_member = {
                    limit = { is_alive = yes NOT = { yongle_is_archive_keeper_trigger = yes } NOT = { this = scope:yongle_world_collector } }
                    add_opinion = { target = scope:yongle_world_collector modifier = yongle_world_lost_family_opinion }
                }
            }
        }
        if = {
            limit = {
                OR = {
                    NOT = { exists = scope:yongle_prison_automatic_entry }
                    yongle_prison_notices_allowed_trigger = yes
                }
            }
            send_interface_message = {
                type = yongle_success_message
                title = yongle_world_entered_title
                desc = yongle_world_entered_desc
                right_icon = scope:yongle_world_subject
            }
        }
        if = {
            limit = { scope:yongle_world_subject = root exists = player_heir }
            scope:yongle_world_book = {
                set_variable = { name = suppress_artifact_notifications value = yes days = 1 }
                set_owner = { target = scope:yongle_world_collector.player_heir generate_history = no }
            }
        }
        yongle_world_preserve_person_effect = yes
        scope:yongle_world_book = { yongle_world_refresh_reader_effect = yes }
    }
}
'''
    effects += 'yongle_world_preserve_person_effect = {\n    scope:yongle_world_subject = {\n'
    for key in recorded_keys:
        effects += f'''        clear_saved_scope = yongle_world_saved_{key}
        if = {{
            limit = {{ has_variable = {key} }}
            save_scope_value_as = {{ name = yongle_world_saved_{key} value = var:{key} }}
        }}
'''
    effects += '''        death = { death_reason = death_yongle_painting }
        make_unprunable = yes
        add_dead_character_flag = { flag = yongle_world_recorded years = 10000 }
'''
    for key in recorded_keys:
        effects += f'''        if = {{
            limit = {{ exists = scope:yongle_world_saved_{key} }}
            set_dead_character_variable = {{ name = {key} value = scope:yongle_world_saved_{key} years = 10000 }}
        }}
'''
    effects += '    }\n}\n'
    commit = '        yongle_world_preserve_person_effect = yes'
    assert effects.count(commit) == 1
    effects = PatchContext('common/scripted_effects/yongle_world_effects.txt', 'world_build.patch').replace(effects, commit, PRISONER_DREAD_EFFECT + '\n' + commit, expected=1)
    return effects


def _write_intake_entry_points(write, loc):
    write('common/deathreasons/yongle_world_deaths.txt', 'death_yongle_painting = { public_knowledge = yes icon = "death_natural.dds" }', True)
    write('common/opinion_modifiers/yongle_world_opinions.txt', 'yongle_world_lost_family_opinion = { opinion = -15 years = 10 decaying = yes }', True)
    loc('death_yongle_painting', '进入了画中世界', 'entered the painted world', '入画记录与亲属好感')
    loc('yongle_world_lost_family_opinion', '亲人被收入画中', 'A relative taken into the painting', '入画记录与亲属好感')
    write('common/character_interactions/yongle_world_interactions.txt', '''
yongle_world_take_prisoner_interaction = {
    category = interaction_category_prison
    icon = artifact
    interface_priority = 45
    desc = yongle_world_take_prisoner_interaction_desc
    auto_accept = yes
    needs_confirmation = { always = no }
    is_shown = {
        scope:actor = { is_ai = no yongle_world_has_book_trigger = yes NOT = { yongle_is_archive_keeper_trigger = yes } }
        scope:recipient = { is_alive = yes is_imprisoned = yes imprisoner = scope:actor NOT = { yongle_is_archive_keeper_trigger = yes } }
    }
    is_valid = {
        scope:recipient = { is_alive = yes is_imprisoned = yes imprisoner = scope:actor NOT = { has_character_flag = yongle_world_recorded } NOT = { has_variable = yongle_world_category } NOT = { yongle_is_archive_keeper_trigger = yes } }
    }
    on_accept = {
        scope:recipient = { save_scope_as = yongle_world_subject }
        scope:actor = {
            yongle_find_or_create_effect = yes
            scope:yongle_current = { save_scope_as = yongle_world_book }
            trigger_event = yongle_world.0010
        }
    }
}
''', True)
    loc('yongle_world_take_prisoner_interaction', '收入画中', 'Take into the Painting', '囚犯互动')
    loc('yongle_world_take_prisoner_interaction_desc', '将这名囚犯收入《永乐大典》的画中世界。', 'Take this prisoner into the painted world of the Encyclopedia.', '囚犯互动')
    write('common/decisions/yongle_world_decisions.txt', '''
yongle_world_enter_self_decision = {
    picture = { reference = "gfx/interface/illustrations/decisions/decision_smith.dds" }
    desc = yongle_world_enter_self_decision_desc
    selection_tooltip = yongle_world_enter_self_decision_tooltip
    confirm_text = yongle_world_enter_self_decision_confirm
    is_shown = { is_ai = no is_alive = yes yongle_world_has_book_trigger = yes NOT = { yongle_is_archive_keeper_trigger = yes } }
    is_valid = { always = yes }
    effect = {
        hidden_effect = {
            save_scope_as = yongle_world_subject
            yongle_find_or_create_effect = yes
            scope:yongle_current = { save_scope_as = yongle_world_book }
            trigger_event = yongle_world.0010
        }
        custom_tooltip = yongle_world_enter_self_decision_tooltip
    }
    ai_check_interval = 0
}
''', True)
    loc('yongle_world_enter_self_decision', '进入画中世界', 'Enter the Painted World', '自己入画决议')
    loc('yongle_world_enter_self_decision_desc', '翻到人物卷，为自己留下一席。', 'Open the volume of lives and reserve a place for yourself.', '自己入画决议')
    loc('yongle_world_enter_self_decision_tooltip', '选择入画归类，然后确认进入画中世界', 'Choose a volume, then confirm your entry', '自己入画决议')
    loc('yongle_world_enter_self_decision_confirm', '翻开人物卷', 'Open the volume', '自己入画决议')
    loc('yongle_world_self_warning', '最终确认后，当前角色将死亡。有玩家继承人时，大典交给该继承人；没有可继续扮演的继承人时，游戏可能结束。', 'Final confirmation kills your current character. The book passes to your player heir if one exists; without a playable heir, the game may end.', '自己入画决议')


def _register_world_layout(layout, groups):
    # New text stays adjacent to its event/phase instead of silently landing at EOF.
    sections = {}
    for section, key in groups:
        sections.setdefault(section, []).append(key)
    internal = sections.pop('内部累计修正：二进制分量；数值由名录汇总，不手改')
    layout.insert(-1, ('30｜画中世界：入画、人物卷与累计修正', [(section, ' '.join(keys)) for section, keys in sections.items()]))
    layout.insert(-1, ('98｜画中世界内部累计分量；事件正文不在此处', [('每项奖励24个分量，共用显示名称；通常只需编辑阶段30和31', ' '.join(internal))]))


def _patch_book_integration(write, mod):
    core = mod / 'common/scripted_effects/yongle_effects.txt'
    text = core.read_text(encoding='utf-8-sig')
    marker = '    # The GUI reads this saved artifact reference; refreshed whenever opened.'
    assert marker in text
    text = PatchContext(str(core.relative_to(mod)), 'world_build.patch').replace(text, marker, '    scope:yongle_current ?= { yongle_world_prepare_book_effect = yes }\n' + marker, expected=1)
    write(str(core.relative_to(mod)), text, True)
    forms = mod / 'common/scripted_effects/yongle_form_effects.txt'
    text = PatchContext(str(forms.relative_to(mod)), 'world_build.patch').replace(forms.read_text(encoding='utf-8-sig'), '            yongle_catalogue_copy_effect = yes', '            yongle_catalogue_copy_effect = yes\n            yongle_world_copy_book_effect = yes', expected=3)
    assert text.count('yongle_world_copy_book_effect = yes') == 3
    write(str(forms.relative_to(mod)), text, True)
    decisions = mod / 'common/decisions/yongle_decisions.txt'
    text = PatchContext(str(decisions.relative_to(mod)), 'world_build.patch').replace(decisions.read_text(encoding='utf-8-sig'), 'trigger_event = yongle_catalogue.0001', 'trigger_event = yongle_world.0001', expected=1)
    write(str(decisions.relative_to(mod)), text, True)
    catalogue = mod / 'events/yongle_catalogue_events.txt'
    text = catalogue.read_text(encoding='utf-8-sig')
    # Only the first (book-volume) menu gets an additional route to the cover.
    at = text.index('    option = { name = yongle_close }')
    text = text[:at] + '    option = { name = yongle_world_back_cover trigger_event = yongle_world.0001 }\n' + text[at:]
    write(str(catalogue.relative_to(mod)), text, True)


def _write_world_events(write, loc):

    _register_event_text(loc)
    events = _render_cover_and_menus(loc)
    events += _render_summary_and_intake(loc)
    events += _render_people_profiles(write, loc)
    warning = '        custom_tooltip = yongle_world_death_warning'
    assert events.count(warning) == 1
    events = PatchContext('events/yongle_world_events.txt', 'world_build.patch').replace(events, warning, warning + '\n        show_as_tooltip = {\n' + PRISONER_DREAD_EFFECT + '\n        }', expected=1)
    write('events/yongle_world_events.txt', events, True)


def _register_event_text(loc):
    loc('yongle_world_cover_title', '永乐大典', 'Yongle Encyclopedia', '开卷事件 yongle_world.0001')
    loc('yongle_world_cover_desc', '书分两卷。人物留影，宝物存真。', 'Two volumes lie open: lives preserved in paint, artifacts recorded in ink.', '开卷事件 yongle_world.0001')
    loc('yongle_world_read_people', '阅人物卷。', 'Read the volume of lives.', '开卷事件 yongle_world.0001')
    loc('yongle_world_read_artifacts', '阅宝物卷。', 'Read the volume of artifacts.', '开卷事件 yongle_world.0001')
    loc('yongle_world_close', '合上典籍。', 'Close the book.', '开卷事件 yongle_world.0001')
    loc('yongle_world_back_cover', '返回开卷。', 'Return to the cover.', '开卷事件 yongle_world.0001')
    loc('yongle_world_back_people', '返回人物卷。', 'Return to the volume of lives.', '人物卷菜单 yongle_world.0002')
    loc('yongle_world_people_title', '永乐大典 · 人物卷', 'The Volume of Lives', '人物卷菜单 yongle_world.0002')
    loc('yongle_world_people_desc', r"画中已有[yongle_world_book.MakeScope.Var('yongle_world_people_count').GetValue|0]人。\n\n[yongle_world_book.Custom('yongle_world_book_status')]", r"[yongle_world_book.MakeScope.Var('yongle_world_people_count').GetValue|0] people dwell in the painting.\n\n[yongle_world_book.Custom('yongle_world_book_status')]", '人物卷菜单 yongle_world.0002')
    loc('yongle_world_view_rewards', '查看画中世界修正。', 'Read the painted-world effects.', '人物卷菜单 yongle_world.0002')
    loc('yongle_world_effects_title', '画中世界 · 修正', 'Painted World: Effects', '累计修正事件 yongle_world.0003')
    loc('yongle_world_precision_note', '#weak （部分数值因为原版取整显示0，实际正常生效。）#!', '#weak (Some values display as 0 due to vanilla rounding; their effects still apply.)#!', '累计修正事件 yongle_world.0003')
    loc('yongle_world_effects_desc', r"[yongle_world_book.Custom('yongle_world_book_status')]\n\n$yongle_world_precision_note$", r"[yongle_world_book.Custom('yongle_world_book_status')]\n\n$yongle_world_precision_note$", '累计修正事件 yongle_world.0003')
    loc('yongle_world_people_detail_desc', '', '', '人物卷名录')
    loc('yongle_world_status_resting', '画中人尚在书中。修正随大典的装备状态生效。', 'The painted people remain in the book. Effects follow the book’s equipment requirements.', '画中军状态')
    loc('yongle_world_status_active', '画中军已出画。', 'The painted host is outside the book.', '画中军状态')
    loc('yongle_world_status_cooldown', "画中军正在休整。可于[GetCurrentDateWithDiff( GetVarTimeRemaining( ROOT.Artifact.MakeScope, 'yongle_world_cooldown_due') )]再次召集。累计修正已恢复。", "The host is resting until [GetCurrentDateWithDiff( GetVarTimeRemaining( ROOT.Artifact.MakeScope, 'yongle_world_cooldown_due') )]. Passive effects have resumed.", '画中军状态')
    loc('yongle_world_intake_title', '永乐大典 · 入画', 'Enter the Painting', '入画分类事件 yongle_world.0010')
    loc('yongle_world_intake_desc', '为[yongle_world_subject.GetTitledFirstName]选定一卷。', 'Choose a volume for [yongle_world_subject.GetTitledFirstName].', '入画分类事件 yongle_world.0010')
    loc('yongle_world_cancel', '暂且作罢。', 'Leave it for now.', '入画分类事件 yongle_world.0010')
    loc('yongle_world_confirm_title', '画中留名', 'A Name Within the Painting', '最终确认事件 yongle_world.0011')
    loc('yongle_world_confirm_desc', r"[yongle_world_subject.GetTitledFirstName]将归入[yongle_world_subject.Custom('yongle_world_pending_category')]。\n\n入画后，此人将离开现世。每人增加一名画中军；合资格者在入画时抽取奖励。", r"[yongle_world_subject.GetTitledFirstName] will enter [yongle_world_subject.Custom('yongle_world_pending_category')].\n\nEntry ends this character’s life. Each person contributes one soldier; eligible people draw their rewards on entry.", '最终确认事件 yongle_world.0011')
    loc('yongle_world_confirm', '收入画中。', 'Take into the painting.', '最终确认事件 yongle_world.0011')
    loc('yongle_world_death_warning', '[yongle_world_subject.GetTitledFirstName]进入画中世界。', '[yongle_world_subject.GetTitledFirstName] enters the painted world.', '最终确认事件 yongle_world.0011')
    loc('yongle_world_family_warning', '此人的在世近亲对你的好感降低15，在十年内逐渐恢复。', 'This person’s living close relatives lose 15 opinion of you, gradually recovering over ten years.', '最终确认事件 yongle_world.0011')
    loc('yongle_world_entered_title', '永乐大典 · 入画', 'A Life Entered in the Encyclopedia', '入画右侧通知')
    loc('yongle_world_entered_desc', r"[yongle_world_subject.GetTitledFirstName]归入[yongle_world_subject.Custom('yongle_world_category_label')]。\n[yongle_world_subject.Custom('yongle_world_feed_rewards')]", r"[yongle_world_subject.GetTitledFirstName] entered [yongle_world_subject.Custom('yongle_world_category_label')].\n[yongle_world_subject.Custom('yongle_world_feed_rewards')]", '入画右侧通知')


def _render_cover_and_menus(loc):
    events = '''namespace = yongle_world
yongle_world.0001 = {
    type = character_event
    title = yongle_world_cover_title
    desc = yongle_world_cover_desc
    theme = learning
    left_portrait = root
    trigger = { is_alive = yes yongle_world_has_book_trigger = yes }
    immediate = {
        yongle_find_or_create_effect = yes
        scope:yongle_current = { save_scope_as = yongle_world_book yongle_world_refresh_reader_effect = yes }
    }
    option = { name = yongle_catalogue_modifiers trigger_event = yongle.0001 }
    option = { name = yongle_world_read_people trigger_event = yongle_world.0002 }
    option = { name = yongle_world_read_artifacts trigger_event = yongle_catalogue.0001 }
    option = { name = yongle_maa_records trigger_event = yongle_maa.0010 }
    option = { name = yongle_world_close }
}
'''
    page_ids = tuple(PEOPLE_PAGES)
    loc('yongle_world_next_page', '下一页。', 'Next page.', '人物卷分页')
    loc('yongle_world_previous_page', '上一页。', 'Previous page.', '人物卷分页')
    for page, (page_id, cats) in enumerate(PEOPLE_PAGES.items()):
        events += f'''yongle_world.{page_id:04d} = {{
    type = character_event
    title = yongle_world_people_title
    desc = yongle_world_people_desc
    theme = learning
    left_portrait = root
    trigger = {{ is_alive = yes yongle_world_has_book_trigger = yes }}
    immediate = {{ yongle_find_or_create_effect = yes scope:yongle_current = {{ save_scope_as = yongle_world_book yongle_world_refresh_reader_effect = yes }} }}
    option = {{ name = yongle_world_view_rewards trigger_event = yongle_world.0003 }}
'''
        for cat in cats:
            n = 20 + CATEGORIES.index(cat)
            loc('yongle_world_open_' + cat, NAMES[cat] + "：[yongle_world_book.MakeScope.Var('yongle_world_count_" + cat + "').GetValue|0]人。", EN_NAMES[cat] + ": [yongle_world_book.MakeScope.Var('yongle_world_count_" + cat + "').GetValue|0].", '人物卷菜单 yongle_world.0002')
            events += f'    option = {{ name = yongle_world_open_{cat} trigger = {{ scope:yongle_world_book = {{ var:yongle_world_count_{cat} > 0 }} }} trigger_event = yongle_world.{n:04d} }}\n'
        if page > 0:
            events += f'    option = {{ name = yongle_world_previous_page trigger_event = yongle_world.{page_ids[page-1]:04d} }}\n'
        if page < len(page_ids) - 1:
            events += f'    option = {{ name = yongle_world_next_page trigger_event = yongle_world.{page_ids[page+1]:04d} }}\n'
        events += '    option = { name = yongle_world_back_cover trigger_event = yongle_world.0001 }\n}\n'
    return events


def _render_summary_and_intake(loc):
    events = '''yongle_world.0003 = {
    type = character_event
    title = yongle_world_effects_title
    desc = yongle_world_effects_desc
    theme = learning
    left_portrait = root
    trigger = { is_alive = yes yongle_world_has_book_trigger = yes }
    immediate = { yongle_find_or_create_effect = yes scope:yongle_current = { save_scope_as = yongle_world_book yongle_world_refresh_reader_effect = yes } yongle_world_prepare_total_display_effect = yes }
    widget = { gui = "yongle_world_effects_view" container = "custom_widgets_container" }
    option = { name = yongle_world_back_people trigger_event = yongle_world.0002 }
}
yongle_world.0010 = {
    type = character_event
    title = yongle_world_intake_title
    desc = yongle_world_intake_desc
    theme = learning
    left_portrait = root
    right_portrait = { trigger = { NOT = { scope:yongle_world_subject = root } } character = scope:yongle_world_subject }
    trigger = { yongle_world_capture_valid_trigger = yes }
'''
    for cat in sorted(CATEGORIES, key=lambda category: category == 'ordinary'):
        n = CATEGORY_IDS[cat]
        if cat == 'ordinary':
            condition = 'always = yes'
            chinese, english = '归入众生。', 'Enter Mortals.'
        else:
            condition = f'scope:yongle_world_subject = {{ yongle_world_{cat}_tier >= 1 }}'
            chinese = f"归入{NAMES[cat]}。"
            english = f"Enter {EN_NAMES[cat]}."
        loc('yongle_world_choose_' + cat, chinese, english, '入画分类事件 yongle_world.0010')
        events += f'''    option = {{
        name = yongle_world_choose_{cat}
        trigger = {{ {condition} }}
        hidden_effect = {{
            save_scope_value_as = {{ name = yongle_world_category value = {n} }}
            scope:yongle_world_subject = {{ set_variable = {{ name = yongle_world_pending_category value = {n} }} }}
            trigger_event = yongle_world.0011
        }}
    }}
'''
    events += '''    option = { name = yongle_world_cancel }
}
yongle_world.0011 = {
    type = character_event
    # Restore the persisted choice when opening or reloading this event.
    immediate = {
        scope:yongle_world_subject ?= {
            if = {
                limit = { has_variable = yongle_world_pending_category }
                save_scope_value_as = { name = yongle_world_category value = var:yongle_world_pending_category }
            }
        }
    }
    title = yongle_world_confirm_title
    desc = yongle_world_confirm_desc
    theme = learning
    left_portrait = root
    right_portrait = { trigger = { NOT = { scope:yongle_world_subject = root } } character = scope:yongle_world_subject }
    option = {
        name = yongle_world_confirm
        trigger = { yongle_world_capture_valid_trigger = yes yongle_world_selected_category_valid_trigger = yes }
        show_as_unavailable = { always = yes }
        custom_tooltip = yongle_world_death_warning
        if = { limit = { scope:yongle_world_subject = root } custom_tooltip = yongle_world_self_warning }
        else = { custom_tooltip = yongle_world_family_warning }
        # Dispatch only; do not preview mutation-dependent settlement here.
        hidden_effect = { trigger_event = yongle_world.0012 }
    }
    option = { name = yongle_world_cancel }
}
yongle_world.0012 = {
    type = character_event
    hidden = yes
    trigger = { yongle_world_capture_valid_trigger = yes }
    immediate = {
        scope:yongle_world_subject ?= {
            if = {
                limit = { has_variable = yongle_world_pending_category }
                save_scope_value_as = { name = yongle_world_category value = var:yongle_world_pending_category }
            }
        }
        # Revalidate in the authoritative settlement effect, including custody,
        # category eligibility and the already-recorded guard against duplicates.
        yongle_world_record_person_effect = yes
    }
}
'''
    return events


def _render_people_profiles(write, loc):
    events = ''
    loc('yongle_world_empty', '此卷尚无人入画。', 'No lives have entered this volume.', '人物卷名录')
    loc('yongle_world_person_info', r"[Character.GetCulture.GetName] · [Character.GetFaith.GetName]\n入画：[Character.GetDeathDate.GetString]", r"[Character.GetCulture.GetName] · [Character.GetFaith.GetName]\nEntered: [Character.GetDeathDate.GetString]", '人物卷名录')
    loc('yongle_world_person_rewards_info', "[Character.MakeScope.ScriptValue('yongle_world_tier_recorded')|0]档，馈赠[Character.MakeScope.ScriptValue('yongle_world_reward_count_recorded')|0]项。", "Tier [Character.MakeScope.ScriptValue('yongle_world_tier_recorded')|0], [Character.MakeScope.ScriptValue('yongle_world_reward_count_recorded')|0] rewards.", '人物卷名录')
    loc('yongle_world_person_contribution', '此人提供的修正：', 'Effects contributed by this person:', '人物卷名录')
    loc('yongle_world_person_record_missing', '此人的个人修正明细未保存。', 'This person’s individual effect record was not saved.', '人物卷名录')
    page_for_category = {cat: page for page, categories in PEOPLE_PAGES.items() for cat in categories}
    for cat, category_id in CATEGORY_IDS.items():
        n = 19 + category_id
        loc('yongle_world_volume_' + cat, '人物卷 · ' + NAMES[cat], 'Lives: ' + EN_NAMES[cat], '人物卷名录')
        events += f'''yongle_world.{n:04d} = {{
    type = character_event
    title = yongle_world_volume_{cat}
    desc = yongle_world_people_detail_desc
    theme = learning
    left_portrait = root
    trigger = {{ is_alive = yes yongle_world_has_book_trigger = yes }}
    immediate = {{ yongle_find_or_create_effect = yes scope:yongle_current = {{ save_scope_as = yongle_world_book yongle_world_refresh_reader_effect = yes }} }}
    widget = {{ gui = "yongle_world_people_{cat}_view" container = "custom_widgets_container" }}
    option = {{ name = yongle_world_back_people trigger_event = yongle_world.{page_for_category[cat]:04d} }}
}}
'''
        _write_people_widget(write, cat, loc)
    return events


def _write_effects_widget(write, loc):
    summary = '''vbox = {
    name = "yongle_world_effects_view"
    datacontext = "[EventWindowWidget.GetScope.GetRootScope.Char.MakeScope.Var('yongle_display_book').Artifact]"
    layoutpolicy_horizontal = expanding
    scrollbox = { size = { 460 330 } layoutpolicy_horizontal = expanding blockoverride "scrollbox_content" { vbox = { layoutpolicy_horizontal = expanding margin = { 8 5 } spacing = 8
'''
    # A nonempty localization key with an empty value overrides the native
    # fallback MODIFIER_DEFINITION_BASE_VALUE. Empty argument invokes it.
    loc('yongle_world_native_no_base_detail', '', '', '原版修正渲染行')
    loc('yongle_world_native_effect_line', r"$EFFECT_LIST_BULLET$[CString.GetString]", r"$EFFECT_LIST_BULLET$[CString.GetString]", '原版修正渲染行')
    for cat, rewards in POOLS.items():
        summary += f'        text_single = {{ visible = "[GreaterThan_CFixedPoint(Artifact.MakeScope.Var(\'yongle_world_draws_{cat}\').GetValue, \'(CFixedPoint)0\')]" text = "yongle_world_cat_{cat}" layoutpolicy_horizontal = expanding align = left }}\n'
        for i, reward in enumerate(rewards):
            key = f'yongle_world_total_{cat}_{i}_line'
            unit = '' if reward.points else '%'
            sign = '−' if reward.sign < 0 else '+'
            expr = f"[Artifact.MakeScope.ScriptValue('yongle_world_total_{cat}_{i}_display')|2]"
            loc(key, *reward_line(cat, reward, expr), '累计修正明细')
            summary += _native_effect_widget(f'{cat}_{i}', f"Artifact.MakeScope.Var('yongle_world_score_{cat}_{i}').GetValue", 420)
    summary += '    } } }\n}\n'
    write('gui/event_window_widgets/yongle_world_effects_view.gui', summary, True)


def _write_people_widget(write, cat, loc):
    model = f"EventWindowWidget.GetScope.GetRootScope.Char.MakeScope.Var('yongle_display_book').Artifact.MakeScope.GetList('yongle_world_people_{cat}_sorted')"
    widget = f'''vbox = {{
    name = "yongle_world_people_{cat}_view"
    layoutpolicy_horizontal = expanding
    text_multi = {{ visible = "[Not(DataModelHasItems({model}))]" text = "yongle_world_empty" max_width = 440 autoresize = yes }}
    scrollbox = {{
        size = {{ 460 330 }}
        layoutpolicy_horizontal = expanding
        blockoverride "scrollbox_content" {{
            vbox = {{
                layoutpolicy_horizontal = expanding
                margin = {{ 8 5 }}
                datamodel = "[{model}]"
                spacing = 15
                item = {{
                    hbox = {{
                        layoutpolicy_horizontal = expanding
                        datacontext = "[Scope.Char]"
                        spacing = 12
                        portrait_head_small = {{ size = {{ 70 90 }} }}
                        vbox = {{
                            layoutpolicy_horizontal = expanding
                            text_single = {{ text = "[Character.GetName]" max_width = 330 align = left }}
'''
    if cat in POOLS:
        widget += '''                            text_multi = { visible = "[EqualTo_CFixedPoint(Character.MakeScope.ScriptValue('yongle_world_category_recorded'), '(CFixedPoint)0')]" text = "yongle_world_person_record_missing" max_width = 330 autoresize = yes align = left }
'''
        for i, reward in enumerate(POOLS[cat]):
            key = f'yongle_world_person_{cat}_{i}_line'
            unit = '' if reward.points else '%'
            sign = '−' if reward.sign < 0 else '+'
            expr = f"[Character.MakeScope.ScriptValue('yongle_world_person_{cat}_{i}_display')|2]"
            loc(key, *reward_line(cat, reward, expr), '人物贡献明细')
            widget += _native_effect_widget(f'{cat}_{i}', f"Character.MakeScope.ScriptValue('yongle_world_reward_{cat}_{i}_recorded')", 330)
    widget += '                        }\n                    }\n                }\n            }\n        }\n    }\n}\n'
    write(f'gui/event_window_widgets/yongle_world_people_{cat}_view.gui', widget, True)


def _write_custom_loc(write, loc):
    # The actual draw can yield only these six exact integer amounts. Native
    # static-modifier descriptions let notifications use the same labels,
    # icons, colours and precision as the reader, without manually formatting.
    notification_modifiers = ''
    text = '''yongle_world_book_status = {
    type = artifact
    text = { trigger = { has_variable = yongle_world_host_active } localization_key = yongle_world_status_active }
    text = { trigger = { yongle_world_cooldown_remaining > 0 } localization_key = yongle_world_status_cooldown }
    text = { localization_key = yongle_world_status_resting }
}
'''
    for custom, variable in (('yongle_world_category_label', 'yongle_world_category'), ('yongle_world_pending_category', 'yongle_world_pending_category')):
        text += f'{custom} = {{\n type = character\n'
        for cat, n in REWARD_CATEGORY_IDS.items():
            text += f' text = {{ trigger = {{ var:{variable} = {n} }} localization_key = yongle_world_cat_{cat} }}\n'
        text += ' text = { localization_key = yongle_world_cat_ordinary }\n}\n'
    loc('yongle_world_empty_line', '', '', '入画通知的条件奖励行')
    loc('yongle_world_feed_ordinary', '留名入卷，增加一名画中军。', 'A name preserved, and one soldier added to the host.', '入画通知的条件奖励行')
    text += 'yongle_world_feed_rewards = {\n type = character\n'
    for cat, n in REWARD_CATEGORY_IDS.items():
        text += f' text = {{ trigger = {{ yongle_world_category_recorded = {n} }} localization_key = yongle_world_feed_{cat} }}\n'
    text += ' text = { localization_key = yongle_world_feed_ordinary }\n}\n'
    for cat, rewards in POOLS.items():
        summary = []
        for i, reward in enumerate(rewards):
            key = f'yongle_world_feed_{cat}_{i}_line'
            custom = f'yongle_world_feed_{cat}_{i}'
            native_alias = f"[ROOT.Char.Custom('{custom}')]"
            loc(key, native_alias, native_alias, '入画通知的条件奖励行')
            text += f'{custom} = {{\n    type = character\n'
            for units in notification_reward_units(reward):
                modifier = f'yongle_world_notification_{cat}_{i}_{units}'
                amount = Decimal('0.02' if reward.points else '0.0002') * units * reward.sign
                notification_modifiers += f'{modifier} = {{ {reward.field} = {amount:f} }}\n'
                loc(modifier, '画中世界 · ' + reward.zh, 'Painted World: ' + reward.en, '内部通知渲染模板：不施加给人物或宝物')
                native_key = f'{key}_{units}'
                native = f"[GetModifier('{modifier}').GetDescWithBulletPointEffects]" + r'\n'
                loc(native_key, native, native, '入画通知的条件奖励行')
                text += f'    text = {{ trigger = {{ yongle_world_reward_{cat}_{i}_recorded = {units} }} localization_key = {native_key} }}\n'
            text += '    text = { localization_key = yongle_world_empty_line }\n}\n'
            # Notification strings need a separator when concatenated. Each GUI
            # reward already occupies its own widget, so omit that trailing line.
            person_custom = f'yongle_world_person_effect_{cat}_{i}'
            text += f'{person_custom} = {{\n    type = character\n'
            for units in notification_reward_units(reward):
                person_key = f'{person_custom}_{units}'
                native = f"[GetModifier('yongle_world_notification_{cat}_{i}_{units}').GetDescWithBulletPointEffects]"
                loc(person_key, native, native, '人物贡献明细')
                text += f'    text = {{ trigger = {{ yongle_world_reward_{cat}_{i}_recorded = {units} }} localization_key = {person_key} }}\n'
            text += '    text = { localization_key = yongle_world_empty_line }\n}\n'
            summary.append(f"[ROOT.Char.Custom('{custom}')]")
        loc('yongle_world_feed_' + cat, ''.join(summary), ''.join(summary), '入画通知的条件奖励行')
    write('common/modifiers/yongle_world_notification_modifiers.txt', notification_modifiers, True)
    write('common/customizable_localization/yongle_world_loc.txt', text, True)


def _native_effect_widget(slot, multiplier, width):
    # Reuse exact-value native templates used by the single-value notification
    # interface. Do not call GetEffectsDesc: its result embeds a base-value row.
    return f'''text_multi = {{
        layoutpolicy_horizontal = expanding
        visible = "[GreaterThan_CFixedPoint({multiplier}, '(CFixedPoint)0')]"
        max_width = {width}
        autoresize = yes
        align = left
        text = "[Character.Custom('yongle_world_person_effect_{slot}')]"
    }}
'''
