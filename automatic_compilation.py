"""Opt-in automatic commissions, using the existing paid challenge pipeline."""
from script_patch import PatchContext

import re
from textwrap import dedent, indent
from search_optimization import remove_block
from script_blocks import blocks


SELF_FUNDING_THRESHOLDS = (200, 100, 80, 60, 40)


ROUTES = {
    '0010': 'yongle_auto_begin_search_effect = yes',
    '0003': 'yongle_auto_begin_self_research_effect = yes',
    '0011': '''yongle_auto_result_success_effect = yes
            if = {
                limit = { yongle_job_valid_trigger = yes }
                add_character_flag = yongle_self_record
                yongle_start_compilation_effect = yes
            }
            else = { yongle_auto_cancel_effect = yes }''',
    '0012': '''yongle_auto_result_failure_effect = yes
            yongle_abandon_research_effect = yes''',
    '0031': '''yongle_auto_result_success_effect = yes
            yongle_complete_helper_effect = yes''',
    '0032': '''yongle_auto_result_failure_effect = yes
            if = {
                limit = { yongle_auto_continue_trigger = yes }
                yongle_auto_retry_effect = yes
            }
            else = { yongle_auto_cancel_effect = yes }''',
    '0004': 'yongle_auto_pay_effect = yes',
    '0033': '''yongle_auto_result_failure_effect = yes
            if = {
                limit = { yongle_auto_continue_trigger = yes }
                stress_impact = { base = 30 }
                yongle_auto_retry_effect = yes
            }
            else = { yongle_auto_cancel_effect = yes }''',
    '0005': 'yongle_auto_pay_effect = yes',
    '0034': '''yongle_auto_result_failure_effect = yes
            add_opinion = { target = scope:yongle_scholar modifier = yongle_failed_compilation_opinion }
            yongle_abandon_research_effect = yes''',
    '0013': '''if = {
                limit = { has_character_flag = yongle_auto_paid_pending }
                yongle_auto_result_failure_effect = yes
            }
            yongle_auto_abort_effect = yes''',
    '0041': '''set_variable = { name = yongle_auto_next_allowed value = yes days = 30 }
            save_scope_value_as = { name = yongle_auto_finishing_record value = yes }
            yongle_finish_record_effect = yes
            clear_saved_scope = yongle_auto_finishing_record''',
}


def route_id(code):
    return f'yongle_auto.{1000 + int(code):04d}'


def write_automatic_module(write, mod, zh, en, allowed):
    self_research = _connect_manual_research(write, mod)
    _write_automatic_triggers(write, allowed)
    _write_automatic_effects(write, self_research)
    _write_automatic_decision(write)
    _write_automatic_events(write)
    _write_automatic_status(write)
    from automatic_inheritance import write_automatic_inheritance
    write_automatic_inheritance(write)
    _register_automatic_text(zh, en)


