"""Scholar-mediated, transactional artifact recording for Yongle Encyclopedia."""
from script_patch import PatchContext


def write_research_module(write, zh, en, allowed):
    _register_base_research_text(zh, en)
    write('common/scripted_triggers/yongle_research_triggers.txt', _render_research_triggers(allowed), True)
    effects = _render_research_effects(allowed)
    write('common/scripted_effects/yongle_research_effects.txt', effects, True)
    _write_research_support(write)
    events = _render_research_events()
    write('events/yongle_research_events.txt', events, True)
    _register_compilation_text(zh, en)
    from search_optimization import optimize_search
    effects, events, search = optimize_search(write, effects, events, zh, en)
    from ux_updates import update_ux
    effects, events, search = update_ux(write, effects, events, search, zh, en)
    from helper_escalation import write_helper_escalation
    write_helper_escalation(write, effects, events, zh, en)


def _render_research_triggers(allowed):
    triggers = '''
# Character scope. Intentionally does NOT require land, rank, or can_equip.
yongle_scholar_qualified_trigger = {
    is_alive = yes
    is_adult = yes
    is_imprisoned = no
    NOT = { has_trait = incapable }
    OR = {
        can_benefit_from_artifact = scope:yongle_food
        # Original Papal tiara requires a title; scholarship only needs its faith.
        AND = {
            scope:yongle_food = { has_variable = pope_hat }
            faith = faith:catholic
        }
        # Original Reichskrone requires HRE/Roman rulership or subordination.
        # Recording instead accepts its Christian Germanic or Byzantine tradition.
        AND = {
            scope:yongle_food = { has_variable = reichskrone }
            christian_artifact_access_trigger = yes
            culture = {
                OR = {
                    has_cultural_pillar = heritage_central_germanic
                    has_cultural_pillar = heritage_byzantine
                }
            }
        }
    }
}

# Root is the requesting character. Rechecked at payment time, not just selection.
yongle_can_finish_research_trigger = {
    exists = scope:yongle_scholar
    exists = scope:yongle_food
    gold >= yongle_helper_fee
    any_character_artifact = { has_variable = yongle_is_encyclopedia }
    any_character_artifact = {
        this = scope:yongle_food
        is_equipped = no
        NOT = { has_variable = yongle_is_encyclopedia }
    }
    scope:yongle_scholar = {
        yongle_scholar_qualified_trigger = yes
        OR = {
            court_owner = scope:yongle_owner
            any_liege_or_above = { this = scope:yongle_owner }
            court_owner ?= {
                any_liege_or_above = { this = scope:yongle_owner }
            }
        }
    }
}
'''
    triggers = PatchContext('common/scripted_triggers/yongle_research_triggers.txt', 'research.patch').replace(triggers, '    gold >= yongle_helper_fee', '    yongle_job_valid_trigger = yes\n    gold >= yongle_helper_fee', expected=1)
    triggers = PatchContext('common/scripted_triggers/yongle_research_triggers.txt', 'research.patch').replace(PatchContext('common/scripted_triggers/yongle_research_triggers.txt', 'research.patch').replace(triggers, 'yongle_can_finish_research_trigger = {', 'yongle_helper_still_valid_trigger = {', expected=1), '    gold >= yongle_helper_fee\n', '', expected=1)
    triggers += '''
yongle_can_finish_research_trigger = {
    gold >= yongle_helper_fee
    yongle_helper_still_valid_trigger = yes
}
'''
    triggers += '''
# Entry gates shared by both the decision and destruction interaction.
yongle_ready_trigger = {
    trigger_if = {
        limit = { has_variable = yongle_compile_due }
        custom_description = {
            text = yongle_compile_date_tt
            NOT = { has_character_flag = yongle_research_busy }
        }
    }
    trigger_else_if = {
        limit = { has_variable = yongle_research_due }
        custom_description = {
            text = yongle_research_date_tt
            NOT = { has_character_flag = yongle_research_busy }
        }
    }
    trigger_else = {
        custom_description = {
            text = yongle_not_busy_tt
            NOT = { has_character_flag = yongle_research_busy }
        }
    }
    trigger_if = {
        limit = { has_variable = yongle_cooldown_due }
        custom_description = {
            text = yongle_cooldown_date_tt
            NOT = { has_character_flag = yongle_record_cooldown }
        }
    }
    trigger_else = {
        custom_description = {
            text = yongle_not_cooling_tt
            NOT = { has_character_flag = yongle_record_cooldown }
        }
    }
}
yongle_job_valid_trigger = {
    is_alive = yes
    NOT = { yongle_is_archive_keeper_trigger = yes }
    exists = scope:yongle_food
    exists = var:yongle_pending_food
    var:yongle_pending_food = scope:yongle_food
    has_character_flag = yongle_research_busy
    any_character_artifact = { has_variable = yongle_is_encyclopedia }
    any_character_artifact = {
        this = scope:yongle_food
        is_equipped = no
        NOT = { has_variable = yongle_is_encyclopedia }
    }
}
'''
    triggers = PatchContext('common/scripted_triggers/yongle_research_triggers.txt', 'research.patch').replace(triggers, '        this = scope:yongle_food\n        is_equipped = no', '        this = scope:yongle_food\n' + allowed, expected=2)
    return triggers


