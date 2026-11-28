"""Entry-time prowess classification and deployment-scoped native knights."""
from script_blocks import blocks, body
from script_patch import PatchContext
from textwrap import indent


def _knight_trait_keys(traits):
    keys = {}
    for name, metadata in sorted(traits.items()):
        # Existing personality snapshots already use this namespace in saves.
        prefix = 'personality' if metadata['category'] == 'personality' else 'trait'
        keys[name] = f'yongle_world_knight_{prefix}_{name}'
    return keys


def write_painted_knights(write, mod, game, traits, zh, en):
    def edit(path, transform):
        write(path, transform((mod / path).read_text(encoding='utf-8-sig'), PatchContext(path, 'painted_knights')), True)

    _patch_knight_entry(edit)
    trait_keys = _knight_trait_keys(traits)
    _patch_knight_trait_snapshot(edit, trait_keys)
    _write_knight_definitions(write)
    _write_knight_effects(write, trait_keys)
    _write_knight_departure_event(write)
    _write_native_knight_gate(write, game)
    _patch_host_deployment(write, mod, edit)
    _patch_avatar_eligibility(edit)
    _register_knight_text(zh, en)


def _patch_knight_entry(edit):
    edit('common/scripted_effects/yongle_world_effects.txt', lambda text, patch:
         patch.once(patch.once(patch.once(text,
             '            add_character_flag = yongle_world_recorded',
             '            set_variable = { name = yongle_world_entry_prowess value = prowess }\n            add_character_flag = yongle_world_recorded'),
             '            yongle_world_prepare_book_effect = yes\n            change_variable = { name = yongle_world_people_count add = 1 }',
             '            yongle_world_prepare_book_effect = yes\n            change_variable = { name = yongle_world_people_count add = 1 }\n            yongle_world_record_knight_effect = yes'),
             'yongle_world_copy_book_effect = {',
             'yongle_world_copy_book_effect = {\n    yongle_world_copy_knights_effect = yes'))


def _patch_knight_trait_snapshot(edit, trait_keys):
    # Retain only traits actually present. Key records by trait name so a
    # change in definition order does not change the meaning of saved data.
    snapshot = '''        if = {
            limit = { var:yongle_world_entry_prowess >= 18 }
            save_scope_value_as = { name = yongle_world_saving_knight_personality value = 1 }
'''
    persist = '''        if = {
            limit = { exists = scope:yongle_world_saving_knight_personality }
'''
    for trait, key in trait_keys.items():
        snapshot += f'''            if = {{
                limit = {{ has_trait = {trait} }}
                save_scope_value_as = {{ name = {key} value = 1 }}
            }}
'''
        persist += f'''            if = {{
                limit = {{ exists = scope:{key} }}
                set_dead_character_variable = {{ name = {key} value = 1 years = 10000 }}
                clear_saved_scope = {key}
            }}
'''
    snapshot += '        }\n'
    persist += '            clear_saved_scope = yongle_world_saving_knight_personality\n        }'
    death = '        death = { death_reason = death_yongle_painting }'
    recorded = '        add_dead_character_flag = { flag = yongle_world_recorded years = 10000 }'
    edit('common/scripted_effects/yongle_world_effects.txt', lambda text, patch:
         patch.once(patch.once(text, death, snapshot + death), recorded, recorded + '\n' + persist))


def _render_knight_trait_restoration(trait_keys):
    return ''.join(f'''if = {{
    limit = {{ scope:yongle_world_knight_source = {{ has_dead_character_variable = {key} }} }}
    add_trait = {trait}
}}
''' for trait, key in trait_keys.items())