def _connect_manual_research(write, mod):
    self_research = None
    # Only references are redirected. The manual event definitions, options and
    # localization stay intact; each router falls back to the original event.
    targets = '|'.join(ROUTES)
    ref = re.compile(r'((?:trigger_event\s*=|\bid\s*=)\s*)yongle_research\.(' + targets + r')\b')
    expected_routes = {
        'events/yongle_research_events.txt': 20,
        'common/scripted_effects/yongle_research_effects.txt': 1,
        'common/scripted_effects/yongle_search_effects.txt': 4,
    }
    expected_burden_previews = {
        'events/yongle_research_events.txt': 1,
        'common/scripted_effects/yongle_research_effects.txt': 1,
        'common/scripted_effects/yongle_search_effects.txt': 0,
    }
    for relative in ('events/yongle_research_events.txt',
                     'common/scripted_effects/yongle_research_effects.txt',
                     'common/scripted_effects/yongle_search_effects.txt'):
        original = (mod / relative).read_text(encoding='utf-8-sig')
        updated = PatchContext(relative, 'automatic_compilation.routes').replace_regex(original, ref, lambda m: m[1] + route_id(m[2]), expected=expected_routes[relative])
        updated = PatchContext(relative, 'automatic_compilation.burden_preview').replace_regex(updated, r'\s*custom_tooltip = yongle_(?:self|helper)_burden_tt', '', expected=expected_burden_previews[relative])
        if relative.endswith('yongle_research_events.txt'):
            for requirement, preview in (('yongle_job_valid_trigger', 'yongle_self_burden_tt'), ('yongle_helper_still_valid_trigger', 'yongle_helper_burden_tt')):
                marker = 'name = yongle_compile_begin\n        trigger = { ' + requirement + ' = yes }'
                assert updated.count(marker) == 1
                updated = PatchContext(relative, 'automatic_compilation.patch').replace(updated, marker, marker + '\n        custom_tooltip = ' + preview, expected=1)
            updated = PatchContext(relative, 'automatic_compilation.patch').replace(updated, '    immediate = { yongle_finish_record_effect = yes }\n', '', expected=1)
            for code in ('0131', '0132', '0040', '0111', '0112'):
                start = updated.index('yongle_research.' + code + ' = {')
                point = updated.index('immediate = {', start) + len('immediate = {')
                updated = updated[:point] + '''
        if = { limit = { has_character_flag = yongle_auto_job } yongle_auto_restore_job_effect = yes }''' + updated[point:]
            for name, _, opening, end in blocks(updated):
                if name == 'yongle_research.0010':
                    body = updated[opening + 1:end - 1]
                    for field, _, opt_open, opt_end in blocks(body):
                        option = body[opt_open + 1:opt_end - 1]
                        if field == 'option' and 'name = yongle_research_self' in option:
                            # Reuse the manual delay and exact learning challenge.
                            start = option.index('set_variable = { name = yongle_research_due')
                            self_research = dedent(option[option.rindex('\n', 0, start) + 1:]).rstrip()
            assert self_research and 'duel = {' in self_research
        if relative.endswith('yongle_research_effects.txt'):
            updated = PatchContext(relative, 'automatic_compilation.patch').replace(updated, '        remove_variable = yongle_pending_food', '''        remove_character_flag = yongle_auto_job
        remove_character_flag = yongle_auto_paid_pending
        remove_character_flag = yongle_auto_self_research
        remove_variable = yongle_auto_food
        clear_variable_list = yongle_auto_search_queue
        remove_variable = yongle_auto_candidates_left
        remove_variable = yongle_auto_search_version
        remove_variable = yongle_auto_selected_scholar
        remove_variable = yongle_auto_compiler
        remove_variable = yongle_auto_snapshot_fresh_for_job
        remove_variable = yongle_pending_food''', expected=1)
        write(relative, updated, True)

    # Keep the shared completion toast after modifiers are copied and the source
    # artifact is consumed. Automatic jobs skip only the modal completion event.
    triggers = (mod / 'common/scripted_triggers/yongle_research_triggers.txt').read_text(encoding='utf-8-sig')
    # A pending manual dialog still occupies the shared channel even if its
    # safety flag expired while the player left it open. Automatic spacing is
    # deliberately absent from this shared trigger: manual work can start early.
    triggers = PatchContext('common/scripted_triggers/yongle_research_triggers.txt', 'automatic_compilation.patch').replace(triggers, 'NOT = { has_character_flag = yongle_research_busy }', '''NOT = {
                OR = {
                    has_character_flag = yongle_research_busy
                    exists = var:yongle_pending_food
                }
            }''', expected=3)
    write('common/scripted_triggers/yongle_research_triggers.txt', triggers, True)
    return self_research


def _write_automatic_triggers(write, allowed):
    write('common/scripted_triggers/yongle_auto_triggers.txt', '''
yongle_auto_force_self_trigger = {
    is_ai = no
    trigger_if = {
        limit = { has_character_flag = yongle_auto_always_self }
        always = yes
    }
    trigger_else_if = {
        limit = { has_variable = yongle_auto_self_threshold }
        gold < var:yongle_auto_self_threshold
    }
    trigger_else = { always = no }
}

yongle_auto_job_trigger = {
    has_character_flag = yongle_auto_job
    trigger_if = {
        limit = { exists = var:yongle_auto_food exists = scope:yongle_food }
        var:yongle_auto_food = scope:yongle_food
    }
}
yongle_auto_artifact_notices_allowed_trigger = {
    NAND = {
        has_character_flag = yongle_auto_artifact_notices_muted
        OR = {
            has_character_flag = yongle_auto_job
            exists = scope:yongle_auto_finishing_record
        }
    }
}
yongle_auto_artifact_trigger = {
    # Artifact scope. Delayed callbacks may retain an object without an owner.
    trigger_if = {
        limit = { exists = artifact_owner }
''' + indent(allowed.strip(), '        ') + '''
        artifact_owner = {
            NOT = { yongle_is_archive_keeper_trigger = yes }
            has_variable = yongle_auto_max_rarity
        }
        OR = {
            AND = { rarity = common artifact_owner = { var:yongle_auto_max_rarity >= 1 } }
            AND = { rarity = masterwork artifact_owner = { var:yongle_auto_max_rarity >= 2 } }
            AND = { rarity = famed artifact_owner = { var:yongle_auto_max_rarity >= 3 } }
            AND = { rarity = illustrious artifact_owner = { var:yongle_auto_max_rarity >= 4 } }
        }
    }
    trigger_else = { always = no }
}

yongle_auto_continue_trigger = {
    # Enumerate the actor's current inventory, never inspect a stale object first.
    trigger_if = {
        limit = { has_variable = yongle_auto_max_rarity exists = scope:yongle_food }
        any_character_artifact = {
            this = scope:yongle_food
            yongle_auto_artifact_trigger = yes
        }
    }
    trigger_else = { always = no }
}
''', True)