def _render_research_effects(allowed):
    # Keep the existing family/religion hint scopes.
    hints = '''    scope:yongle_food = {
        if = {
            limit = { exists = var:banner_house }
            var:banner_house = { save_scope_as = yongle_required_house }
        }
        if = {
            limit = { exists = var:banner_dynasty }
            var:banner_dynasty = { save_scope_as = yongle_required_dynasty }
        }
        if = {
            limit = { exists = var:relic_religion }
            var:relic_religion = { save_scope_as = yongle_required_religion }
        }
        if = {
            limit = { exists = var:pam_saint_relic_saint }
            var:pam_saint_relic_saint.religion = { save_scope_as = yongle_required_religion }
        }
    }
'''
    effects = '''
yongle_begin_research_effect = {
    if = {
        limit = { yongle_ready_trigger = yes }
        save_scope_as = yongle_owner
        set_variable = { name = yongle_pending_food value = scope:yongle_food }
        add_character_flag = { flag = yongle_research_busy days = 30 }
''' + hints + '''
        trigger_event = yongle_research.0010
    }
}
yongle_clear_research_effect = {
    if = {
        limit = {
            OR = {
                NOT = { exists = var:yongle_pending_food }
                AND = {
                    exists = scope:yongle_food
                    exists = var:yongle_pending_food
                    var:yongle_pending_food = scope:yongle_food
                }
            }
        }
        var:yongle_job_compiler ?= {
            if = {
                limit = { is_alive = yes NOT = { yongle_is_archive_keeper_trigger = yes } }
                remove_character_modifier = yongle_scholarly_exhaustion
            }
        }
        remove_variable = yongle_job_compiler
        remove_variable = yongle_pending_food
        remove_character_flag = yongle_research_busy
        remove_character_flag = yongle_self_record
        remove_character_flag = yongle_self_failed
        remove_variable = yongle_compile_due
        remove_variable = yongle_research_due
    }
}
yongle_abandon_research_effect = {
    if = {
        limit = {
            exists = scope:yongle_food
            exists = var:yongle_pending_food
            var:yongle_pending_food = scope:yongle_food
        }
        add_character_flag = { flag = yongle_record_cooldown days = 30 }
        set_variable = { name = yongle_cooldown_due value = yes days = 30 }
        yongle_clear_research_effect = yes
    }
}
yongle_cancel_research_effect = {
    if = {
        limit = { has_character_flag = yongle_self_failed }
        yongle_abandon_research_effect = yes
    }
    else = { yongle_clear_research_effect = yes }
}
yongle_find_scholars_effect = {
    clear_saved_scope = yongle_scholar
    every_in_list = { list = yongle_local_choices remove_from_list = yongle_local_choices }
    every_in_list = { list = yongle_remote_choices remove_from_list = yongle_remote_choices }
    every_courtier_or_guest = {
        limit = { yongle_scholar_qualified_trigger = yes }
        add_to_list = yongle_local_choices
    }
    every_vassal_or_below = {
        if = {
            limit = { yongle_scholar_qualified_trigger = yes }
            add_to_list = yongle_remote_choices
        }
        every_courtier_or_guest = {
            limit = { yongle_scholar_qualified_trigger = yes }
            add_to_list = yongle_remote_choices
        }
    }
    if = {
        limit = {
            OR = {
                any_in_list = { list = yongle_local_choices always = yes }
                any_in_list = { list = yongle_remote_choices always = yes }
            }
        }
        trigger_event = yongle_research.0020
    }
    else = { trigger_event = yongle_research.0003 }
}
'''
    effects += _render_compilation_schedule()
    effects += '\nyongle_finish_record_effect = {\n'
    effects += '''    yongle_clear_research_effect = yes
    yongle_devour_effect = yes
}
yongle_pay_and_record_effect = {
    if = {
        limit = { yongle_can_finish_research_trigger = yes }
        pay_short_term_gold = { target = scope:yongle_scholar gold = yongle_helper_fee }
        remove_character_flag = yongle_research_busy
        add_character_flag = { flag = yongle_research_busy days = 30 }
        scope:yongle_scholar = {
            duel = {
                skill = learning
                value = yongle_helper_difficulty
                50 = {
                    desc = yongle_research_success_chance
                    compare_modifier = { value = scope:duel_value multiplier = 3 }
                    custom_tooltip = yongle_helper_burden_tt
                    scope:yongle_owner = { trigger_event = yongle_research.0031 }
                }
                50 = {
                    desc = yongle_research_failure_chance
                    compare_modifier = { value = scope:duel_value multiplier = -3 }
                    scope:yongle_owner = { trigger_event = yongle_research.0032 }
                }
            }
        }
    }
}
yongle_complete_helper_effect = {
    if = {
        limit = { yongle_helper_still_valid_trigger = yes }
        yongle_start_compilation_effect = yes
    }
}
'''
    effects = PatchContext('common/scripted_effects/yongle_research_effects.txt', 'research.patch').replace(effects, 'limit = { yongle_ready_trigger = yes }', 'limit = { yongle_ready_trigger = yes any_character_artifact = { this = scope:yongle_food ' + allowed + ' } }', expected=1)
    return effects


def _render_compilation_schedule():
    effects = '\nyongle_start_compilation_effect = {\n'
    effects += '''    remove_variable = yongle_research_due
    remove_character_flag = yongle_research_busy
    if = {
        limit = { has_character_flag = yongle_self_record }
        save_scope_as = yongle_compiler
    }
    else = { scope:yongle_scholar = { save_scope_as = yongle_compiler } }
    set_variable = { name = yongle_job_compiler value = scope:yongle_compiler }
'''
    effects += '''    # Capture the actual compiler's skill once, at the start of work.
    save_scope_value_as = { name = yongle_compile_scheduled_days value = yongle_calculate_compilation_days }
    hidden_effect = {
        scope:yongle_compiler = {
            add_character_modifier = { modifier = yongle_scholarly_exhaustion days = yongle_compile_duration_days }
        }
    }
    add_character_flag = { flag = yongle_research_busy days = yongle_compile_busy_days }
    set_variable = { name = yongle_compile_due value = yes days = yongle_compile_duration_days }
    trigger_event = { id = yongle_research.0040 days = yongle_compile_duration_days }
}
'''
    return effects


