"""Free unique event regiment; artifact-owned state survives player succession."""
from war_callbacks import render_rebel_callbacks, render_rebel_events


def write_world_army(write, zh, en):
    from localization_layout import LAYOUT
    keys = []

    def loc(key, chinese, english):
        zh[key] = chinese
        en[key] = english
        keys.append(key)

    _write_host_unit(write, loc)
    _write_host_lifecycle(write)
    _write_host_decisions(write)
    _register_host_text(loc)
    index = next((i for i, entry in enumerate(LAYOUT) if entry[0].startswith('98｜')), len(LAYOUT) - 1)
    LAYOUT.insert(index, ('31｜画中军：召集、遣返、覆没与冷却', [('决议、效果与右侧消息', ' '.join(keys))]))



def _write_host_unit(write, loc):
    write('common/men_at_arms_types/yongle_painted_host.txt', '''
yongle_painted_host = {
    type = heavy_infantry
    icon = heavy_infantry
    special_recruit_only = yes
    damage = 32
    toughness = 24
    pursuit = 0
    screen = 10
    stack = 100
    buy_cost = { gold = 0 }
    low_maintenance_cost = { gold = 0 }
    high_maintenance_cost = { gold = 0 }
    provision_cost = 0
    allowed_in_hired_troops = no
    ai_quality = { value = 0 }
}
''', True)
    loc('yongle_painted_host', '画中人', 'Painted People')
    loc('yongle_painted_host_flavor', '书页中的人影，奉持书者之命出画。', 'Figures from the pages, called forth by the keeper of the book.')
    write('common/script_values/yongle_world_army_values.txt', '''
yongle_world_host_living_soldiers = {
    value = 0
    every_maa_regiment = {
        limit = { is_maa_type = yongle_painted_host }
        add = maa_current_troops_count
    }
}
yongle_world_cooldown_duration = { value = scope:yongle_world_cooldown_length }

yongle_world_cooldown_remaining = {
    value = 0
    if = {
        limit = { has_variable = yongle_world_cooldown_until }
        value = var:yongle_world_cooldown_until
        subtract = current_date
        min = 0
        floor = yes
    }
}
''', True)