def _write_automatic_effects(write, self_research):
    effects = '''
yongle_auto_schedule_tick_effect = {
    if = {
        limit = { is_ai = no has_variable = yongle_auto_max_rarity }
        if = {
            limit = { NOT = { has_variable = yongle_auto_generation } }
            set_variable = { name = yongle_auto_generation value = 0 }
        }
        change_variable = { name = yongle_auto_generation add = 1 }
        save_scope_value_as = { name = yongle_auto_ticket value = var:yongle_auto_generation }
        remove_character_flag = yongle_auto_tick_queued
        add_character_flag = { flag = yongle_auto_tick_queued days = 8 }
        debug_log = "YONGLE AUTO: scheduler restarted; checking now"
        trigger_event = yongle_auto.0002
    }
}
yongle_auto_cancel_effect = {
    yongle_clear_research_effect = yes
}
yongle_auto_abort_effect = {
    if = {
        limit = { yongle_auto_job_trigger = yes }
        add_character_flag = { flag = yongle_record_cooldown days = 30 }
        set_variable = { name = yongle_cooldown_due value = yes days = 30 }
        yongle_clear_research_effect = yes
    }
}
yongle_auto_stop_scheduling_effect = {
    if = {
        limit = { has_variable = yongle_auto_max_rarity }
        set_variable = { name = yongle_auto_rarity_setting value = var:yongle_auto_max_rarity }
        remove_variable = yongle_auto_max_rarity
        remove_character_flag = yongle_auto_tick_queued
    }
}
yongle_auto_funds_stop_effect = {
    if = {
        limit = { has_variable = yongle_auto_max_rarity }
        yongle_auto_stop_scheduling_effect = yes
        if = { limit = { yongle_auto_job_trigger = yes } yongle_auto_cancel_effect = yes }
        if = {
            limit = { NOT = { has_character_flag = yongle_auto_artifact_notices_muted } }
            trigger_event = yongle_auto.0003
        }
    }
}
yongle_auto_result_success_effect = {
    remove_character_flag = yongle_auto_paid_pending
    send_interface_toast = {
        type = event_toast_effect_neutral
        title = yongle_auto_success_title
        left_icon = root
        custom_tooltip = yongle_auto_success_desc
    }
}
yongle_auto_result_failure_effect = {
    remove_character_flag = yongle_auto_paid_pending
    yongle_auto_invalidate_snapshot_effect = yes
    send_interface_toast = {
        type = event_toast_effect_neutral
        title = yongle_auto_failure_title
        left_icon = root
        custom_tooltip = yongle_auto_failure_desc
    }
}
yongle_auto_retry_effect = {
    remove_character_flag = yongle_research_busy
    add_character_flag = { flag = yongle_research_busy days = 30 }
    set_variable = { name = yongle_research_due value = yes days = 2 }
    trigger_event = { id = yongle_auto.0103 days = 2 }
}
yongle_auto_pay_effect = {
    yongle_auto_restore_job_effect = yes
    if = {
        limit = { has_character_flag = yongle_auto_self_research }
        # A delayed helper-contact callback cannot pay the owner as a helper.
    }
    else_if = {
        limit = { NOT = { yongle_auto_continue_trigger = yes } }
        yongle_auto_cancel_effect = yes
    }
    else_if = {
        limit = { yongle_auto_force_self_trigger = yes }
        yongle_auto_begin_self_research_effect = yes
    }
    else_if = {
        limit = { gold < yongle_helper_fee yongle_helper_still_valid_trigger = yes }
        yongle_auto_funds_stop_effect = yes
    }
    else_if = {
        limit = { yongle_can_finish_research_trigger = yes }
        add_character_flag = yongle_auto_paid_pending
        yongle_pay_and_record_effect = yes
    }
    else_if = {
        limit = { yongle_job_valid_trigger = yes }
        yongle_auto_next_candidate_effect = yes
    }
    else = { yongle_auto_abort_effect = yes }
}'''
    from automatic_search import AUTO_SEARCH_EFFECTS, SEARCH_VALUES
    effects += AUTO_SEARCH_EFFECTS
    effects += '''
yongle_auto_begin_self_research_effect = {
    yongle_auto_restore_job_effect = yes
    if = {
        limit = {
            yongle_auto_job_trigger = yes
            yongle_auto_continue_trigger = yes
            yongle_job_valid_trigger = yes
            is_alive = yes
            NOT = { yongle_is_archive_keeper_trigger = yes }
        }
        if = {
            limit = { NOT = { has_character_flag = yongle_auto_self_research } }
            add_character_flag = yongle_auto_self_research
            remove_character_flag = yongle_auto_paid_pending
            clear_variable_list = yongle_auto_search_queue
            set_variable = { name = yongle_auto_candidates_left value = 0 }
            set_variable = { name = yongle_auto_selected_scholar value = scope:yongle_owner }
            save_scope_as = yongle_scholar
            remove_character_flag = yongle_research_busy
            add_character_flag = { flag = yongle_research_busy days = 30 }
            debug_log = "YONGLE AUTO: owner begins self research"
            send_interface_message = {
                type = yongle_notice_message
                title = yongle_research_started_title
                right_icon = scope:yongle_notification_artifact
                desc = yongle_self_started_desc
            }
''' + indent(self_research, '            ') + '''
        }
    }
    else = { yongle_auto_cancel_effect = yes }
}
'''
    write('common/script_values/yongle_auto_search_values.txt', SEARCH_VALUES, True)
    write('common/scripted_effects/yongle_auto_effects.txt', effects, True)