def _write_research_support(write):
    write('common/on_action/yongle_research_lifecycle.txt', """
on_death = { on_actions = { yongle_research_owner_before_death } }
yongle_research_owner_before_death = {
    trigger = { NOT = { yongle_is_archive_keeper_trigger = yes } has_variable = yongle_job_compiler }
    effect = {
        var:yongle_job_compiler ?= {
            if = { limit = { is_alive = yes NOT = { yongle_is_archive_keeper_trigger = yes } } remove_character_modifier = yongle_scholarly_exhaustion }
        }
        remove_variable = yongle_job_compiler
    }
}
""", True)

    write('common/script_values/yongle_research_values.txt', '''
yongle_research_difficulty = {
    value = 10
    if = { limit = { scope:yongle_food = { rarity = masterwork } } add = 5 }
    else_if = { limit = { scope:yongle_food = { rarity = famed } } add = 10 }
    else_if = { limit = { scope:yongle_food = { rarity = illustrious } } add = 15 }
}
yongle_helper_difficulty = {
    value = yongle_research_difficulty
    subtract = 5
}

yongle_helper_fee = { value = 20 }

yongle_compile_base_days = {
    value = 7
    if = { limit = { scope:yongle_food = { rarity = illustrious } } value = 240 }
    else_if = { limit = { scope:yongle_food = { rarity = famed } } value = 120 }
    else_if = { limit = { scope:yongle_food = { rarity = masterwork } } value = 30 }
}
yongle_compile_remaining_percent = {
    value = 100
    if = {
        limit = { exists = scope:yongle_compiler }
        subtract = {
            value = scope:yongle_compiler.learning
            subtract = 10
            min = 0
            multiply = 3
            max = 50
        }
    }
}
yongle_calculate_compilation_days = {
    value = yongle_compile_base_days
    multiply = yongle_compile_remaining_percent
    divide = 100
    ceiling = yes
}
yongle_compile_duration_days = { value = scope:yongle_compile_scheduled_days }
yongle_compile_busy_days = { value = yongle_compile_duration_days add = 30 }
''', True)
    write('common/modifiers/yongle_research_modifiers.txt', '''
yongle_scholarly_exhaustion = {
    icon = stewardship_negative
    stewardship = -2
    stress_gain_mult = 0.20
}
''', True)


def _render_research_events():
    events = _render_interpreter_dialogues()
    events += _render_qualification_events()
    events += _render_candidate_pages()
    events += _render_interruption_events()
    # Use a hidden dispatcher so missing/equipped items release the lock instead
    # of silently dropping a delayed success/failure event at its trigger.
    for result in ('0011','0012'):
        events = PatchContext('events/yongle_research_events.txt', 'research.patch').replace(events, f'id = yongle_research.{result} days = 7', f'id = yongle_research.01{result[-2:]} days = 7', expected=1)
        events += f'''
yongle_research.01{result[-2:]} = {{
    hidden = yes
    type = character_event
    immediate = {{
        if = {{
            limit = {{ yongle_job_valid_trigger = yes }}
            trigger_event = yongle_research.{result}
        }}
        else = {{ trigger_event = yongle_research.0013 }}
    }}
}}
'''
    return events


def _render_interpreter_dialogues():
    events = '''
namespace = yongle_research
yongle_research.0001 = {
    type = character_event
    title = yongle_research_court_title
    desc = yongle_research_court_desc
    theme = learning
    left_portrait = root
    right_portrait = scope:yongle_scholar
    option = {
        name = yongle_research_pay
        trigger = { yongle_can_finish_research_trigger = yes }
        show_as_unavailable = { always = yes }
        yongle_pay_and_record_effect = yes
    }
    option = { name = yongle_research_cancel }
}

yongle_research.0002 = {
    type = letter_event
    opening = yongle_research_letter_opening
    desc = yongle_research_letter_desc
    sender = scope:yongle_scholar
    option = {
        name = yongle_research_pay
        trigger = { yongle_can_finish_research_trigger = yes }
        show_as_unavailable = { always = yes }
        yongle_pay_and_record_effect = yes
    }
    option = { name = yongle_research_cancel }
}

yongle_research.0003 = {
    type = character_event
    title = yongle_research_fail_title
    desc = {
        desc = yongle_research_fail_intro
        triggered_desc = {
            trigger = { exists = scope:yongle_required_house }
            desc = yongle_hint_house
        }
        triggered_desc = {
            trigger = { exists = scope:yongle_required_dynasty }
            desc = yongle_hint_dynasty
        }
        triggered_desc = {
            trigger = { exists = scope:yongle_required_religion }
            desc = yongle_hint_religion
        }
        triggered_desc = {
            trigger = { scope:yongle_food = { has_variable = pope_hat } }
            desc = yongle_hint_papal
        }
        triggered_desc = {
            trigger = { scope:yongle_food = { has_variable = reichskrone } }
            desc = yongle_hint_reichskrone
        }
        triggered_desc = {
            trigger = {
                scope:yongle_food = {
                    OR = {
                        has_variable = crown_of_justinian
                        has_artifact_modifier = nikephoros_crown_modifier
                    }
                }
            }
            desc = yongle_hint_byzantine
        }
        triggered_desc = {
            trigger = {
                scope:yongle_food = {
                    OR = { has_variable = babr_e_bayan has_variable = cup_jamshid }
                }
            }
            desc = yongle_hint_iranian
        }
        desc = yongle_research_fail_footer
    }
    theme = learning
    left_portrait = root
    # This unavailable option exposes the engine's full original benefit trigger
    # breakdown on hover, covering unrecognized/modded/language requirements.
    option = {
        name = yongle_research_requirements
        trigger = { can_benefit_from_artifact = scope:yongle_food }
        show_as_unavailable = { always = yes }
    }
    option = { name = yongle_research_find_someone }
}
'''
    events = PatchContext('events/yongle_research_events.txt', 'research.patch').replace(events, '''    type = letter_event
    opening = yongle_research_letter_opening
    desc = yongle_research_letter_desc
    sender = scope:yongle_scholar''', '''    type = character_event
    title = yongle_research_letter_opening
    desc = yongle_research_letter_desc
    theme = learning
    left_portrait = root
    right_portrait = scope:yongle_scholar''', expected=1)
    events = PatchContext('events/yongle_research_events.txt', 'research.patch').replace(events, 'option = { name = yongle_research_cancel }', 'option = { name = yongle_research_cancel yongle_cancel_research_effect = yes }', expected=2)
    events = PatchContext('events/yongle_research_events.txt', 'research.patch').replace(events, 'option = { name = yongle_research_find_someone }', 'option = { name = yongle_research_find_someone yongle_cancel_research_effect = yes }', expected=1)
    return events