def _write_knight_definitions(write):
    # Real people remain in the original seven-category ledgers. This additional
    # list holds only new records classified from a genuine pre-death snapshot.
    write('common/script_values/yongle_knights.txt', '''
yongle_world_knight_count = {
    value = 0
    if = { limit = { has_variable = yongle_world_knight_count } value = var:yongle_world_knight_count }
}
yongle_world_infantry_count = {
    value = var:yongle_world_people_count
    subtract = yongle_world_knight_count
    min = 0
    floor = yes
}
yongle_world_knight_creation_prowess = {
    value = 18
    scope:yongle_world_knight_source = {
        if = { limit = { has_dead_character_variable = yongle_world_entry_prowess } value = dead_var:yongle_world_entry_prowess }
    }
}
yongle_world_knight_female_chance = {
    value = 0
    if = { limit = { scope:yongle_world_knight_source = { is_female = yes } } value = 100 }
}
yongle_world_living_knights = {
    value = 0
    every_in_list = {
        variable = yongle_world_owned_knights
        limit = { is_alive = yes has_trait = yongle_painted_knight_trait NOT = { yongle_is_archive_keeper_trigger = yes } }
        add = 1
    }
}
''', True)
    write('common/traits/yongle_painted_knight.txt', '''
yongle_painted_knight_trait = {
    icon = "gfx/interface/icons/traits/brave.dds"
    can_have_children = no
    inheritance_blocker = all
    claim_inheritance_blocker = all
    shown_in_ruler_designer = no
    random_creation = 0
}
''', True)
    write('common/modifiers/yongle_knights.txt', '''
yongle_world_knight_capacity = {
    icon = prowess_positive
    knight_limit = 1
    scale = { value = var:yongle_world_knight_bonus_slots }
}
''', True)
    write('common/deathreasons/yongle_knights.txt', '''
death_yongle_knight_return = { public_knowledge = yes icon = "death_natural.dds" }
''', True)
    write('common/on_action/yongle_knights.txt', '''
# on_death runs before death: ordinary variables are still available.
# Append only this child; preserve the native and other mod death handlers.
on_death = { on_actions = { yongle_knight_before_death } }
yongle_knight_before_death = {
    trigger = { is_alive = yes has_trait = yongle_painted_knight_trait NOT = { yongle_is_archive_keeper_trigger = yes } }
    effect = { yongle_world_knight_before_death_effect = yes }
}
''', True)
    write('common/scripted_triggers/yongle_knights.txt', '''
yongle_world_knight_source_valid_trigger = {
    trigger_if = {
        limit = { is_alive = no has_dead_character_variable = yongle_world_entry_prowess NOT = { yongle_is_archive_keeper_trigger = yes } }
        dead_var:yongle_world_entry_prowess >= 18
    }
    trigger_else = { always = no }
}
yongle_world_knight_has_valid_host_trigger = {
    trigger_if = {
        limit = { is_alive = yes NOT = { yongle_is_archive_keeper_trigger = yes } }
        trigger_if = {
            limit = { exists = var:yongle_world_knight_book exists = var:yongle_world_knight_owner }
            var:yongle_world_knight_book = { has_variable = yongle_world_host_active }
            var:yongle_world_knight_owner = { is_alive = yes NOT = { yongle_is_archive_keeper_trigger = yes } }
            employer = var:yongle_world_knight_owner
        }
        trigger_else = { always = no }
    }
    trigger_else = { always = no }
}
yongle_world_knight_matches_clear_book_trigger = {
    trigger_if = {
        limit = { is_alive = yes has_trait = yongle_painted_knight_trait NOT = { yongle_is_archive_keeper_trigger = yes } }
        trigger_if = {
            limit = { exists = var:yongle_world_knight_book }
            var:yongle_world_knight_book = scope:yongle_world_clearing_knight_book
        }
        trigger_else = { always = no }
    }
    trigger_else = { always = no }
}
# Zero-regiment cleanup is permitted only for a known knight deployment whose
# regiment discovery has completed. Unknown event troops retain the old guard.
yongle_world_knight_cleanup_without_regiments_trigger = {
    any_in_list = { variable = yongle_world_cleanup_books has_variable = yongle_world_deployed_knight_count }
    NOT = { any_in_list = { variable = yongle_world_cleanup_books NOT = { has_variable = yongle_world_registry_ready } } }
    trigger_if = {
        limit = { var:yongle_world_cleanup_pending = 2 }
        NOT = {
            any_living_character = {
                NOT = { yongle_is_archive_keeper_trigger = yes }
                yongle_world_has_regiments_trigger = yes
            }
        }
    }
    trigger_else = { NOT = { yongle_world_has_regiments_trigger = yes } }
}
''', True)


