"""Host recall: collect real targets, delete, verify, then commit book state.

The UI may deliver scopes after the decision's effect has completed. A bounded
wait tolerates that delay; an empty enumeration is never evidence of success.
"""


def write_host_cleanup(write):
    write('common/scripted_effects/yongle_host_cleanup.txt', '''
# Regiment root. UI registration and map traversal share this deduplicated set.
yongle_world_collect_host_regiment_effect = {
    if = {
        limit = { is_maa_type = yongle_painted_host }
        save_scope_as = yongle_world_cleanup_candidate
        scope:yongle_world_cleanup_requester = {
            if = {
                limit = { NOT = { any_in_list = { variable = yongle_world_cleanup_targets this = scope:yongle_world_cleanup_candidate } } }
                add_to_variable_list = { name = yongle_world_cleanup_targets target = scope:yongle_world_cleanup_candidate }
                change_variable = { name = yongle_world_cleanup_count add = 1 }
            }
        }
    }
}

# Character root. No deletion or state reset during discovery.
yongle_world_collect_owned_host_effect = {
    save_scope_as = yongle_world_cleanup_owner
    every_in_list = {
        variable = yongle_world_owned_event_regiments
        limit = { is_maa_type = yongle_painted_host }
        yongle_world_collect_host_regiment_effect = yes
    }
    every_in_global_list = {
        variable = yongle_world_event_regiments
        limit = { is_maa_type = yongle_painted_host regiment_owner = scope:yongle_world_cleanup_owner }
        yongle_world_collect_host_regiment_effect = yes
    }
    every_army = {
        limit = { army_owner = scope:yongle_world_cleanup_owner }
        every_army_maa_regiment = {
            limit = { is_maa_type = yongle_painted_host }
            yongle_world_collect_host_regiment_effect = yes
        }
    }
    every_maa_regiment = {
        limit = { is_maa_type = yongle_painted_host }
        yongle_world_collect_host_regiment_effect = yes
    }
}

yongle_world_collect_cleanup_targets_effect = {
    if = {
        limit = { var:yongle_world_cleanup_pending = 2 }
        every_living_character = {
            limit = { NOT = { yongle_is_archive_keeper_trigger = yes } }
            yongle_world_collect_owned_host_effect = yes
        }
        every_in_global_list = {
            variable = yongle_world_event_regiments
            limit = { is_maa_type = yongle_painted_host }
            yongle_world_collect_host_regiment_effect = yes
        }
    }
    else = { yongle_world_collect_owned_host_effect = yes }
}

# Regiment root. Retain cleanup_targets until the separate verification event.
yongle_world_destroy_host_regiment_effect = {
    if = {
        limit = { is_maa_type = yongle_painted_host }
        remove_list_global_variable = { name = yongle_world_event_regiments target = this }
        destroy_maa_regiment = yes
    }
}

# Character root. Called only after verified deletion of a nonempty target set.
yongle_world_commit_host_cleanup_effect = {
    if = {
        limit = { var:yongle_world_cleanup_pending = 2 }
        every_living_character = {
            limit = { NOT = { yongle_is_archive_keeper_trigger = yes } }
            clear_variable_list = yongle_world_owned_event_regiments
            every_character_artifact = {
                limit = { has_variable = yongle_is_encyclopedia }
                remove_variable = yongle_world_host_active
                remove_variable = yongle_world_host_roster_count
                remove_variable = yongle_world_host_owner
                remove_variable = yongle_world_ever_raised
                remove_variable = yongle_world_registry_ready
                remove_variable = yongle_world_cooldown_until
                remove_variable = yongle_world_cooldown_days
                remove_variable = yongle_world_cooldown_due
                yongle_world_refresh_modifiers_effect = yes
            }
        }
        clear_global_variable_list = yongle_world_event_regiments
    }
    else_if = {
        limit = { var:yongle_world_cleanup_pending = 3 yongle_reset_pending_book_valid_trigger = yes }
        clear_variable_list = yongle_world_owned_event_regiments
        var:yongle_reset_pending_book = { yongle_reset_world_effect = yes }
    }
    else = {
        clear_variable_list = yongle_world_owned_event_regiments
        every_in_list = {
            variable = yongle_world_cleanup_books
            limit = { has_variable = yongle_is_encyclopedia }
            save_scope_value_as = { name = yongle_world_cooldown_length value = 365 }
            yongle_world_end_host_effect = yes
        }
    }
}

yongle_world_finish_cleanup_request_effect = {
    remove_variable = yongle_reset_pending_book
    remove_variable = yongle_world_cleanup_pending
    remove_variable = yongle_world_cleanup_waits
    clear_variable_list = yongle_world_cleanup_targets
    clear_variable_list = yongle_world_cleanup_books
}

yongle_world_begin_normal_cleanup_effect = {
    set_variable = { name = yongle_world_cleanup_pending value = 1 }
    yongle_world_begin_cleanup_request_effect = yes
}

yongle_world_begin_debug_cleanup_effect = {
    set_variable = { name = yongle_world_cleanup_pending value = 2 }
    yongle_world_begin_cleanup_request_effect = yes
}

yongle_world_begin_cleanup_request_effect = {
    debug_log = "YONGLE_WORLD cleanup: request started"
    save_scope_as = yongle_world_cleanup_requester
    if = { limit = { NOT = { has_variable = yongle_world_cleanup_generation } } set_variable = { name = yongle_world_cleanup_generation value = 0 } }
    change_variable = { name = yongle_world_cleanup_generation add = 1 }
    # Tooltip evaluation does not commit the initialization above.
    if = {
        limit = { has_variable = yongle_world_cleanup_generation }
        save_scope_value_as = { name = yongle_world_cleanup_ticket value = var:yongle_world_cleanup_generation }
        set_variable = { name = yongle_world_cleanup_count value = 0 }
        set_variable = { name = yongle_world_cleanup_waits value = 0 }
        clear_variable_list = yongle_world_cleanup_targets
        clear_variable_list = yongle_world_cleanup_books
        every_character_artifact = {
            limit = {
                has_variable = yongle_is_encyclopedia
                has_variable = yongle_world_host_active
                exists = var:yongle_world_host_owner
                var:yongle_world_host_owner = scope:yongle_world_cleanup_requester
            }
            save_scope_as = yongle_world_cleanup_linked_book
            scope:yongle_world_cleanup_requester = { add_to_variable_list = { name = yongle_world_cleanup_books target = scope:yongle_world_cleanup_linked_book } }
        }
        if = { limit = { is_ai = no } open_view_data = { view = military player = this } }
        trigger_event = { id = yongle_world.0091 days = 1 }
    }
}

# Artifact root during form conversion. Keep asynchronous transactions linked
# to the replacement book rather than the about-to-be-destroyed source object.
yongle_world_relink_cleanup_book_effect = {
    if = {
        limit = { exists = scope:yongle_form_source exists = var:yongle_world_host_owner }
        save_scope_as = yongle_world_cleanup_linked_book
        var:yongle_world_host_owner = {
            if = {
                limit = { is_alive = yes NOT = { yongle_is_archive_keeper_trigger = yes } has_variable = yongle_world_cleanup_pending }
                remove_list_variable = { name = yongle_world_cleanup_books target = scope:yongle_form_source }
                if = {
                    limit = { NOT = { any_in_list = { variable = yongle_world_cleanup_books this = scope:yongle_world_cleanup_linked_book } } }
                    add_to_variable_list = { name = yongle_world_cleanup_books target = scope:yongle_world_cleanup_linked_book }
                }
                if = {
                    limit = { has_variable = yongle_reset_pending_book var:yongle_reset_pending_book = scope:yongle_form_source }
                    set_variable = { name = yongle_reset_pending_book value = scope:yongle_world_cleanup_linked_book }
                }
            }
        }
    }
}
''', True)
    write('common/scripted_triggers/yongle_host_cleanup.txt', '''
yongle_world_owned_book_cleanup_busy_trigger = {
    OR = {
        has_variable = yongle_world_cleanup_pending
        any_character_artifact = {
            has_variable = yongle_is_encyclopedia
            trigger_if = {
                limit = { exists = var:yongle_world_host_owner }
                var:yongle_world_host_owner = {
                    trigger_if = {
                        limit = { is_alive = yes }
                        has_variable = yongle_world_cleanup_pending
                    }
                    trigger_else = { always = no }
                }
            }
            trigger_else = { always = no }
        }
    }
}
yongle_world_cleanup_has_remaining_trigger = {
    OR = {
        any_in_list = { variable = yongle_world_cleanup_targets is_maa_type = yongle_painted_host }
        AND = {
            var:yongle_world_cleanup_pending = 1
            yongle_world_has_host_trigger = yes
        }
        AND = {
            var:yongle_world_cleanup_pending = 3
            yongle_world_has_host_trigger = yes
        }
        AND = {
            var:yongle_world_cleanup_pending = 2
            OR = {
                any_in_global_list = { variable = yongle_world_event_regiments is_maa_type = yongle_painted_host }
                any_living_character = {
                    NOT = { yongle_is_archive_keeper_trigger = yes }
                    yongle_world_has_host_trigger = yes
                }
            }
        }
    }
}
''', True)
    write('events/yongle_host_cleanup.txt', '''namespace = yongle_world

# Discovery waits for the native military UI; zero targets cannot commit.
yongle_world.0091 = {
    type = character_event
    hidden = yes
    trigger = {
        has_variable = yongle_world_cleanup_pending
        exists = scope:yongle_world_cleanup_ticket
        var:yongle_world_cleanup_generation = scope:yongle_world_cleanup_ticket
        NOT = { yongle_is_archive_keeper_trigger = yes }
        trigger_if = { limit = { var:yongle_world_cleanup_pending = 3 } yongle_reset_pending_book_valid_trigger = yes }
    }
    on_trigger_fail = { if = { limit = { has_variable = yongle_world_cleanup_pending exists = scope:yongle_world_cleanup_ticket var:yongle_world_cleanup_generation = scope:yongle_world_cleanup_ticket var:yongle_world_cleanup_pending = 3 } yongle_world_finish_cleanup_request_effect = yes } }
    immediate = {
        save_scope_as = yongle_world_cleanup_requester
        yongle_world_collect_cleanup_targets_effect = yes
        if = {
            limit = { var:yongle_world_cleanup_count > 0 }
            every_in_list = {
                variable = yongle_world_cleanup_targets
                limit = { is_maa_type = yongle_painted_host }
                yongle_world_destroy_host_regiment_effect = yes
            }
            trigger_event = { id = yongle_world.0092 days = 1 }
        }
        else_if = {
            limit = { var:yongle_world_cleanup_waits < 7 }
            change_variable = { name = yongle_world_cleanup_waits add = 1 }
            trigger_event = { id = yongle_world.0091 days = 1 }
        }
        else = {
            debug_log = "YONGLE_WORLD cleanup: failed, no registered targets"
            send_interface_message = {
                type = yongle_failure_message
                title = yongle_world_cleanup_failed_title
                desc = yongle_world_cleanup_missing_desc
                right_icon = root
            }
            yongle_world_finish_cleanup_request_effect = yes
        }
    }
}

# Native destruction is asynchronous with UI updates. Verify in another event.
yongle_world.0092 = {
    type = character_event
    hidden = yes
    trigger = {
        has_variable = yongle_world_cleanup_pending
        exists = scope:yongle_world_cleanup_ticket
        var:yongle_world_cleanup_generation = scope:yongle_world_cleanup_ticket
        NOT = { yongle_is_archive_keeper_trigger = yes }
        trigger_if = { limit = { var:yongle_world_cleanup_pending = 3 } yongle_reset_pending_book_valid_trigger = yes }
    }
    on_trigger_fail = { if = { limit = { has_variable = yongle_world_cleanup_pending exists = scope:yongle_world_cleanup_ticket var:yongle_world_cleanup_generation = scope:yongle_world_cleanup_ticket var:yongle_world_cleanup_pending = 3 } yongle_world_finish_cleanup_request_effect = yes } }
    immediate = {
        if = {
            limit = {
                var:yongle_world_cleanup_count > 0
                NOT = { yongle_world_cleanup_has_remaining_trigger = yes }
            }
            yongle_world_commit_host_cleanup_effect = yes
            debug_log = "YONGLE_WORLD cleanup: verified and committed"
            if = {
                limit = { var:yongle_world_cleanup_pending = 3 }
                send_interface_message = {
                    type = yongle_notice_message
                    title = yongle_reset_title
                    desc = yongle_reset_world_done
                    right_icon = var:yongle_reset_pending_book
                }
            }
            else = {
                send_interface_message = {
                    type = yongle_notice_message
                    title = yongle_world_host_recalled_title
                    desc = yongle_world_cleanup_done_desc
                    right_icon = root
                }
            }
        }
        else = {
            debug_log = "YONGLE_WORLD cleanup: failed verification, regiments remain"
            send_interface_message = {
                type = yongle_failure_message
                title = yongle_world_cleanup_failed_title
                desc = yongle_world_cleanup_remaining_desc
                right_icon = root
            }
        }
        yongle_world_finish_cleanup_request_effect = yes
    }
}
''', True)
    write('common/decisions/yongle_host_debug.txt', '''
yongle_world_debug_cleanup_decision = {
    picture = { reference = "gfx/interface/illustrations/decisions/decision_smith.dds" }
    desc = yongle_world_debug_cleanup_decision_desc
    selection_tooltip = yongle_world_debug_cleanup_decision_tooltip
    confirm_text = yongle_world_debug_cleanup_decision_confirm
    is_shown = { is_ai = no is_alive = yes NOT = { yongle_is_archive_keeper_trigger = yes } }
    is_valid = { NOT = { has_variable = yongle_world_cleanup_pending } }
    effect = {
        custom_tooltip = yongle_world_debug_cleanup_decision_tooltip
        hidden_effect = { yongle_world_begin_debug_cleanup_effect = yes }
    }
    ai_check_interval = 0
}
''', True)