def _render_qualification_events():
    events = '''
yongle_research.0031 = {
    type = character_event
    title = yongle_helper_success_title
    desc = yongle_helper_success_desc
    theme = learning
    left_portrait = root
    right_portrait = scope:yongle_scholar
    trigger = { yongle_helper_still_valid_trigger = yes }
    option = {
        name = yongle_compile_begin
        trigger = { yongle_helper_still_valid_trigger = yes }
        show_as_unavailable = { always = yes }
        yongle_complete_helper_effect = yes
    }
    option = { name = yongle_research_cancel yongle_cancel_research_effect = yes }
}
yongle_research.0032 = {
    type = character_event
    title = yongle_helper_failure_title
    desc = yongle_helper_failure_desc
    theme = learning
    left_portrait = root
    right_portrait = scope:yongle_scholar
    option = {
        name = yongle_helper_retry
        trigger = { yongle_helper_still_valid_trigger = yes }
        show_as_unavailable = { always = yes }
        trigger_event = yongle_research.0004
    }
    option = {
        name = yongle_helper_replace
        trigger = { yongle_job_valid_trigger = yes }
        yongle_find_scholars_effect = yes
    }
}
yongle_research.0004 = {
    type = character_event
    title = yongle_research_court_title
    desc = yongle_helper_retry_desc
    theme = learning
    left_portrait = root
    right_portrait = scope:yongle_scholar
    option = {
        name = yongle_research_pay
        trigger = { yongle_can_finish_research_trigger = yes }
        show_as_unavailable = { always = yes }
        yongle_pay_and_record_effect = yes
    }
    option = { name = yongle_research_cancel yongle_cancel_research_effect = yes }
}
yongle_research.0010 = {
    type = character_event
    title = yongle_research_start_title
    desc = yongle_research_start_desc
    theme = learning
    left_portrait = root
    option = {
        name = yongle_research_self
        trigger = { yongle_job_valid_trigger = yes }
        custom_tooltip = yongle_research_week_tt
        set_variable = { name = yongle_research_due value = yes days = 7 }
        duel = {
            skill = learning
            value = yongle_research_difficulty
            50 = {
                desc = yongle_research_success_chance
                compare_modifier = { value = scope:duel_value multiplier = 3 }
                custom_tooltip = yongle_self_burden_tt
                trigger_event = { id = yongle_research.0011 days = 7 }
            }
            50 = {
                desc = yongle_research_failure_chance
                compare_modifier = { value = scope:duel_value multiplier = -3 }
                trigger_event = { id = yongle_research.0012 days = 7 }
            }
        }
    }
    option = {
        name = yongle_research_seek_help
        trigger = { yongle_job_valid_trigger = yes }
        yongle_find_scholars_effect = yes
    }
    option = { name = yongle_research_cancel yongle_clear_research_effect = yes }
}
yongle_research.0011 = {
    type = character_event
    title = yongle_research_success_title
    desc = yongle_research_success_desc
    theme = learning
    left_portrait = root
    trigger = { yongle_job_valid_trigger = yes }
    option = {
        name = yongle_compile_begin
        trigger = { yongle_job_valid_trigger = yes }
        hidden_effect = { trigger_event = yongle_research.0014 }
    }
    option = { name = yongle_research_cancel yongle_clear_research_effect = yes }
}
# Execute only after confirmation; previews do not persist the self-record flag.
yongle_research.0014 = {
    hidden = yes
    type = character_event
    immediate = {
        if = {
            limit = { yongle_job_valid_trigger = yes }
            add_character_flag = yongle_self_record
            yongle_start_compilation_effect = yes
        }
        else = { yongle_cancel_research_effect = yes }
    }
}
yongle_research.0012 = {
    immediate = { add_character_flag = yongle_self_failed }
    type = character_event
    title = yongle_research_failure_title
    desc = yongle_research_failure_desc
    theme = learning
    left_portrait = root
    trigger = { yongle_job_valid_trigger = yes }
    option = {
        name = yongle_research_seek_help
        yongle_find_scholars_effect = yes
    }
    option = {
        name = yongle_research_abandon
        custom_tooltip = yongle_month_cooldown_tt
        yongle_abandon_research_effect = yes
    }
}
yongle_research.0020 = {
    type = character_event
    title = yongle_research_help_title
    desc = {
        triggered_desc = {
            trigger = { any_in_list = { list = yongle_local_choices always = yes } }
            desc = yongle_research_local_rumour
        }
        triggered_desc = {
            trigger = { any_in_list = { list = yongle_remote_choices always = yes } }
            desc = yongle_research_remote_rumour
        }
    }
    theme = learning
    left_portrait = root
    option = {
        name = yongle_research_visit_court
        trigger = { any_in_list = { list = yongle_local_choices always = yes } }
        trigger_event = yongle_research.0021
    }
    option = {
        name = yongle_research_write_abroad
        trigger = { any_in_list = { list = yongle_remote_choices always = yes } }
        trigger_event = yongle_research.0022
    }
    option = { name = yongle_research_abandon custom_tooltip = yongle_month_cooldown_tt yongle_abandon_research_effect = yes }
}
'''
    return events