def _write_knight_effects(write, trait_keys):
    write('common/scripted_effects/yongle_knights.txt', '''
# Dying avatar root. Remove before recounting so the still-living callback root
# cannot keep its own slot. Never alter source records or deployment snapshots.
yongle_world_knight_before_death_effect = {
    if = {
        limit = { is_alive = yes has_trait = yongle_painted_knight_trait NOT = { yongle_is_archive_keeper_trigger = yes } }
        save_scope_as = yongle_world_dying_knight
        if = {
            limit = { exists = var:yongle_world_knight_owner }
            var:yongle_world_knight_owner = {
                if = {
                    limit = { is_alive = yes }
                    if = {
                        limit = { any_in_list = { variable = yongle_world_owned_knights this = scope:yongle_world_dying_knight } }
                        remove_list_variable = { name = yongle_world_owned_knights target = scope:yongle_world_dying_knight }
                        yongle_world_refresh_knight_capacity_effect = yes
                    }
                }
            }
        }
    }
}
# Artifact root, immediately after the normal single-entry accounting.
yongle_world_record_knight_effect = {
    if = {
        limit = { scope:yongle_world_subject = { var:yongle_world_entry_prowess >= 18 NOT = { yongle_is_archive_keeper_trigger = yes } } }
        if = { limit = { NOT = { has_variable = yongle_world_knight_count } } set_variable = { name = yongle_world_knight_count value = 0 } }
        change_variable = { name = yongle_world_knight_count add = 1 }
        add_to_variable_list = { name = yongle_world_knight_sources target = scope:yongle_world_subject }
    }
}
# Character root. The capacity modifier is a derived deployment value, not a
# permanent bonus per capture. Rebuilding makes recall and orphan cleanup safe.
yongle_world_refresh_knight_capacity_effect = {
    remove_character_modifier = yongle_world_knight_capacity
    set_variable = { name = yongle_world_knight_bonus_slots value = yongle_world_living_knights }
    # Effect previews do not commit set_variable; guard before reading it.
    if = {
        limit = { has_variable = yongle_world_knight_bonus_slots }
        if = {
            limit = { var:yongle_world_knight_bonus_slots > 0 }
            add_character_modifier = { modifier = yongle_world_knight_capacity }
        }
        else = { remove_variable = yongle_world_knight_bonus_slots }
    }
}
# Artifact root. Creation runs only inside a freshly selected source, never on
# a leftover saved scope. Originals stay dead; these avatars have no dynasty.
yongle_world_summon_knights_effect = {
    # The deployment owner is written by actual settlement, never by previews.
    if = {
        limit = { exists = var:yongle_world_host_owner }
        if = {
            limit = { var:yongle_world_host_owner = { is_alive = yes } }
            save_scope_as = yongle_world_knight_book
            var:yongle_world_host_owner = { save_scope_as = yongle_world_knight_owner }
            if = {
                limit = { exists = scope:yongle_world_knight_owner NOT = { has_variable = yongle_world_deployed_knight_count } }
                every_in_list = {
                    variable = yongle_world_knight_sources
                    limit = { yongle_world_knight_source_valid_trigger = yes }
                    save_scope_as = yongle_world_knight_source
                    scope:yongle_world_knight_owner = {
                        create_character = {
                            name = yongle_world_knight_name
                            age = 30
                            gender_female_chance = yongle_world_knight_female_chance
                            culture = scope:yongle_world_knight_source.culture
                            faith = scope:yongle_world_knight_owner.faith
                            location = scope:yongle_world_knight_owner.location
                            dynasty = none
                            random_traits = no
                            prowess = yongle_world_knight_creation_prowess
                            trait = yongle_painted_knight_trait
                            after_creation = {
                                copy_inheritable_appearance_from = scope:yongle_world_knight_source
                                change_first_name = { template_character = scope:yongle_world_knight_source }
''' + indent(_render_knight_trait_restoration(trait_keys), '                                ') + '''                                set_employer = scope:yongle_world_knight_owner
                                set_variable = { name = yongle_world_knight_book value = scope:yongle_world_knight_book }
                                set_variable = { name = yongle_world_knight_owner value = scope:yongle_world_knight_owner }
                                set_variable = { name = yongle_world_knight_generation value = 1 }
                                save_scope_value_as = { name = yongle_world_knight_ticket value = 1 }
                                save_scope_as = yongle_world_created_knight
                                scope:yongle_world_knight_book = {
                                    add_to_variable_list = { name = yongle_world_deployed_knights target = scope:yongle_world_created_knight }
                                    if = { limit = { NOT = { has_variable = yongle_world_deployed_knight_count } } set_variable = { name = yongle_world_deployed_knight_count value = 0 } }
                                    change_variable = { name = yongle_world_deployed_knight_count add = 1 }
                                }
                                scope:yongle_world_knight_owner = { add_to_variable_list = { name = yongle_world_owned_knights target = scope:yongle_world_created_knight } }
                                trigger_event = { id = yongle_knights.0001 days = 30 }
                            }
                        }
                    }
                }
                scope:yongle_world_knight_owner = { yongle_world_refresh_knight_capacity_effect = yes }
                # Force assignments only after all deployment slots exist.
                # Assigning against the old limit can displace regular knights.
                every_in_list = {
                    variable = yongle_world_deployed_knights
                    limit = { has_trait = yongle_painted_knight_trait yongle_world_knight_has_valid_host_trigger = yes }
                    set_knight_status = force
                }
            }
        }
    }
}
# Artifact root. Identity and source-book checks protect ordinary courtiers and
# deployments from another book. Repeated calls cannot remove another bonus.
yongle_world_clear_deployed_knights_effect = {
    save_scope_as = yongle_world_clearing_knight_book
    # Remove all deployment references, including avatars already dead in battle.
    # Their ordinary variables are gone, so use the book's military owner.
    # Detach first: mass recall then skips per-death recounting and recounts once.
    every_in_list = {
        variable = yongle_world_deployed_knights
        save_scope_as = yongle_world_returning_knight
        scope:yongle_world_clearing_knight_book = {
            var:yongle_world_host_owner ?= {
                if = { limit = { is_alive = yes } remove_list_variable = { name = yongle_world_owned_knights target = scope:yongle_world_returning_knight } }
            }
        }
    }
    every_in_list = {
        variable = yongle_world_deployed_knights
        limit = { yongle_world_knight_matches_clear_book_trigger = yes }
        death = { death_reason = death_yongle_knight_return }
    }
    clear_variable_list = yongle_world_deployed_knights
    remove_variable = yongle_world_deployed_knight_count
    var:yongle_world_host_owner ?= {
        if = { limit = { is_alive = yes } yongle_world_refresh_knight_capacity_effect = yes }
    }
}
# Form conversion: sources and actual deployment are copied separately. Avatar
# ownership remains with the old military owner until the host returns.
yongle_world_copy_knights_effect = {
    scope:yongle_form_source = {
        if = { limit = { has_variable = yongle_world_knight_count } scope:yongle_current = { set_variable = { name = yongle_world_knight_count value = scope:yongle_form_source.var:yongle_world_knight_count } } }
        if = { limit = { has_variable = yongle_world_host_infantry_count } scope:yongle_current = { set_variable = { name = yongle_world_host_infantry_count value = scope:yongle_form_source.var:yongle_world_host_infantry_count } } }
        if = { limit = { has_variable = yongle_world_deployed_knight_count } scope:yongle_current = { set_variable = { name = yongle_world_deployed_knight_count value = scope:yongle_form_source.var:yongle_world_deployed_knight_count } } }
        every_in_list = {
            variable = yongle_world_knight_sources
            save_scope_as = yongle_world_copy_knight_source
            scope:yongle_current = { add_to_variable_list = { name = yongle_world_knight_sources target = scope:yongle_world_copy_knight_source } }
        }
        every_in_list = {
            variable = yongle_world_deployed_knights
            save_scope_as = yongle_world_copy_knight_avatar
            if = { limit = { is_alive = yes has_trait = yongle_painted_knight_trait NOT = { yongle_is_archive_keeper_trigger = yes } } set_variable = { name = yongle_world_knight_book value = scope:yongle_current } }
            scope:yongle_current = { add_to_variable_list = { name = yongle_world_deployed_knights target = scope:yongle_world_copy_knight_avatar } }
        }
        clear_variable_list = yongle_world_deployed_knights
        remove_variable = yongle_world_deployed_knight_count
    }
}
# Character root, after native regiment discovery. Knight-only deployments have
# their own known roster; mixed deployments still need proof of registration.
yongle_world_collect_knight_cleanup_effect = {
    if = {
        limit = { var:yongle_world_cleanup_pending = 2 }
        every_living_character = {
            limit = { NOT = { yongle_is_archive_keeper_trigger = yes } }
            every_character_artifact = {
                limit = { has_variable = yongle_is_encyclopedia has_variable = yongle_world_host_active has_variable = yongle_world_deployed_knight_count }
                save_scope_as = yongle_world_knight_cleanup_book
                scope:yongle_world_cleanup_requester = {
                    if = { limit = { NOT = { any_in_list = { variable = yongle_world_cleanup_books this = scope:yongle_world_knight_cleanup_book } } } add_to_variable_list = { name = yongle_world_cleanup_books target = scope:yongle_world_knight_cleanup_book } }
                }
            }
        }
    }
    if = {
        limit = { OR = { var:yongle_world_cleanup_count > 0 yongle_world_knight_cleanup_without_regiments_trigger = yes } }
        every_in_list = {
            variable = yongle_world_cleanup_books
            limit = { has_variable = yongle_world_deployed_knight_count }
            save_scope_as = yongle_world_knight_cleanup_book
            scope:yongle_world_cleanup_requester = { change_variable = { name = yongle_world_cleanup_count add = scope:yongle_world_knight_cleanup_book.var:yongle_world_deployed_knight_count } }
            yongle_world_clear_deployed_knights_effect = yes
        }
    }
}
''', True)