def _write_automatic_decision(write):
    decision = '''
yongle_auto_decision = {
    picture = { reference = "gfx/interface/illustrations/decisions/decision_smith.dds" }
    desc = yongle_auto_decision_desc
    selection_tooltip = yongle_auto_decision_tooltip
    confirm_text = yongle_auto_decision_confirm
    is_shown = { is_ai = no is_alive = yes any_character_artifact = { has_variable = yongle_is_encyclopedia } }
    is_valid = {
        is_alive = yes
        custom_description = {
            text = yongle_auto_requires_book
            any_character_artifact = { has_variable = yongle_is_encyclopedia }
        }
    }
    effect = {
        custom_tooltip = yongle_auto_settings_effect
        hidden_effect = { trigger_event = yongle_auto.0001 }
    }
    ai_check_interval = 0
}
'''
    write('common/decisions/yongle_auto_decision.txt', decision, True)


def _write_automatic_events(write):
    events = '''
namespace = yongle_auto
yongle_auto.0001 = {
    type = character_event
    title = yongle_auto_settings_title
    desc = yongle_auto_settings_desc
    theme = learning
    left_portrait = root
    immediate = {
        if = {
            limit = { has_variable = yongle_auto_max_rarity NOT = { has_variable = yongle_auto_rarity_setting } }
            set_variable = { name = yongle_auto_rarity_setting value = var:yongle_auto_max_rarity }
        }
    }
    option = {
        name = yongle_auto_rarity_open
        hidden_effect = { trigger_event = yongle_auto.0007 }
    }
    option = {
        name = yongle_auto_threshold_open
        hidden_effect = { trigger_event = yongle_auto.0006 }
    }
    option = {
        name = yongle_auto_artifact_notices
        hidden_effect = {
            if = {
                limit = { has_character_flag = yongle_auto_artifact_notices_muted }
                remove_character_flag = yongle_auto_artifact_notices_muted
            }
            else = { add_character_flag = yongle_auto_artifact_notices_muted }
            trigger_event = yongle_auto.0005
        }
    }
    option = {
        name = yongle_auto_start
        trigger = { has_variable = yongle_auto_rarity_setting NOT = { has_variable = yongle_auto_max_rarity } }
        show_as_unavailable = { NOT = { has_variable = yongle_auto_max_rarity } }
        hidden_effect = {
            if = {
                limit = { has_variable = yongle_auto_rarity_setting NOT = { has_variable = yongle_auto_max_rarity } }
                set_variable = { name = yongle_auto_max_rarity value = var:yongle_auto_rarity_setting }
                trigger_event = { id = yongle_auto.0004 days = 1 }
            }
            trigger_event = yongle_auto.0005
        }
    }
    option = {
        name = yongle_auto_stop
        trigger = { has_variable = yongle_auto_max_rarity }
        hidden_effect = {
            yongle_auto_stop_scheduling_effect = yes
            trigger_event = yongle_auto.0005
        }
    }
}
yongle_auto.0006 = {
    type = character_event
    title = yongle_auto_threshold_title
    desc = yongle_auto_threshold_desc
    theme = stewardship
    left_portrait = root
    option = {
        name = yongle_auto_threshold_always_self
        hidden_effect = {
            remove_variable = yongle_auto_self_threshold
            add_character_flag = yongle_auto_always_self
            trigger_event = yongle_auto.0005
        }
    }
'''
    for amount in SELF_FUNDING_THRESHOLDS:
        events += f'''    option = {{
        name = yongle_auto_threshold_{amount}
        hidden_effect = {{
            remove_character_flag = yongle_auto_always_self
            set_variable = {{ name = yongle_auto_self_threshold value = {amount} }}
            trigger_event = yongle_auto.0005
        }}
    }}
'''
    events += '''    option = {
        name = yongle_auto_threshold_disable
        hidden_effect = {
            remove_character_flag = yongle_auto_always_self
            remove_variable = yongle_auto_self_threshold
            trigger_event = yongle_auto.0005
        }
    }
    option = {
        name = yongle_auto_back_artifact
        hidden_effect = { trigger_event = yongle_auto.0005 }
    }
}
yongle_auto.0007 = {
    type = character_event
    title = yongle_auto_rarity_title
    desc = yongle_auto_rarity_desc
    theme = learning
    left_portrait = root
'''
    for rank, label in enumerate(('common', 'masterwork', 'famed', 'illustrious'), 1):
        events += f'''    option = {{
        name = yongle_auto_allow_{label}
        hidden_effect = {{
            set_variable = {{ name = yongle_auto_rarity_setting value = {rank} }}
            if = {{
                limit = {{ has_variable = yongle_auto_max_rarity }}
                set_variable = {{ name = yongle_auto_max_rarity value = {rank} }}
            }}
            trigger_event = yongle_auto.0005
        }}
    }}
'''
    events += '''    option = {
        name = yongle_auto_back_artifact
        hidden_effect = { trigger_event = yongle_auto.0005 }
    }
}
yongle_auto.0002 = {
    type = character_event
    hidden = yes
    immediate = {
        if = {
            limit = {
                is_alive = yes is_ai = no has_variable = yongle_auto_max_rarity
                exists = scope:yongle_auto_ticket
                has_variable = yongle_auto_generation
                var:yongle_auto_generation = scope:yongle_auto_ticket
            }
            remove_character_flag = yongle_auto_tick_queued
            debug_log = "YONGLE AUTO: scheduler check"
            if = {
                limit = {
                    any_character_artifact = { has_variable = yongle_is_encyclopedia }
                    yongle_ready_trigger = yes
                    NOT = { has_variable = yongle_auto_next_allowed }
                    any_character_artifact = { yongle_auto_artifact_trigger = yes }
                }
                random_character_artifact = {
                    limit = { yongle_auto_artifact_trigger = yes }
                    save_scope_as = yongle_food
                }
                add_character_flag = yongle_auto_job
                set_variable = { name = yongle_auto_food value = scope:yongle_food }
                debug_log = "YONGLE AUTO: selected artifact; starting research"
                yongle_begin_research_effect = yes
            }
            else = { debug_log = "YONGLE AUTO: waiting for readiness, automatic interval, or an eligible artifact" }
            if = {
                limit = { has_variable = yongle_auto_max_rarity }
                add_character_flag = { flag = yongle_auto_tick_queued days = 8 }
                trigger_event = { id = yongle_auto.0002 days = 7 }
            }
        }
    }
}
yongle_auto.0004 = {
    type = character_event
    hidden = yes
    immediate = { yongle_auto_schedule_tick_effect = yes }
}

yongle_auto.0003 = {
    type = character_event
    title = yongle_auto_no_funds_title
    desc = yongle_auto_no_funds_desc
    theme = stewardship
    left_portrait = root
    option = { name = yongle_auto_no_funds_confirm }
}
yongle_auto.0101 = { type = character_event hidden = yes immediate = { yongle_auto_resume_search_effect = yes } }
yongle_auto.0103 = {
    type = character_event hidden = yes
    immediate = {
        if = {
            limit = { yongle_auto_job_trigger = yes }
            yongle_auto_restore_job_effect = yes
            yongle_auto_begin_search_effect = yes
        }
    }
}
yongle_auto.0102 = {
    type = character_event
    hidden = yes
    immediate = {
        if = {
            limit = { yongle_auto_job_trigger = yes }
            yongle_auto_pay_effect = yes
        }
    }
}
'''
    for code, action in ROUTES.items():
        manual_action = 'trigger_event = yongle_research.' + code
        if code == '0041':
            manual_action = 'yongle_finish_record_effect = yes\n            ' + manual_action
        events += f'''
{route_id(code)} = {{
    type = character_event
    hidden = yes
    immediate = {{
        if = {{
            limit = {{ yongle_auto_job_trigger = yes }}
            {action}
        }}
        else = {{ {manual_action} }}
    }}
}}
'''
    write('events/yongle_auto_events.txt', events, True)