def _render_interruption_events():
    # A delayed job can lose its source or book. Release only that job's lock.
    events = '''
yongle_research.0013 = {
    type = character_event
    title = yongle_research_interrupted_title
    desc = yongle_research_interrupted_desc
    theme = learning
    left_portrait = root
    immediate = { yongle_clear_research_effect = yes }
    option = { name = yongle_close }
}
yongle_research.0040 = {
    hidden = yes
    type = character_event
    immediate = {
        if = {
            limit = {
                yongle_job_valid_trigger = yes
                OR = {
                    has_character_flag = yongle_self_record
                    yongle_helper_still_valid_trigger = yes
                }
            }
            trigger_event = yongle_research.0041
        }
        else = { trigger_event = yongle_research.0013 }
    }
}
yongle_research.0041 = {
    type = character_event
    title = yongle_compile_done_title
    desc = yongle_compile_done_desc
    theme = learning
    left_portrait = root
    right_portrait = scope:yongle_compiler
    immediate = { yongle_finish_record_effect = yes }
    option = { name = yongle_research_done custom_tooltip = yongle_compiler_burden_tt }
}
'''
    return events


def _render_candidate_pages():
    events = ''
    # Four named candidates per page, ordered by Learning. The remaining saved
    # list travels with the event chain, so Next never omits or repeats entries.
    for event_id, place, confirm in [('0021','local','0001'),('0022','remote','0002')]:
        events += f'''
yongle_research.{event_id} = {{
    type = character_event
    title = yongle_research_choose_title
    desc = yongle_research_choose_desc
    theme = learning
    left_portrait = root
    immediate = {{
'''
        for n in range(1,5):
            events += f'''        clear_saved_scope = yongle_candidate_{n}
        ordered_in_list = {{
            list = yongle_{place}_choices
            limit = {{ yongle_scholar_qualified_trigger = yes }}
            order_by = learning
            max = 1
            save_scope_as = yongle_candidate_{n}
            remove_from_list = yongle_{place}_choices
        }}
'''
        events += '    }\n'
        for n in range(1,5):
            events += f'''    option = {{
        name = yongle_research_choose_{n}
        trigger = {{ exists = scope:yongle_candidate_{n} }}
        scope:yongle_candidate_{n} = {{ save_scope_as = yongle_scholar }}
        trigger_event = yongle_research.{confirm}
    }}
'''
        events += f'''    option = {{
        name = yongle_research_more
        trigger = {{ any_in_list = {{ list = yongle_{place}_choices yongle_scholar_qualified_trigger = yes }} }}
        trigger_event = yongle_research.{event_id}
    }}
    option = {{ name = yongle_research_restart yongle_find_scholars_effect = yes }}
    option = {{ name = yongle_research_abandon custom_tooltip = yongle_month_cooldown_tt yongle_abandon_research_effect = yes }}
}}
'''
    return events