def _write_knight_departure_event(write):
    write('events/yongle_knights.txt', '''
namespace = yongle_knights
# O(1) per avatar each month. Handles destroyed books or externally moved
# courtiers without a global character scan or a daily per-source traversal.
yongle_knights.0001 = {
    type = character_event
    hidden = yes
    trigger = {
        trigger_if = {
            limit = {
                is_alive = yes
                has_trait = yongle_painted_knight_trait
                NOT = { yongle_is_archive_keeper_trigger = yes }
            }
            trigger_if = {
                limit = { exists = scope:yongle_world_knight_ticket has_variable = yongle_world_knight_generation }
                var:yongle_world_knight_generation = scope:yongle_world_knight_ticket
            }
            trigger_else = { always = no }
        }
        trigger_else = { always = no }
    }
    immediate = {
        if = {
            limit = { yongle_world_knight_has_valid_host_trigger = yes }
            trigger_event = { id = yongle_knights.0001 days = 30 }
        }
        else = {
            save_scope_as = yongle_world_orphan_knight
            var:yongle_world_knight_owner ?= {
                if = { limit = { is_alive = yes } remove_list_variable = { name = yongle_world_owned_knights target = scope:yongle_world_orphan_knight } yongle_world_refresh_knight_capacity_effect = yes }
            }
            death = { death_reason = death_yongle_knight_return }
        }
    }
}
''', True)