def _write_automatic_status(write):
    write('common/customizable_localization/yongle_auto_status.txt', '''
yongle_auto_status = {
    type = character
    text = { trigger = { NOT = { has_variable = yongle_auto_max_rarity } } localization_key = yongle_auto_status_off }
    text = { trigger = { var:yongle_auto_max_rarity >= 4 } localization_key = yongle_auto_status_illustrious }
    text = { trigger = { var:yongle_auto_max_rarity >= 3 } localization_key = yongle_auto_status_famed }
    text = { trigger = { var:yongle_auto_max_rarity >= 2 } localization_key = yongle_auto_status_masterwork }
    text = { localization_key = yongle_auto_status_common }
}
yongle_auto_rarity_status = {
    type = character
    text = { trigger = { NOT = { has_variable = yongle_auto_rarity_setting } } localization_key = yongle_auto_rarity_unset }
    text = { trigger = { var:yongle_auto_rarity_setting >= 4 } localization_key = yongle_auto_status_illustrious }
    text = { trigger = { var:yongle_auto_rarity_setting >= 3 } localization_key = yongle_auto_status_famed }
    text = { trigger = { var:yongle_auto_rarity_setting >= 2 } localization_key = yongle_auto_status_masterwork }
    text = { localization_key = yongle_auto_status_common }
}
yongle_auto_artifact_notice_status = {
    type = character
    text = { trigger = { has_character_flag = yongle_auto_artifact_notices_muted } localization_key = yongle_auto_notices_off }
    text = { localization_key = yongle_auto_notices_on }
}
yongle_auto_interval_status = {
    type = character
    text = { trigger = { NOT = { has_variable = yongle_auto_max_rarity } } localization_key = yongle_auto_interval_none }
    text = { trigger = { has_variable = yongle_auto_next_allowed } localization_key = yongle_auto_interval_date }
    text = { localization_key = yongle_auto_interval_none }
}
yongle_auto_threshold_status = {
    type = character
    text = { trigger = { has_character_flag = yongle_auto_always_self } localization_key = yongle_auto_threshold_always_self }
    text = { trigger = { has_variable = yongle_auto_self_threshold } localization_key = yongle_auto_threshold_status_set }
    text = { localization_key = yongle_auto_threshold_status_off }
}
yongle_auto_progress = {
    type = character
    text = { trigger = { NOT = { has_variable = yongle_auto_max_rarity } } localization_key = yongle_auto_interval_none }
    text = { trigger = { has_character_flag = yongle_auto_job } localization_key = yongle_auto_progress_working }
    text = { trigger = { OR = { exists = var:yongle_pending_food has_character_flag = yongle_research_busy } } localization_key = yongle_auto_progress_manual }
    text = { trigger = { has_variable = yongle_auto_next_allowed } localization_key = yongle_auto_interval_none }
    text = { trigger = { has_character_flag = yongle_record_cooldown } localization_key = yongle_auto_progress_cooldown }
    text = { trigger = { NOT = { any_character_artifact = { yongle_auto_artifact_trigger = yes } } } localization_key = yongle_auto_progress_no_artifact }
    text = { localization_key = yongle_auto_progress_ready }
}
''', True)