def _register_base_research_text(zh, en):
    zh.update({
        'yongle_feed_decision_desc':'选择一件未装备或未展示的宝物，请人解读并收录进《永乐大典》。优先寻找宫廷中的成年解读者，其次寻找封臣及其廷臣。找到人后才决定是否支付20金币；无人能解读时不销毁宝物、不收费。',
        'yongle_feed_decision_confirm':'寻找解读者',
        'yongle_feed_selected':'请人解读并收录',
        'yongle_feed_selected_desc':'先寻找宫廷中的合资格解读者，再寻找封臣领地内的人选。事件中可支付20金币销毁宝物并收录修正；也可取消。',
        'yongle_request_desc':'先寻找解读者并弹出事件。此时不会收费或销毁原宝物。',
        'yongle_feed_decision_no_item_selected':'没有可选宝物：请先卸下或撤下展示；大典自身和受任务保护的宝物不可收录。',
        'yongle_research_court_title':'永乐大典 · 有人识得此物',
        'yongle_research_court_desc':r"[yongle_scholar.GetTitledFirstName]仔细端详着[yongle_food.GetName]，随后向我讲解它的来历与用法。\n\n“我熟悉这件宝物背后的传统。只需拨给我20金币，我便能将其中精要编入《永乐大典》。”\n\n完成收录会永久销毁原物，包括负面属性在内的修正将存入典籍。",
        'yongle_research_letter_opening':'[yongle_scholar.GetTitledFirstName]来函',
        'yongle_research_letter_desc':r"听闻您正在寻访能解读[yongle_food.GetName]的人。我虽未在您的宫廷任职，却熟悉它的家学与传统，愿为您修书一封、详陈其义。\n\n请拨付20金币作为编录酬劳，我便将其中精要收入《永乐大典》。原宝物将随编录完成而销毁。",
        'yongle_research_pay':'支付20金币，请你编录。',
        'yongle_research_cancel':'暂且搁置，保留原物。',
        'yongle_research_fail_title':'永乐大典 · 无人能解，收录失败',
        'yongle_research_fail_intro':r"我拿出[yongle_food.GetName]，却发现宫廷中没人看得懂这东西究竟有什么用。询问封臣领地之后，仍未找到合适的解读者。\n\n",
        'yongle_hint_house':r"应寻找[yongle_required_house.GetName]家族的成年成员。无需授予领地。\n\n",
        'yongle_hint_dynasty':r"应寻找[yongle_required_dynasty.GetName]宗族的成年成员。无需授予领地。\n\n",
        'yongle_hint_religion':r"应寻找熟悉[yongle_required_religion.GetName]传统、能满足此宝物完整生效条件的成年信徒。\n\n",
        'yongle_hint_papal':r"教宗冠冕可由一名成年天主教徒解读，无需他本人担任教宗或拥有领地。\n\n",
        'yongle_hint_reichskrone':r"帝国皇冠可由中部日耳曼或拜占庭传承、且具有基督教圣物使用资格的成年人解读，无需他本人担任皇帝。\n\n",
        'yongle_hint_byzantine':r"应寻找具有拜占庭文化传承的成年人，或本来就能满足该冠冕完整生效条件的人。\n\n",
        'yongle_hint_iranian':r"应寻找具有伊朗文化传承的成年人。无需他本人担任领主。\n\n",
        'yongle_research_fail_footer':r"人选必须成年、自由且有能力处理编录，须在你的宫廷或封臣领地之内。可将鼠标移到宝物名称或下方“原物生效要求”查看详情；其他信仰、语言或特殊条件仍按原宝物判断。\n\n本次未收费，宝物也没有被销毁。",
        'yongle_research_requirements':'原物生效要求（悬停查看）',
        'yongle_research_find_someone':'先找到合适的人再来。',
    })
    en.update({
        'yongle_feed_decision_desc':'Request an interpretation of an unequipped or undisplayed artifact. Court scholars take priority over vassals and their courts. Pay 20 gold only after a qualified person is found; failure preserves the artifact and costs nothing.',
        'yongle_feed_decision_confirm':'Find an Interpreter',
        'yongle_feed_selected':'Request Interpretation and Recording',
        'yongle_feed_selected_desc':'Find a qualified interpreter at court, then within your vassal realm. An event lets you pay 20 gold to record and destroy the artifact, or cancel.',
        'yongle_request_desc':'Find an interpreter and open an event. No payment or destruction occurs yet.',
        'yongle_feed_decision_no_item_selected':'No eligible artifact: unequip or undisplay an item first. The encyclopedia and protected quest items cannot be recorded.',
        'yongle_research_court_title':'Yongle Encyclopedia: An Interpreter Steps Forward',
        'yongle_research_court_desc':r"[yongle_scholar.GetTitledFirstName] examines [yongle_food.GetName] and explains its tradition.\n\nFor 20 gold, I can record its essence in the Encyclopedia. The original will be destroyed and all its modifiers, including penalties, preserved.",
        'yongle_research_letter_opening':'A letter from [yongle_scholar.GetTitledFirstName]',
        'yongle_research_letter_desc':r"I heard you seek someone who understands [yongle_food.GetName]. Though I do not serve at your court, I know its tradition and offer my explanation by letter.\n\nFor 20 gold I will record its essence in the Encyclopedia. The original artifact will be destroyed.",
        'yongle_research_pay':'Pay 20 gold and begin the research.',
        'yongle_research_cancel':'Set it aside and keep the artifact.',
        'yongle_research_fail_title':'Yongle Encyclopedia: No One Understands',
        'yongle_research_fail_intro':r"No one at court understands [yongle_food.GetName], and inquiries throughout my vassal realm found no qualified interpreter.\n\n",
        'yongle_hint_house':r"Find an adult member of House [yongle_required_house.GetName]. Land is not required.\n\n",
        'yongle_hint_dynasty':r"Find an adult member of the [yongle_required_dynasty.GetName] dynasty. Land is not required.\n\n",
        'yongle_hint_religion':r"Find an adult follower familiar with [yongle_required_religion.GetName] who meets this artifact's full-benefit requirements.\n\n",
        'yongle_hint_papal':r"An adult Catholic can interpret the Papal tiara without holding the Papacy or any land.\n\n",
        'yongle_hint_reichskrone':r"Find an adult of Central Germanic or Byzantine heritage with access to Christian artifacts. Imperial rulership is not required.\n\n",
        'yongle_hint_byzantine':r"Find an adult of Byzantine heritage, or someone who already meets this crown's full-benefit requirements.\n\n",
        'yongle_hint_iranian':r"Find an adult of Iranian heritage. Land is not required.\n\n",
        'yongle_research_fail_footer':r"Interpreters must be adults, free and capable, in your court or vassal realm. Hover the artifact name or the original-requirements option for details. Other religious, language and special requirements follow the original artifact.\n\nNo gold was paid and the artifact remains intact.",
        'yongle_research_requirements':'Original requirements (hover for details)',
        'yongle_research_find_someone':'Find a suitable person first.',
    })