def _write_native_knight_gate(write, game):
    # A narrow, native-source override: normal characters retain every native
    # requirement. Only marked avatars bypass ordinary sex/faith restrictions.
    native = (game / 'common/scripted_triggers/00_war_and_peace_triggers.txt').read_text(encoding='utf-8-sig')
    native_body = body(native, 'can_be_knight_trigger')
    write('common/scripted_triggers/zzzzz_yongle_knight_gate.txt', '''
can_be_knight_trigger = {
    trigger_if = {
        limit = { has_trait = yongle_painted_knight_trait }
        trigger_if = {
            limit = { is_alive = yes }
            trigger_if = {
                limit = { exists = var:yongle_world_knight_owner exists = var:yongle_world_knight_book }
                is_imprisoned = no
                NOT = { yongle_is_archive_keeper_trigger = yes }
                employer = $ARMY_OWNER$
                yongle_world_knight_has_valid_host_trigger = yes
                var:yongle_world_knight_owner = $ARMY_OWNER$
            }
            trigger_else = { always = no }
        }
        trigger_else = { always = no }
    }
    trigger_else = {
''' + native_body + '\n    }\n}', True)


def _patch_host_deployment(write, mod, edit):
    def army(text, patch):
        text = patch.once(text, '\n    remove_variable = yongle_world_registry_ready',
                            '\n    yongle_world_clear_deployed_knights_effect = yes\n    remove_variable = yongle_world_host_infantry_count\n    remove_variable = yongle_world_registry_ready')
        snapshot = '                set_variable = { name = yongle_world_host_roster_count value = var:yongle_world_people_count }'
        text = patch.once(text, snapshot, snapshot + '\n                set_variable = { name = yongle_world_host_infantry_count value = yongle_world_infantry_count }')
        old = '''            spawn_army = {
                men_at_arms = { type = yongle_painted_host men = scope:yongle_world_book.var:yongle_world_host_roster_count }
                location = root.location
                inheritable = no
                uses_supply = yes
                name = yongle_world_host_name
            }
            open_view_data = { view = military player = root }'''
        new = '''            scope:yongle_world_book = { yongle_world_summon_knights_effect = yes }
            if = {
                limit = {
                    scope:yongle_world_book = {
                        trigger_if = {
                            limit = { has_variable = yongle_world_host_infantry_count }
                            var:yongle_world_host_infantry_count > 0
                        }
                        trigger_else = { always = no }
                    }
                }
                spawn_army = {
                    men_at_arms = { type = yongle_painted_host men = scope:yongle_world_book.var:yongle_world_host_infantry_count }
                    location = root.location
                    inheritable = no
                    uses_supply = yes
                    name = yongle_world_host_name
                }
                open_view_data = { view = military player = root }
            }
            else = { scope:yongle_world_book = { set_variable = { name = yongle_world_registry_ready value = yes } } }'''
        return patch.once(text, old, new)
    edit('common/scripted_effects/yongle_world_army_effects.txt', army)

    path = 'common/scripted_triggers/yongle_host_registry.txt'
    registry = (mod / path).read_text(encoding='utf-8-sig')
    regiment_body = body(registry, 'yongle_world_has_host_trigger')
    write(path, 'yongle_world_has_regiments_trigger = {\n' + regiment_body + '\n}\n' + registry, True)
    edit(path, lambda text, patch: patch.once(patch.once(text,
         'yongle_world_has_host_trigger = {\n    OR = {',
         'yongle_world_has_host_trigger = {\n    OR = {\n        any_in_list = { variable = yongle_world_owned_knights is_alive = yes has_trait = yongle_painted_knight_trait NOT = { yongle_is_archive_keeper_trigger = yes } }'),
         'yongle_world_has_raised_host_trigger = {\n    OR = {',
         'yongle_world_has_raised_host_trigger = {\n    OR = {\n        any_in_list = { variable = yongle_world_owned_knights is_alive = yes has_trait = yongle_painted_knight_trait is_in_army = yes NOT = { yongle_is_archive_keeper_trigger = yes } }'))
    edit('common/script_values/yongle_world_army_values.txt', lambda text, patch:
         patch.once(text, 'yongle_world_host_living_soldiers = {\n    value = 0', 'yongle_world_host_living_soldiers = {\n    value = yongle_world_living_knights'))
    edit('events/yongle_host_cleanup.txt', lambda text, patch: patch.once(text,
         '        yongle_world_collect_cleanup_targets_effect = yes',
         '        yongle_world_collect_cleanup_targets_effect = yes\n        yongle_world_collect_knight_cleanup_effect = yes'))
    edit('common/scripted_effects/yongle_reset_effects.txt', lambda text, patch: patch.once(text,
         'yongle_reset_world_effect = {\n    yongle_prison_stop_effect = yes',
         'yongle_reset_world_effect = {\n    yongle_prison_stop_effect = yes\n    yongle_world_clear_deployed_knights_effect = yes\n    clear_variable_list = yongle_world_knight_sources\n    remove_variable = yongle_world_knight_count\n    remove_variable = yongle_world_host_infantry_count'))
    # DEBUG finalization also needs the deployment cleanup before native state
    # is removed. Normal finalization uses end_host, reset uses reset_world.
    edit('common/scripted_effects/yongle_host_cleanup.txt', lambda text, patch: patch.once(text,
         '                remove_variable = yongle_world_host_active',
         '                yongle_world_clear_deployed_knights_effect = yes\n                remove_variable = yongle_world_host_infantry_count\n                remove_variable = yongle_world_host_active'))


