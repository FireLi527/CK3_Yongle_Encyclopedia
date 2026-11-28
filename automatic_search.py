"""Finite, persistent automatic helper queue; best eligible scholar first."""
AUTO_SEARCH_EFFECTS = '''
yongle_auto_queue_candidate_effect = {
    if = {
        limit = { is_alive = yes is_adult = yes is_imprisoned = no NOT = { has_trait = incapable } }
        save_scope_as = yongle_auto_candidate
        scope:yongle_owner = {
            add_to_variable_list = { name = yongle_auto_snapshot target = scope:yongle_auto_candidate }
        }
    }
}
yongle_auto_set_search_deadline_effect = {
    remove_character_flag = yongle_research_busy
    add_character_flag = { flag = yongle_research_busy days = yongle_auto_search_safety_days }
    set_variable = { name = yongle_research_due value = yes days = yongle_auto_search_days }
}
yongle_auto_begin_search_effect = {
    yongle_auto_restore_job_effect = yes
    if = { limit = { has_character_flag = yongle_auto_self_research } }
    else_if = {
        limit = { yongle_auto_force_self_trigger = yes }
        yongle_auto_begin_self_research_effect = yes
    }
    else_if = {
        limit = { yongle_auto_continue_trigger = yes yongle_job_valid_trigger = yes }
        save_scope_as = yongle_owner
        clear_saved_scope = yongle_scholar
        remove_variable = yongle_auto_selected_scholar
        clear_variable_list = yongle_auto_search_queue
        set_variable = { name = yongle_auto_candidates_left value = 0 }
        set_variable = { name = yongle_auto_search_version value = 3 }
        remove_variable = yongle_auto_snapshot_fresh_for_job
        if = {
            limit = { NOT = { has_variable = yongle_auto_snapshot_ready } }
            clear_variable_list = yongle_auto_snapshot
            every_courtier_or_guest = { yongle_auto_queue_candidate_effect = yes }
            every_vassal_or_below = {
                yongle_auto_queue_candidate_effect = yes
                every_courtier_or_guest = { yongle_auto_queue_candidate_effect = yes }
            }
            set_variable = { name = yongle_auto_snapshot_ready value = yes }
            set_variable = { name = yongle_auto_snapshot_fresh_for_job value = yes }
            debug_log = "YONGLE AUTO: captured candidate snapshot"
        }
        every_in_list = {
            variable = yongle_auto_snapshot
            save_scope_as = yongle_auto_candidate
            scope:yongle_owner = {
                add_to_variable_list = { name = yongle_auto_search_queue target = scope:yongle_auto_candidate }
                change_variable = { name = yongle_auto_candidates_left add = 1 }
            }
        }
        yongle_auto_set_search_deadline_effect = yes
        yongle_auto_scan_batch_effect = yes
    }
    else = { yongle_auto_cancel_effect = yes }
}
yongle_auto_resume_search_effect = {
    yongle_auto_restore_job_effect = yes
    if = { limit = { has_character_flag = yongle_auto_self_research } }
    else_if = {
        limit = { NOT = { has_variable = yongle_auto_search_version } }
        # An old save may already have a .0101 callback in flight. Replace its
        # transient lists once, without touching a manually initiated job.
        yongle_auto_begin_search_effect = yes
    }
    else = { yongle_auto_scan_batch_effect = yes }
}
yongle_auto_scan_batch_effect = {
    yongle_auto_restore_job_effect = yes
    if = {
        limit = { yongle_auto_force_self_trigger = yes }
        yongle_auto_begin_self_research_effect = yes
    }
    else_if = {
        limit = { yongle_auto_job_trigger = yes yongle_auto_continue_trigger = yes yongle_job_valid_trigger = yes }
        save_scope_as = yongle_owner
        clear_saved_scope = yongle_scholar
        remove_variable = yongle_auto_selected_scholar
        ordered_in_list = {
            variable = yongle_auto_search_queue
            order_by = learning
            max = 32
            check_range_bounds = no
            if = {
                limit = { scope:yongle_owner = { NOT = { exists = var:yongle_auto_selected_scholar } } }
                save_scope_as = yongle_auto_candidate
                scope:yongle_owner = {
                    remove_list_variable = { name = yongle_auto_search_queue target = scope:yongle_auto_candidate }
                    change_variable = { name = yongle_auto_candidates_left subtract = 1 }
                }
                save_scope_as = yongle_scholar
                # Include the same location/ownership qualification as payment,
                # so an unusable top candidate cannot restart the whole search.
                if = {
                    limit = { NOT = { scope:yongle_owner = { yongle_helper_still_valid_trigger = yes } } }
                    clear_saved_scope = yongle_scholar
                }
                else = {
                    scope:yongle_owner = {
                        set_variable = { name = yongle_auto_selected_scholar value = scope:yongle_scholar }
                    }
                }
            }
        }
        var:yongle_auto_selected_scholar ?= { save_scope_as = yongle_scholar }
        if = {
            limit = { exists = scope:yongle_scholar }
            debug_log = "YONGLE AUTO: highest eligible helper found; arranging contact"
            remove_character_flag = yongle_research_busy
            add_character_flag = { flag = yongle_research_busy days = 30 }
            if = {
                limit = { scope:yongle_scholar = { court_owner = scope:yongle_owner } }
                set_variable = { name = yongle_research_due value = yes days = 2 }
                trigger_event = { id = yongle_auto.0102 days = 2 }
            }
            else = {
                set_variable = { name = yongle_research_due value = yes days = 5 }
                trigger_event = { id = yongle_auto.0102 days = 5 }
            }
        }
        else_if = {
            limit = { any_in_list = { variable = yongle_auto_search_queue always = yes } }
            debug_log = "YONGLE AUTO: checked next 32 helpers; queue advanced"
            # Keep the deadline set at collection. Do not move it to tomorrow
            # on each batch, and never rebuild/re-add already checked people.
            trigger_event = { id = yongle_auto.0101 days = 1 }
        }
        else = {
            debug_log = "YONGLE AUTO: helper queue exhausted; no eligible helper"
            yongle_auto_snapshot_exhausted_effect = yes
        }
    }
    else = { yongle_auto_cancel_effect = yes }
}
yongle_auto_next_candidate_effect = {
    if = {
        limit = { NOT = { has_variable = yongle_auto_search_version } }
        yongle_auto_begin_search_effect = yes
    }
    else_if = {
        limit = { any_in_list = { variable = yongle_auto_search_queue always = yes } }
        debug_log = "YONGLE AUTO: helper became invalid; continuing remaining queue"
        yongle_auto_set_search_deadline_effect = yes
        yongle_auto_scan_batch_effect = yes
    }
    else = { yongle_auto_snapshot_exhausted_effect = yes }
}
yongle_auto_snapshot_exhausted_effect = {
    if = {
        limit = { NOT = { has_variable = yongle_auto_snapshot_fresh_for_job } }
        remove_variable = yongle_auto_snapshot_ready
        yongle_auto_begin_search_effect = yes
    }
    else = { yongle_auto_begin_self_research_effect = yes }
}
yongle_auto_invalidate_snapshot_effect = {
    remove_variable = yongle_auto_snapshot_ready
    clear_variable_list = yongle_auto_snapshot
}
yongle_auto_restore_job_effect = {
    save_scope_as = yongle_owner
    clear_saved_scope = yongle_food
    var:yongle_pending_food ?= { save_scope_as = yongle_food }
    clear_saved_scope = yongle_scholar
    var:yongle_auto_selected_scholar ?= { save_scope_as = yongle_scholar }
    var:yongle_auto_compiler ?= { save_scope_as = yongle_compiler }
}
'''

SEARCH_VALUES = '''
yongle_auto_search_days = {
    value = var:yongle_auto_candidates_left
    divide = 32
    ceiling = yes
    min = 1
}
yongle_auto_search_safety_days = {
    value = yongle_auto_search_days
    add = 30
}
'''