def _register_compilation_text(zh, en):
    texts = {
        'yongle_feed_decision_desc':r'选一件宝物，编入《永乐大典》。\n\n不同的宝物可能花费不同的时间',
        'yongle_feed_decision_confirm':'着手编录',
        'yongle_feed_selected':'收入《永乐大典》',
        'yongle_feed_selected_desc':'选定宝物，着手编录。',
        'yongle_request_desc':'商议编录事宜。',
        'yongle_research_start_title':'永乐大典 · 开卷',
        'yongle_research_start_desc':r'[yongle_food.GetName]摆在案头，书吏备好了纸笔。\n\n是亲自考订，还是请个识货的人来？',
        'yongle_research_self':'我来试试。',
        'yongle_research_seek_help':'找个懂行的人。',
        'yongle_research_week_tt':'研读七日。',
        'yongle_self_burden_tt':"获得[GetModifier('yongle_scholarly_exhaustion').GetNameWithTooltip|L]。",
        'yongle_helper_burden_tt':"[yongle_scholar.GetTitledFirstName]获得[GetModifier('yongle_scholarly_exhaustion').GetNameWithTooltip|L]。",
        'yongle_helper_success_title':'永乐大典 · 考订有成',
        'yongle_helper_success_desc':r'[yongle_scholar.GetTitledFirstName]传来消息，几处疑难已有了眉目，可以着手编撰了。',
        'yongle_helper_done':'收下书稿。',
        'yongle_helper_failure_title':'永乐大典 · 尚有疑处',
        'yongle_helper_failure_desc':r'[yongle_scholar.GetTitledFirstName]传来消息：旧籍中的几处记载互相抵牾，眼下还不能定论。\n\n这篇只得再议。',
        'yongle_helper_retry':'请此人再考订一次。',
        'yongle_helper_replace':'另请一人。',
        'yongle_helper_retry_desc':r'[yongle_scholar.GetTitledFirstName]愿再查些旧籍，重新考订。\n\n仍以二十金币为酬。',
        'yongle_research_success_chance':'考订有成',
        'yongle_research_failure_chance':'未能解明',
        'yongle_research_success_title':'永乐大典 · 考订有成',
        'yongle_research_success_desc':r'连日翻检旧籍，总算理清了头绪。几处关键也已考证清楚，可以落笔了。',
        'yongle_compile_begin':'着手编撰。',
        'yongle_compile_done_title':'永乐大典 · 编撰告成',
        'yongle_compile_done_desc':r'最后一页已经誊清，书吏将新篇装订入册。案头的旧稿堆了厚厚一摞，总算可以收起来了。',
        'yongle_compiler_burden_tt':"[yongle_compiler.GetTitledFirstName]失去[GetModifier('yongle_scholarly_exhaustion').GetNameWithTooltip|L]。",
        'yongle_compile_date_tt':"正在编撰，预计于#V [GetCurrentDateWithDiff( GetVarTimeRemaining( THIS.Char.MakeScope, 'yongle_compile_due') )]#!完稿",
        'yongle_research_date_tt':"正在考订，预计于#V [GetCurrentDateWithDiff( GetVarTimeRemaining( THIS.Char.MakeScope, 'yongle_research_due') )]#!得出结果",
        'yongle_cooldown_date_tt':"可于#V [GetCurrentDateWithDiff( GetVarTimeRemaining( THIS.Char.MakeScope, 'yongle_cooldown_due') )]#!再次收录",
        'yongle_research_done':'这一篇，算是写成了。',
        'yongle_research_failure_title':'永乐大典 · 茫无头绪',
        'yongle_research_failure_desc':r'七日过去，案头尽是涂改的草稿。几个关键之处始终说不通，再写下去，只怕要以讹传讹。',
        'yongle_research_abandon':'暂且搁下。',
        'yongle_month_cooldown_tt':'暂缓编录。',
        'yongle_research_help_title':'永乐大典 · 访求识者',
        'yongle_research_local_rumour':r'宫中有人捎话，说自己见过这样的东西。\n\n',
        'yongle_research_remote_rumour':'打听下来，外地也有几位熟悉此物的人。',
        'yongle_research_visit_court':'去问问宫里的人。',
        'yongle_research_write_abroad':'写信问问外地的人。',
        'yongle_research_choose_title':'永乐大典 · 请谁考订',
        'yongle_research_choose_desc':'书吏将打听到的名字列在纸上。',
        'yongle_research_more':'再看看后面的名字。',
        'yongle_research_restart':'重新选人。',
        'yongle_research_court_title':'永乐大典 · 旧物有知音',
        'yongle_research_court_desc':r'[yongle_scholar.GetTitledFirstName]端详片刻，点了点头。\n\n“[yongle_food.GetName]的来历，我倒知道一些。拨二十金币，我把旧籍找齐，替您考订。”',
        'yongle_research_letter_opening':'[yongle_scholar.GetTitledFirstName]呈上',
        'yongle_research_letter_desc':r'写去的信有了回音。[yongle_scholar.GetTitledFirstName]在回信中说：\n\n“信中所问的[yongle_food.GetName]，我曾见过，也略知其故实。若蒙拨付二十金币，容我检索旧籍，修书奉上。”',
        'yongle_research_pay':'拨二十金币，就交给你了。',
        'yongle_research_cancel':'改日再议。',
        'yongle_research_fail_title':'永乐大典 · 无人识得',
        'yongle_research_fail_intro':r'宫里无人说得清[yongle_food.GetName]的来历，派出去打听的人也空手而归。\n\n',
        'yongle_research_fail_footer':'',
        'yongle_research_find_someone':'留待日后。',
        'yongle_hint_house':r'或许该找一位[yongle_required_house.GetName]家的人问问。\n\n',
        'yongle_hint_dynasty':r'[yongle_required_dynasty.GetName]宗族的人，兴许知道。\n\n',
        'yongle_hint_religion':r'得向熟悉[yongle_required_religion.GetName]传统的信徒打听。\n\n',
        'yongle_hint_papal':r'该请一位天主教徒来看看。\n\n',
        'yongle_hint_reichskrone':r'得找中部日耳曼或拜占庭传承、能识得基督教圣物的人。\n\n',
        'yongle_hint_byzantine':r'或许拜占庭传承的人知道它的来历。\n\n',
        'yongle_hint_iranian':r'或许伊朗传承的人知道它的来历。\n\n',
        'yongle_not_busy_tt':'没有正在编录的宝物',
        'yongle_not_cooling_tt':'可以继续编录宝物',
        'yongle_scholarly_exhaustion':'编书劳神',
        'yongle_scholarly_exhaustion_desc':'伏案考订，难免疏于政务。',
        'yongle_research_interrupted_title':'永乐大典 · 编录中断',
        'yongle_research_interrupted_desc':'书吏来报，编录所需的宝物或人手已有变动，这篇只得停下。',
        'yongle_obtain_decision_desc':'备纸置笔，编一部汇集诸般宝物见闻的典籍。',
        'yongle_manage_decision_desc':'翻开《永乐大典》，查阅已录的篇章。',
        'yongle.0001.desc':'历次考订所得，尽列于此。',
        'yongle_fed_desc':'新篇已入《永乐大典》。',
        'yongle_desc':'汇集历代宝物考订的典籍。',
        'yongle_obtained_tt':'获得《永乐大典》。',
    }
    for n in range(1,5): texts[f'yongle_research_choose_{n}'] = f'请[yongle_candidate_{n}.GetTitledFirstName]。'
    zh.update(texts)
    # English fallback retains matching keys; Chinese prose is authoritative.
    english = {
        'yongle_feed_decision_desc':r'Record an artifact.\n\nDifferent artifacts may take different amounts of time.',
        'yongle_feed_decision_confirm':'Begin the entry',
        'yongle_research_start_title':'Yongle Encyclopedia: A New Entry',
        'yongle_research_start_desc':'The artifact lies on my desk. Should I study it myself or consult someone?',
        'yongle_research_self':'I will try.',
        'yongle_research_seek_help':'Find someone who knows.',
        'yongle_research_week_tt':'The study concludes in seven days.',
        'yongle_self_burden_tt':"Gain [GetModifier('yongle_scholarly_exhaustion').GetNameWithTooltip|L].",
        'yongle_helper_burden_tt':"[yongle_scholar.GetTitledFirstName] gains [GetModifier('yongle_scholarly_exhaustion').GetNameWithTooltip|L].",
        'yongle_helper_success_title':'Research Completed',
        'yongle_helper_success_desc':'[yongle_scholar.GetTitledFirstName] reports that the difficult points have been resolved. Compilation can begin.',
        'yongle_compile_begin':'Begin compilation.',
        'yongle_compile_done_title':'Compilation Completed',
        'yongle_compile_done_desc':'The final page has been copied, and the clerks bind the new entry into the volume.',
        'yongle_compiler_burden_tt':"[yongle_compiler.GetTitledFirstName] loses [GetModifier('yongle_scholarly_exhaustion').GetNameWithTooltip|L].",
        'yongle_compile_date_tt':"Compilation is expected to finish on #V [GetCurrentDateWithDiff( GetVarTimeRemaining( THIS.Char.MakeScope, 'yongle_compile_due') )]#!",
        'yongle_research_date_tt':"Research is expected to conclude on #V [GetCurrentDateWithDiff( GetVarTimeRemaining( THIS.Char.MakeScope, 'yongle_research_due') )]#!",
        'yongle_cooldown_date_tt':"Available again on #V [GetCurrentDateWithDiff( GetVarTimeRemaining( THIS.Char.MakeScope, 'yongle_cooldown_due') )]#!",
        'yongle_helper_done':'Accept the manuscript.',
        'yongle_helper_failure_title':'Questions Remain',
        'yongle_helper_failure_desc':'[yongle_scholar.GetTitledFirstName] reports conflicting accounts in the old sources. The entry needs further discussion.',
        'yongle_helper_retry':'Speak plainly.',
        'yongle_helper_replace':'Consult someone else.',
        'yongle_helper_retry_desc':'[yongle_scholar.GetTitledFirstName] offers to examine more sources, for the same twenty gold.',
        'yongle_research_letter_desc':'My letter has received a reply. [yongle_scholar.GetTitledFirstName] writes: I have seen [yongle_food.GetName] before. For twenty gold, I will consult the sources and send you my findings.',
        'yongle_research_success_chance':'Successful research',
        'yongle_research_failure_chance':'Inconclusive research',
        'yongle_research_success_title':'A Finished Entry',
        'yongle_research_success_desc':'The difficult points have been resolved. I can finally begin writing.',
        'yongle_research_done':'That entry is finished.',
        'yongle_research_failure_title':'No Clear Answer',
        'yongle_research_failure_desc':'Seven days have yielded only crossed-out drafts. The crucial details still elude me.',
        'yongle_research_abandon':'Set it aside.',
        'yongle_month_cooldown_tt':'Set compilation aside for now.',
        'yongle_research_help_title':'Seeking an Expert',
        'yongle_research_local_rumour':r'Someone at court claims to have seen such an object.\n\n',
        'yongle_research_remote_rumour':'Inquiries also turned up knowledgeable people elsewhere in my realm.',
        'yongle_research_visit_court':'Ask at court.',
        'yongle_research_write_abroad':'Write to someone elsewhere.',
        'yongle_research_choose_title':'Whom to Consult?',
        'yongle_research_choose_desc':'The clerk presents a list of names.',
        'yongle_research_more':'Read the next names.',
        'yongle_research_restart':'Start the list again.',
        'yongle_not_busy_tt':'No artifact is being recorded',
        'yongle_not_cooling_tt':'Ready to record another artifact',
        'yongle_scholarly_exhaustion':'Weary from Compilation',
        'yongle_scholarly_exhaustion_desc':'Long hours at the desk have distracted me from government.',
        'yongle_research_interrupted_title':'Compilation Interrupted',
        'yongle_research_interrupted_desc':'The artifact is no longer available for study.',
    }
    for n in range(1,5): english[f'yongle_research_choose_{n}'] = f'Ask [yongle_candidate_{n}.GetTitledFirstName].'
    en.update(english)