def _register_automatic_text(zh, en):
    for amount in SELF_FUNDING_THRESHOLDS:
        zh[f'yongle_auto_threshold_{amount}'] = f'低于 {amount} 金币'
        en[f'yongle_auto_threshold_{amount}'] = f'Below {amount} Gold'
    zh.update({
        'yongle_auto_decision': '永乐大典：自动编撰',
        'yongle_auto_requires_book': '持有《永乐大典》',
        'yongle_auto_settings_effect': '选择允许自动编撰的最高品阶，或停止自动编撰。',
        'yongle_auto_decision_desc': r"委托书吏按品阶自动编录。\n\n当前：[GetPlayer.Custom('yongle_auto_status')]\n[GetPlayer.Custom('yongle_auto_progress')]\n[GetPlayer.Custom('yongle_auto_interval_status')]",
        'yongle_auto_decision_tooltip': '设置自动编撰的品阶上限',
        'yongle_auto_decision_confirm': '安排自动编撰',
        'yongle_auto_settings_title': '永乐大典 · 自动编撰',
        'yongle_auto_settings_desc': '设置宝物自动编撰的品阶上限和编撰方针。',
        'yongle_auto_rarity_open': "品阶上限：[ROOT.Char.Custom('yongle_auto_rarity_status')]",
        'yongle_auto_rarity_unset': '未设置',
        'yongle_auto_artifact_notices': "[ROOT.Char.Custom('yongle_auto_artifact_notice_status')]",
        'yongle_auto_notices_on': '弹出消息：显示',
        'yongle_auto_notices_off': '弹出消息：不显示',
        'yongle_auto_rarity_title': '自动编撰 · 品阶上限',
        'yongle_auto_rarity_desc': '准许自动编撰哪些品阶的宝物？',
        'yongle_auto_allow_common': '允许普通及以下品阶。',
        'yongle_auto_allow_masterwork': '允许精良及以下品阶。',
        'yongle_auto_allow_famed': '允许名作及以下品阶。',
        'yongle_auto_allow_illustrious': '允许卓越及以下品阶。',
        'yongle_auto_start': '开始自动编撰',
        'yongle_auto_stop': '停止自动编撰',
        'yongle_auto_threshold_open': "编撰者：[ROOT.Char.Custom('yongle_auto_threshold_status')]",
        'yongle_auto_threshold_title': '自动编撰 · 选择编撰者',
        'yongle_auto_threshold_desc': '你可以始终亲自编撰，或只在持有金币低于所选阈值时亲自编撰。亲自考订无需酬金，仍按正常成功率判定。',
        'yongle_auto_threshold_always_self': '始终自己编撰',
        'yongle_auto_threshold_disable': '无阈值',
        'yongle_auto_back_artifact': '返回宝物设置',
        'yongle_auto_threshold_status_set': "低于 [ROOT.Char.MakeScope.Var('yongle_auto_self_threshold').GetValue|0] 金币",
        'yongle_auto_threshold_status_off': '无阈值',
        'yongle_auto_status_off': '已停止',
        'yongle_auto_status_common': '普通及以下',
        'yongle_auto_status_masterwork': '精良及以下',
        'yongle_auto_status_famed': '名作及以下',
        'yongle_auto_status_illustrious': '卓越及以下',
        'yongle_auto_interval_none': '',
        'yongle_auto_progress_working': '正在自动编录。',
        'yongle_auto_progress_manual': '等待当前手动编录结束。',
        'yongle_auto_progress_cooldown': '等待休整结束。',
        'yongle_auto_progress_no_artifact': '暂无符合所选品阶的宝物。',
        'yongle_auto_progress_ready': '已安排，等待接单。',
        'yongle_auto_interval_date': "下次自动编撰：#V [GetCurrentDateWithDiff( GetVarTimeRemaining( GetPlayer.MakeScope, 'yongle_auto_next_allowed') )]#!",
        'yongle_auto_no_funds_title': '永乐大典 · 经费不足',
        'yongle_auto_no_funds_desc': '书吏来报，眼下已凑不齐二十金币，自动编撰的安排只得停下。',
        'yongle_auto_no_funds_confirm': '知道了。',
        'yongle_auto_success_title': '永乐大典 · 考订通过',
        'yongle_auto_success_desc': '[yongle_scholar.GetTitledFirstName]的考订通过，已开始编撰。',
        'yongle_auto_failure_title': '永乐大典 · 考订失败',
        'yongle_auto_failure_desc': '[yongle_scholar.GetTitledFirstName]此次考订失败。',
    })
    en.update({
        'yongle_auto_decision': 'Yongle Encyclopedia: Automatic Compilation',
        'yongle_auto_requires_book': 'Own the Yongle Encyclopedia',
        'yongle_auto_settings_effect': 'Choose the maximum rarity for automatic compilation, or stop it.',
        'yongle_auto_decision_desc': r"Delegate artifact recording.\n\nCurrent setting: [GetPlayer.Custom('yongle_auto_status')]\n[GetPlayer.Custom('yongle_auto_progress')]\n[GetPlayer.Custom('yongle_auto_interval_status')]",
        'yongle_auto_decision_tooltip': 'Set the rarity limit for automatic compilation',
        'yongle_auto_decision_confirm': 'Configure Automatic Compilation',
        'yongle_auto_settings_title': 'Automatic Compilation',
        'yongle_auto_settings_desc': 'Set the rarity limit and compilation policy for artifacts.',
        'yongle_auto_rarity_open': "Rarity Limit: [ROOT.Char.Custom('yongle_auto_rarity_status')]",
        'yongle_auto_rarity_unset': 'Not Set',
        'yongle_auto_artifact_notices': "[ROOT.Char.Custom('yongle_auto_artifact_notice_status')]",
        'yongle_auto_notices_on': 'Notifications: Show',
        'yongle_auto_notices_off': 'Notifications: Hide',
        'yongle_auto_rarity_title': 'Automatic Compilation: Rarity Limit',
        'yongle_auto_rarity_desc': 'Which artifact rarities may be recorded automatically?',
        'yongle_auto_allow_common': 'Allow Common and below.',
        'yongle_auto_allow_masterwork': 'Allow Masterwork and below.',
        'yongle_auto_allow_famed': 'Allow Famed and below.',
        'yongle_auto_allow_illustrious': 'Allow Illustrious and below.',
        'yongle_auto_start': 'Start Automatic Compilation',
        'yongle_auto_stop': 'Stop Automatic Compilation',
        'yongle_auto_threshold_open': "Compiler: [ROOT.Char.Custom('yongle_auto_threshold_status')]",
        'yongle_auto_threshold_title': 'Automatic Compilation: Choose a Compiler',
        'yongle_auto_threshold_desc': 'Compile artifacts yourself every time or only when your gold falls below the selected threshold. Reviewing an artifact yourself costs no gold and uses the usual chance of success.',
        'yongle_auto_threshold_always_self': 'Always Compile Personally',
        'yongle_auto_threshold_disable': 'No Threshold',
        'yongle_auto_back_artifact': 'Back to Artifact Settings',
        'yongle_auto_threshold_status_set': "Below [ROOT.Char.MakeScope.Var('yongle_auto_self_threshold').GetValue|0] Gold",
        'yongle_auto_threshold_status_off': 'No Threshold',
        'yongle_auto_status_off': 'Stopped',
        'yongle_auto_status_common': 'Common and below',
        'yongle_auto_status_masterwork': 'Masterwork and below',
        'yongle_auto_status_famed': 'Famed and below',
        'yongle_auto_status_illustrious': 'Illustrious and below',
        'yongle_auto_interval_none': '',
        'yongle_auto_progress_working': 'Automatic recording is in progress.',
        'yongle_auto_progress_manual': 'Waiting for the current manual recording to finish.',
        'yongle_auto_progress_cooldown': 'Waiting for the rest period to end.',
        'yongle_auto_progress_no_artifact': 'No eligible artifact within the selected rarity limit.',
        'yongle_auto_progress_ready': 'Scheduled; waiting to accept a commission.',
        'yongle_auto_interval_date': "Next automatic commission: #V [GetCurrentDateWithDiff( GetVarTimeRemaining( GetPlayer.MakeScope, 'yongle_auto_next_allowed') )]#!",
        'yongle_auto_no_funds_title': 'Insufficient Funds',
        'yongle_auto_no_funds_desc': 'The clerks cannot raise the twenty gold required. Automatic compilation has stopped.',
        'yongle_auto_no_funds_confirm': 'Understood.',
        'yongle_auto_success_title': 'Research Successful',
        'yongle_auto_success_desc': '[yongle_scholar.GetTitledFirstName] passed the research challenge. Compilation has begun.',
        'yongle_auto_failure_title': 'Research Failed',
        'yongle_auto_failure_desc': '[yongle_scholar.GetTitledFirstName] failed this research attempt.',
    })