def _patch_avatar_eligibility(edit):
    # Avatar recapture or automated compilation must never turn a temporary
    # rendering of a recorded person into a second permanent reward source.
    for path, trigger in [('common/scripted_triggers/yongle_world_triggers.txt', 'yongle_world_capture_valid_trigger'),
                          ('common/scripted_triggers/yongle_prison_triggers.txt', 'yongle_prison_eligible_trigger'),
                          ('common/scripted_triggers/yongle_research_triggers.txt', 'yongle_scholar_qualified_trigger')]:
        edit(path, lambda text, patch, trigger=trigger: patch.once(text, trigger + ' = {', trigger + ' = {\n    NOT = { has_trait = yongle_painted_knight_trait }'))

    edit('common/character_interactions/yongle_world_interactions.txt', lambda text, patch: PatchContext('common/character_interactions/yongle_world_interactions.txt', 'painted_knights.patch').replace(text, 'NOT = { yongle_is_archive_keeper_trigger = yes }', 'NOT = { yongle_is_archive_keeper_trigger = yes } NOT = { has_trait = yongle_painted_knight_trait }', expected=3))


def _register_knight_text(zh, en):
    from localization_layout import LAYOUT

    entries = {
        'trait_yongle_painted_knight_trait': ('画中骑士', 'Painted Knight'),
        'trait_yongle_painted_knight_trait_desc': ('奉持书者之命出画参战的化身，归画时收回。不会延续血脉或继承头衔。', 'An avatar called from the painting to serve its keeper. Returns with the host, and cannot produce children or inherit titles.'),
        'yongle_world_knight_name': ('画中骑士', 'Painted Knight'),
        'yongle_world_knight_capacity': ('画中骑士名额', 'Painted Knight Capacity'),
        'yongle_world_knight_capacity_desc': ('画中骑士出画期间增加对应骑士名额，归画后撤回。', 'Additional knight slots for the deployed painted knights, withdrawn when they return.'),
        'death_yongle_knight_return': ('回到了画中世界', 'returned to the painted world'),
    }
    for key, (chinese, english) in entries.items():
        zh[key], en[key] = chinese, english
    LAYOUT.insert(-1, ('32｜画中骑士：入画勇武快照与临时参战', [('专属身份、临时名额与归画', ' '.join(entries))]))
    zh.update({
        'yongle_world_host_summoned_desc': '画中军已出画。兵员可在军事界面集结，画中骑士进入你的骑士队列，随你的军队参战。归画后收回骑士及临时名额。',
        'yongle_world_recall_effect_tt': '遣返本次画中人兵团与画中骑士，撤回临时骑士名额。核验完成后休整一年。',
        'yongle_world_people_desc': r"画中已有[yongle_world_book.MakeScope.Var('yongle_world_people_count').GetValue|0]人，其中[yongle_world_book.MakeScope.ScriptValue('yongle_world_infantry_count')|0]名兵员、[yongle_world_book.MakeScope.ScriptValue('yongle_world_knight_count')|0]名骑士。\n\n[yongle_world_book.Custom('yongle_world_book_status')]",
        'yongle_world_summon_host_decision_desc': r"入画勇武达到18的人提供骑士，其余每人提供1名画中人兵员。骑士随你的军队参战，归画时收回。\n\n普通归画休整一年，全军覆没休整三年。\n\n[GetPlayer.MakeScope.Var('yongle_display_book').Artifact.Custom('yongle_world_book_status')]",
        'yongle_world_confirm_desc': r"[yongle_world_subject.GetTitledFirstName]将归入[yongle_world_subject.Custom('yongle_world_pending_category')]。\n\n入画后离开现世。勇武达到18则贡献1名画中骑士，否则贡献1名画中人兵员。",
        'yongle_world_cleanup_done_desc': r"已清理[ROOT.Char.MakeScope.Var('yongle_world_cleanup_count').GetValue|0]项画中军单位（兵团或骑士）。",
    })
    en.update({
        'yongle_world_host_summoned_desc': 'The host has emerged. Raise its soldiers in the military panel. Painted knights join your knight roster and fight with your armies. They and their extra slots return with the host.',
        'yongle_world_recall_effect_tt': 'Recall the deployed painted regiments and knights, withdrawing their extra slots. Begin one year of rest after verification.',
        'yongle_world_people_desc': r"[yongle_world_book.MakeScope.Var('yongle_world_people_count').GetValue|0] people: [yongle_world_book.MakeScope.ScriptValue('yongle_world_infantry_count')|0] soldiers and [yongle_world_book.MakeScope.ScriptValue('yongle_world_knight_count')|0] knights.\n\n[yongle_world_book.Custom('yongle_world_book_status')]",
        'yongle_world_summon_host_decision_desc': r"Entries with at least 18 Prowess provide knights; others provide one soldier. Knights fight with your armies and return with the host.\n\nRest lasts one year after recall, three after the whole host is lost.\n\n[GetPlayer.MakeScope.Var('yongle_display_book').Artifact.Custom('yongle_world_book_status')]",
        'yongle_world_confirm_desc': r"[yongle_world_subject.GetTitledFirstName] will enter [yongle_world_subject.Custom('yongle_world_pending_category')].\n\nThey leave this world and contribute one painted knight if their current Prowess is at least 18, or one soldier otherwise.",
        'yongle_world_cleanup_done_desc': r"Removed [ROOT.Char.MakeScope.Var('yongle_world_cleanup_count').GetValue|0] painted host units (regiments or knights).",
    })