def _write_host_lifecycle(write):
    write('common/scripted_effects/yongle_world_army_effects.txt', '''
# Artifact root. At most one queued watcher per surviving book object.
yongle_world_start_watch_effect = {
    if = {
        limit = {
            NOT = { has_variable = yongle_world_watch_queued }
            OR = { has_variable = yongle_world_host_active has_variable = yongle_world_cooldown_until }
        }
        set_variable = { name = yongle_world_watch_queued value = yes }
        trigger_event = { id = yongle_world.0090 days = 1 }
    }
}

# Artifact root. Commit cooldown and modifiers only after the host has ended.
yongle_world_end_host_effect = {
    save_scope_as = yongle_world_book
    var:yongle_world_host_owner ?= {
        every_maa_regiment = {
            limit = { is_maa_type = yongle_painted_host }
            destroy_maa_regiment = yes
        }
    }
    remove_variable = yongle_world_host_active
    remove_variable = yongle_world_host_roster_count
    remove_variable = yongle_world_host_owner
    remove_variable = yongle_world_ever_raised
    set_variable = { name = yongle_world_cooldown_days value = scope:yongle_world_cooldown_length }
    set_variable = { name = yongle_world_cooldown_until value = { value = current_date add = scope:yongle_world_cooldown_length } }
    set_variable = { name = yongle_world_cooldown_due value = yes days = yongle_world_cooldown_duration }
    yongle_world_refresh_modifiers_effect = yes
    yongle_world_start_watch_effect = yes
}

# Character root. The source count is captured once; later arrivals stay in the book.
yongle_world_summon_host_effect = {
    if = {
        limit = {
            yongle_world_has_book_trigger = yes
            NOT = { yongle_is_archive_keeper_trigger = yes }
            NOT = { any_maa_regiment = { is_maa_type = yongle_painted_host } }
        }
        yongle_find_or_create_effect = yes
        scope:yongle_current = { save_scope_as = yongle_world_book }
        if = {
            limit = {
                scope:yongle_world_book = {
                    var:yongle_world_people_count > 0
                    NOT = { has_variable = yongle_world_host_active }
                    yongle_world_cooldown_remaining <= 0
                }
            }
            save_scope_as = yongle_world_host_owner
            scope:yongle_world_book = {
                remove_variable = yongle_world_cooldown_days
                remove_variable = yongle_world_cooldown_due
                remove_variable = yongle_world_cooldown_until
                # This deployment's roster is immutable; later entries belong
                # to the book and participate only in the next deployment.
                set_variable = { name = yongle_world_host_roster_count value = var:yongle_world_people_count }
                set_variable = { name = yongle_world_host_active value = yes }
                set_variable = { name = yongle_world_host_owner value = scope:yongle_world_host_owner }
                set_variable = { name = yongle_world_deployed_rewards_restored value = yes }
            }
            spawn_army = {
                men_at_arms = { type = yongle_painted_host men = scope:yongle_world_book.var:yongle_world_host_roster_count }
                location = root.location
                inheritable = no
                uses_supply = yes
                name = yongle_world_host_name
            }
            scope:yongle_world_book = { yongle_world_start_watch_effect = yes }
            send_interface_message = {
                type = yongle_notice_message
                title = yongle_world_host_summoned_title
                desc = yongle_world_host_summoned_desc
                right_icon = scope:yongle_world_book
            }
        }
    }
}

# Character root; explicit recall always counts as a one-year dismissal.
yongle_world_recall_host_effect = {
    yongle_find_or_create_effect = yes
    scope:yongle_current = {
        if = {
            limit = { has_variable = yongle_world_host_active }
            save_scope_value_as = { name = yongle_world_cooldown_length value = 365 }
            yongle_world_end_host_effect = yes
        }
    }
}
''', True)
    write('events/yongle_world_army_events.txt', '''
namespace = yongle_world

# This is an artifact event; it must not be given a character-root keeper gate.
yongle_world.0090 = {
    scope = artifact
    hidden = yes
    immediate = {
        save_scope_as = yongle_world_book
        remove_variable = yongle_world_watch_queued
        if = {
            limit = {
                has_variable = yongle_world_host_active
                NOT = { has_variable = yongle_world_deployed_rewards_restored }
            }
            yongle_world_prepare_book_effect = yes
        }
        if = {
            limit = { has_variable = yongle_world_cooldown_until }
            set_variable = { name = yongle_world_cooldown_days value = yongle_world_cooldown_remaining }
            if = {
                limit = { var:yongle_world_cooldown_days <= 0 }
                remove_variable = yongle_world_cooldown_days
                remove_variable = yongle_world_cooldown_due
                remove_variable = yongle_world_cooldown_until
            }
        }
        if = {
            limit = { has_variable = yongle_world_host_active }
            clear_saved_scope = yongle_world_watched_owner
            var:yongle_world_host_owner ?= { save_scope_as = yongle_world_watched_owner }
            if = {
                limit = {
                    OR = {
                        NOT = { exists = scope:yongle_world_watched_owner }
                        scope:yongle_world_watched_owner ?= {
                            trigger_if = {
                            limit = { is_alive = yes }
                            OR = {
                                NOT = { any_maa_regiment = { is_maa_type = yongle_painted_host } }
                                AND = {
                                    scope:yongle_world_book = { has_variable = yongle_world_ever_raised }
                                    yongle_world_host_living_soldiers <= 0
                                }
                            }
                            }
                            trigger_else = { always = yes }
                        }
                    }
                }
                save_scope_value_as = { name = yongle_world_cooldown_length value = 1095 }
                yongle_world_end_host_effect = yes
                artifact_owner ?= {
                    send_interface_message = { type = yongle_failure_message title = yongle_world_host_wiped_title desc = yongle_world_host_wiped_desc right_icon = scope:yongle_world_book }
                }
            }
            else_if = {
                limit = { scope:yongle_world_watched_owner = { any_maa_regiment = { is_maa_type = yongle_painted_host is_raised = yes } } }
                set_variable = { name = yongle_world_ever_raised value = yes }
            }
            else_if = {
                limit = { has_variable = yongle_world_ever_raised }
                save_scope_value_as = { name = yongle_world_cooldown_length value = 365 }
                yongle_world_end_host_effect = yes
                artifact_owner ?= {
                    send_interface_message = { type = yongle_notice_message title = yongle_world_host_recalled_title desc = yongle_world_host_recalled_desc right_icon = scope:yongle_world_book }
                }
            }
        }
        yongle_world_start_watch_effect = yes
    }
}
''', True)
    write('common/on_action/yongle_world_on_actions.txt', '''
# Append unique children, preserving all native on-action effects.
on_artifact_changed_owner = { on_actions = { yongle_world_book_changed_owner } }
yongle_world_book_changed_owner = {
    trigger = { has_variable = yongle_is_encyclopedia has_variable = yongle_world_people_count }
    effect = {
        artifact_owner ?= { set_variable = { name = yongle_display_book value = root } }
        if = {
            limit = { has_variable = yongle_world_host_active }
            save_scope_as = yongle_world_transferred_book
            if = {
                limit = {
                    exists = var:yongle_world_host_owner
                    var:yongle_world_host_owner = { is_alive = yes NOT = { yongle_is_archive_keeper_trigger = yes } }
                }
                var:yongle_world_host_owner = {
                    # A reset targeted at the now-transferred book lost custody.
                    if = {
                        limit = { has_variable = yongle_reset_pending_book var:yongle_reset_pending_book = scope:yongle_world_transferred_book }
                        yongle_world_finish_cleanup_request_effect = yes
                    }
                    if = {
                        limit = { NOT = { has_variable = yongle_world_cleanup_pending } }
                        yongle_world_begin_normal_cleanup_effect = yes
                    }
                    if = {
                        limit = { NOT = { any_in_list = { variable = yongle_world_cleanup_books this = scope:yongle_world_transferred_book } } }
                        add_to_variable_list = { name = yongle_world_cleanup_books target = scope:yongle_world_transferred_book }
                    }
                }
            }
            else = {
                # Non-inheritable event troops vanish with a deceased owner.
                save_scope_value_as = { name = yongle_world_cooldown_length value = 365 }
                yongle_world_end_host_effect = yes
            }
        }
        yongle_world_start_watch_effect = yes
    }
}
''' + render_rebel_callbacks() + '''
''', True)
    write('events/yongle_war_history_events.txt', render_rebel_events(), True)


