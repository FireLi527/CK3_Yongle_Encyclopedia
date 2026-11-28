"""Transfer artifact automation settings through the inherited book."""


def write_automatic_inheritance(write):
    write('common/on_action/yongle_auto_inheritance.txt', '''
on_death = { on_actions = { yongle_auto_before_succession } }
yongle_auto_before_succession = {
    trigger = {
        is_ai = no
        NOT = { yongle_is_archive_keeper_trigger = yes }
        OR = {
            has_variable = yongle_auto_rarity_setting
            has_variable = yongle_auto_max_rarity
            has_variable = yongle_auto_self_threshold
            has_character_flag = yongle_auto_always_self
            has_character_flag = yongle_auto_artifact_notices_muted
        }
    }
    effect = {
        every_character_artifact = {
            limit = { has_variable = yongle_is_encyclopedia }
            set_variable = { name = yongle_auto_inheritance_from value = root }
            remove_variable = yongle_auto_inherited_running
            remove_variable = yongle_auto_inherited_rarity
            remove_variable = yongle_auto_inherited_always_self
            remove_variable = yongle_auto_inherited_threshold
            remove_variable = yongle_auto_inherited_mute
            if = {
                limit = { root = { has_character_flag = yongle_auto_artifact_notices_muted } }
                set_variable = { name = yongle_auto_inherited_mute value = 1 }
            }
            if = {
                limit = { root = { has_variable = yongle_auto_max_rarity } }
                set_variable = { name = yongle_auto_inherited_rarity value = root.var:yongle_auto_max_rarity }
                set_variable = { name = yongle_auto_inherited_running value = yes }
            }
            else_if = {
                limit = { root = { has_variable = yongle_auto_rarity_setting } }
                set_variable = { name = yongle_auto_inherited_rarity value = root.var:yongle_auto_rarity_setting }
            }
            if = {
                limit = { root = { has_character_flag = yongle_auto_always_self } }
                set_variable = { name = yongle_auto_inherited_always_self value = yes }
            }
            else_if = {
                limit = { root = { has_variable = yongle_auto_self_threshold } }
                set_variable = { name = yongle_auto_inherited_threshold value = root.var:yongle_auto_self_threshold }
            }
        }
    }
}

on_artifact_changed_owner = { on_actions = { yongle_auto_book_inherited } }
yongle_auto_book_inherited = {
    trigger = {
        has_variable = yongle_is_encyclopedia
        exists = scope:old_owner
        exists = scope:owner
        artifact_owner = scope:owner
        scope:owner = { is_alive = yes NOT = { yongle_is_archive_keeper_trigger = yes } }
        trigger_if = {
            limit = { has_variable = yongle_auto_inheritance_from }
            var:yongle_auto_inheritance_from = scope:old_owner
        }
        trigger_else = { always = no }
    }
    effect = {
        scope:owner = {
            remove_variable = yongle_auto_rarity_setting
            remove_variable = yongle_auto_max_rarity
            remove_character_flag = yongle_auto_tick_queued
            remove_variable = yongle_auto_self_threshold
            remove_character_flag = yongle_auto_always_self
            remove_character_flag = yongle_auto_artifact_notices_muted
            if = {
                limit = { root = { has_variable = yongle_auto_inherited_mute } }
                if = {
                    limit = { root.var:yongle_auto_inherited_mute = 1 }
                    add_character_flag = yongle_auto_artifact_notices_muted
                }
            }
            if = {
                limit = { root = { has_variable = yongle_auto_inherited_rarity } }
                set_variable = { name = yongle_auto_rarity_setting value = root.var:yongle_auto_inherited_rarity }
                if = {
                    limit = { root = { has_variable = yongle_auto_inherited_running } }
                    set_variable = { name = yongle_auto_max_rarity value = root.var:yongle_auto_inherited_rarity }
                    # The heir may still be AI during the transfer. The scheduler
                    # checks player control on the following day.
                    trigger_event = { id = yongle_auto.0004 days = 1 }
                }
            }
            if = {
                limit = { root = { has_variable = yongle_auto_inherited_always_self } }
                add_character_flag = yongle_auto_always_self
            }
            else_if = {
                limit = { root = { has_variable = yongle_auto_inherited_threshold } }
                set_variable = { name = yongle_auto_self_threshold value = root.var:yongle_auto_inherited_threshold }
            }
        }
        remove_variable = yongle_auto_inheritance_from
        remove_variable = yongle_auto_inherited_running
        remove_variable = yongle_auto_inherited_rarity
        remove_variable = yongle_auto_inherited_always_self
        remove_variable = yongle_auto_inherited_threshold
        remove_variable = yongle_auto_inherited_mute
    }
}
''', True)