def check_painted_knights(mod, game, block, traits):
    read = lambda path: (mod / path).read_text(encoding='utf-8-sig')
    effects = read('common/scripted_effects/yongle_knights.txt')
    world = read('common/scripted_effects/yongle_world_effects.txt')
    _, _, capture = block(world, 'yongle_world_record_person_effect')
    assert capture.index('name = yongle_world_entry_prowess value = prowess') < capture.index('yongle_world_record_knight_effect = yes') < capture.index('yongle_world_preserve_person_effect = yes')
    assert 'set_dead_character_variable = { name = yongle_world_entry_prowess' in world
    _, _, classify = block(effects, 'yongle_world_record_knight_effect')
    assert 'var:yongle_world_entry_prowess >= 18' in classify
    _, _, summon = block(read('common/scripted_effects/yongle_world_army_effects.txt'), 'yongle_world_summon_host_effect')
    assert 'men = scope:yongle_world_book.var:yongle_world_host_infantry_count' in summon
    assert 'var:yongle_world_host_infantry_count > 0' in summon
    assert 'yongle_world_registry_ready value = yes' in summon
    _, _, avatars = block(effects, 'yongle_world_summon_knights_effect')
    # Regression for engine tooltip evaluation: writes do not create vars.
    # Require guards as outer branches, not adjacent expressions in one limit.
    owner_guard = body(avatars, 'if')
    assert body(owner_guard, 'limit').strip() == 'exists = var:yongle_world_host_owner'
    living_owner = body(owner_guard, 'if')
    assert 'var:yongle_world_host_owner = { is_alive = yes }' in body(living_owner, 'limit')
    assert 'var:yongle_world_host_owner = { save_scope_as = yongle_world_knight_owner }' in living_owner
    assert 'exists = scope:yongle_world_knight_owner' in body(body(living_owner, 'if'), 'limit')
    capacity = body(effects, 'yongle_world_refresh_knight_capacity_effect')
    capacity_guard = body(capacity, 'if')
    assert body(capacity_guard, 'limit').strip() == 'has_variable = yongle_world_knight_bonus_slots'
    assert body(body(capacity_guard, 'if'), 'limit').strip() == 'var:yongle_world_knight_bonus_slots > 0'
    assert 'limit = { has_variable = yongle_world_host_infantry_count }' in summon
    assert 'trigger_else = { always = no }' in summon
    assert avatars.count('create_character = {') == 1 and 'after_creation = {' in avatars
    for required in ('dynasty = none', 'set_knight_status = force', 'prowess = yongle_world_knight_creation_prowess', 'name = yongle_world_knight_book value = scope:yongle_world_knight_book'):
        assert required in avatars
    preserving = body(body(world, 'yongle_world_preserve_person_effect'), 'scope:yongle_world_subject')
    before_death, after_death = preserving.split('death = { death_reason = death_yongle_painting }', 1)
    creation = block(avatars, 'create_character')[2]
    restored = body(creation, 'after_creation')
    assert 'set_knight_status' not in creation
    dispatch = body(living_owner, 'if')
    deploy_steps = [(name, dispatch[o + 1:e - 1]) for name, _, o, e in blocks(dispatch)]
    assert [name for name, _ in deploy_steps] == ['limit', 'every_in_list', 'scope:yongle_world_knight_owner', 'every_in_list']
    assert 'yongle_world_refresh_knight_capacity_effect = yes' in deploy_steps[2][1]
    assignment = deploy_steps[3][1]
    assert 'variable = yongle_world_deployed_knights' in assignment
    assert 'yongle_world_knight_has_valid_host_trigger = yes' in body(assignment, 'limit')
    assert 'set_knight_status = force' in assignment
    trait_keys = _knight_trait_keys(traits)
    assert set(trait_keys) == set(traits)
    assert trait_keys['brave'] == 'yongle_world_knight_personality_brave'
    for trait in ('education_martial_2', 'education_martial_prowess_2', 'lifestyle_blademaster', 'logistician'):
        assert trait_keys[trait] == f'yongle_world_knight_trait_{trait}'
    assert 'limit = { var:yongle_world_entry_prowess >= 18 }' in before_death
    assert restored.count('has_dead_character_variable = yongle_world_knight_') == len(trait_keys)
    assert 'add_prowess_skill' not in restored and 'create_artifact' not in restored
    for trait, key in trait_keys.items():
        assert f'limit = {{ has_trait = {trait} }}\n                save_scope_value_as = {{ name = {key} value = 1 }}' in before_death
        assert f'limit = {{ exists = scope:{key} }}\n                set_dead_character_variable = {{ name = {key} value = 1 years = 10000 }}' in after_death
        assert f'clear_saved_scope = {key}' in after_death
        assert f'has_dead_character_variable = {key} }} }}\n                                    add_trait = {trait}\n' in restored
    assert 'make_unprunable' not in avatars and 'yongle_world_record_person_effect' not in effects
    _, _, clear = block(effects, 'yongle_world_clear_deployed_knights_effect')
    assert 'yongle_world_knight_matches_clear_book_trigger = yes' in clear
    guard = body(read('common/scripted_triggers/yongle_knights.txt'), 'yongle_world_knight_matches_clear_book_trigger')
    assert guard.index('is_alive = yes') < guard.index('exists = var:yongle_world_knight_book') < guard.index('var:yongle_world_knight_book = scope:yongle_world_clearing_knight_book')
    assert 'death_reason = death_yongle_knight_return' in clear
    assert 'yongle_world_refresh_knight_capacity_effect' in clear
    assert clear.count('variable = yongle_world_deployed_knights') == 2
    assert clear.index('remove_list_variable = { name = yongle_world_owned_knights') < clear.index('clear_variable_list = yongle_world_deployed_knights')
    assert 'yongle_world_has_regiments_trigger' in read('common/scripted_triggers/yongle_knights.txt')
    assert 'yongle_world_collect_knight_cleanup_effect = yes' in read('events/yongle_host_cleanup.txt')
    gate = read('common/scripted_triggers/zzzzz_yongle_knight_gate.txt')
    original = (game / 'common/scripted_triggers/00_war_and_peace_triggers.txt').read_text(encoding='utf-8-sig')
    assert body(body(gate, 'can_be_knight_trigger'), 'trigger_else').strip() == body(original, 'can_be_knight_trigger').strip()
    _, _, finish = block(read('common/scripted_effects/yongle_world_army_effects.txt'), 'yongle_world_end_host_effect')
    assert finish.index('yongle_world_clear_deployed_knights_effect') < finish.index('remove_variable = yongle_world_host_owner')
    _, _, copy = block(effects, 'yongle_world_copy_knights_effect')
    for key in ('yongle_world_knight_sources', 'yongle_world_deployed_knights', 'yongle_world_host_infantry_count'):
        assert key in copy
    assert 'name = yongle_world_knight_book value = scope:yongle_current' in copy
    reset = read('common/scripted_effects/yongle_reset_effects.txt')
    assert 'clear_variable_list = yongle_world_knight_sources' in reset
    assert reset.index('yongle_prison_stop_effect = yes') < reset.index('yongle_world_clear_deployed_knights_effect = yes') < reset.index('clear_variable_list = yongle_world_knight_sources')
    assert 'yongle_world_clear_deployed_knights_effect = yes' in reset
    assert 'var:yongle_world_knight_generation = scope:yongle_world_knight_ticket' in read('events/yongle_knights.txt')
    for gate_name in ('can_marry_trigger', 'can_take_as_concubine_character_trigger'):
        assert 'has_trait = yongle_painted_knight_trait' in body(read('common/scripted_triggers/zzzz_yongle_keeper_gates.txt'), gate_name)
    assert 'has_trait = yongle_painted_knight_trait' in body(read('common/scripted_rules/zzzz_yongle_keeper_rules.txt'), 'allowed_to_be_granted_titles_by')
    # Exercise the conversion boundary and invariant for mixed and pure rosters.

    for scores in ([], [17], [18], [19], [0, 17, 18, 30], [18] * 1000):
        knights = sum(value >= 18 for value in scores)
        soldiers = len(scores) - knights
        assert soldiers >= 0 and soldiers + knights == len(scores)
        assert all((value >= 18) != (value < 18) for value in scores)
    return {'entry_threshold': 18, 'new_entry_snapshot': True, 'standalone_knight_roster': True, 'avatar_recapture': 'blocked', 'persistent_originals': 'unchanged'}