def _write_host_decisions(write):
    write('common/decisions/yongle_world_army_decisions.txt', '''
yongle_world_summon_host_decision = {
    picture = { reference = "gfx/interface/illustrations/decisions/decision_smith.dds" }
    desc = yongle_world_summon_host_decision_desc
    selection_tooltip = yongle_world_summon_host_decision_tooltip
    confirm_text = yongle_world_summon_host_decision_confirm
    is_shown = { is_ai = no is_alive = yes yongle_world_has_book_trigger = yes NOT = { yongle_is_archive_keeper_trigger = yes } }
    is_valid = {
        custom_description = {
            text = yongle_world_requires_people
            any_character_artifact = { has_variable = yongle_is_encyclopedia has_variable = yongle_world_people_count var:yongle_world_people_count > 0 }
        }
        custom_description = {
            text = yongle_world_requires_no_host
            NOT = { any_maa_regiment = { is_maa_type = yongle_painted_host } }
            NOT = { any_character_artifact = { has_variable = yongle_is_encyclopedia has_variable = yongle_world_host_active } }
        }
        custom_description = {
            text = yongle_world_requires_rest
            NOT = { any_character_artifact = { has_variable = yongle_is_encyclopedia yongle_world_cooldown_remaining > 0 } }
        }
    }
    effect = { hidden_effect = { yongle_world_summon_host_effect = yes } }
    ai_check_interval = 0
}
yongle_world_recall_host_decision = {
    picture = { reference = "gfx/interface/illustrations/decisions/decision_smith.dds" }
    desc = yongle_world_recall_host_decision_desc
    selection_tooltip = yongle_world_recall_host_decision_tooltip
    confirm_text = yongle_world_recall_host_decision_confirm
    is_shown = {
        is_ai = no is_alive = yes
        NOT = { yongle_is_archive_keeper_trigger = yes }
        any_character_artifact = { has_variable = yongle_is_encyclopedia has_variable = yongle_world_host_active }
    }
    is_valid = { always = yes }
    effect = { custom_tooltip = yongle_world_recall_effect_tt hidden_effect = { yongle_world_recall_host_effect = yes } }
    ai_check_interval = 0
}
''', True)


def _register_host_text(loc):
    loc('yongle_world_host_name', '画中军', 'Host of the Painted World')
    loc('yongle_world_summon_host_decision', '召集画中军', 'Summon the Painted Host')
    loc('yongle_world_summon_host_decision_desc', r"按人物卷中的人数召集画中军。\n\n[GetPlayer.MakeScope.Var('yongle_display_book').Artifact.Custom('yongle_world_book_status')]", r"Call forth one soldier for every recorded person.\n\n[GetPlayer.MakeScope.Var('yongle_display_book').Artifact.Custom('yongle_world_book_status')]")
    loc('yongle_world_summon_host_decision_tooltip', r"免费召集画中人。\n\n[GetPlayer.MakeScope.Var('yongle_display_book').Artifact.Custom('yongle_world_book_status')]", r"Summon the host for free.\n\n[GetPlayer.MakeScope.Var('yongle_display_book').Artifact.Custom('yongle_world_book_status')]")
    loc('yongle_world_requires_people', '人物卷中至少有一人。', 'At least one person is recorded.')
    loc('yongle_world_requires_no_host', '没有尚存的画中军。', 'No painted host remains outside the book.')
    loc('yongle_world_requires_rest', '画中军已结束休整。', 'The painted host has finished resting.')
    loc('yongle_world_summon_host_decision_confirm', '令其出画', 'Call them forth')
    loc('yongle_world_recall_host_decision', '遣返画中军', 'Recall the Painted Host')
    loc('yongle_world_recall_host_decision_desc', '收起军令，令画中人重归书页。', 'Withdraw the order and return the painted people to the pages.')
    loc('yongle_world_recall_host_decision_tooltip', '遣返画中军，召集冷却一年', 'Recall the host and begin a one-year cooldown')
    loc('yongle_world_recall_host_decision_confirm', '令其归画', 'Return them to the painting')
    loc('yongle_world_recall_effect_tt', '遣返画中军。一年内不能再次召集。', 'Remove the painted host. It cannot be summoned again for one year.')
    loc('yongle_world_host_summoned_title', '画中军 · 出画', 'Painted Host Summoned')
    loc('yongle_world_host_summoned_desc', '画中军已召集，可在军事界面集结。人物卷的馈赠暂时沉寂。', 'The painted people have answered. Their passive gifts fall silent.')
    loc('yongle_world_host_failed_title', '画中军 · 未能出画', 'The Painted Host Could Not Form')
    loc('yongle_world_host_failed_desc', '此处未能召集画中军。人物修正已恢复，可换一处地点重试。', 'No host could form here. Passive effects have been restored; try another location.')
    loc('yongle_world_host_recalled_title', '画中军 · 归画', 'Painted Host Recalled')
    loc('yongle_world_host_recalled_desc', '画中军已解散归画。人物修正恢复，休整一年。', 'The host has returned. Passive effects resume; the host rests for one year.')
    loc('yongle_world_host_wiped_title', '画中军 · 覆没', 'Painted Host Destroyed')
    loc('yongle_world_host_wiped_desc', '画中军已全军覆没。人物修正恢复，三年后方可再次召集。', 'The host is destroyed. Passive effects resume; it may be summoned again after three years.')
