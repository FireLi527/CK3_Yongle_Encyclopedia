"""Register event-regiment scopes from the native military UI, not personal MaA."""
from script_patch import PatchContext

from script_sources import release_roots


def write_host_registry(write, mod, game, zh, en):
    from localization_layout import LAYOUT

    # Preserve the enabled UI mod's military window, adding only a scope collector.
    source = None
    for root, replacements in release_roots(game, mod):
        if any(p.rstrip('/') == 'gui' for p in replacements):
            source = None
        candidate = root / 'gui/window_military.gui'
        if candidate.exists():
            source = candidate
    assert source
    gui = source.read_text(encoding='utf-8-sig')
    marker = '\tdatacontext = "[GetPlayer]"'
    assert marker in gui
    collector = '''
    # Event troops are absent from every_maa_regiment. This native data model
    # exposes their actual Regiment scopes, including unraised troops.
    vbox = {
        name = "yongle_world_event_regiment_registry"
        size = { 1 1 }
        visible = "[Or(GetPlayer.MakeScope.Var('yongle_display_book').IsSet, GetPlayer.MakeScope.Var('yongle_world_cleanup_pending').IsSet)]"
        datamodel = "[MilitaryView.GetEventTroops]"
        item = {
            vbox = {
                datamodel = "[MilitaryViewEventTroop.GetRegiments]"
                item = {
                    widget = {
                        size = { 1 1 }
                        state = {
                            name = yongle_world_register
                            trigger_on_create = yes
                            trigger_when = "[GetScriptedGui('yongle_world_register_event_regiment').IsValid(GuiScope.SetRoot(GetPlayer.MakeScope).AddScope('yongle_world_input_regiment', Regiment.MakeScope).End)]"
                            on_start = "[GetScriptedGui('yongle_world_register_event_regiment').Execute(GuiScope.SetRoot(GetPlayer.MakeScope).AddScope('yongle_world_input_regiment', Regiment.MakeScope).End)]"
                        }
                    }
                }
            }
        }
    }
'''
    write('gui/window_military.gui', PatchContext('gui/window_military.gui', 'world_host_registry.register_event_troops').replace_in_block(gui, 'window', marker, marker + '\n' + collector, expected=1), True)
    write('common/scripted_guis/yongle_host_registry.txt', '''
yongle_world_register_event_regiment = {
    scope = character
    is_valid = {
        NOT = { yongle_is_archive_keeper_trigger = yes }
        exists = scope:yongle_world_input_regiment
        scope:yongle_world_input_regiment = { is_maa_type = yongle_painted_host }
        NOT = { any_in_list = { variable = yongle_world_owned_event_regiments this = scope:yongle_world_input_regiment } }
    }
    effect = {
        if = {
            limit = {
                NOT = { yongle_is_archive_keeper_trigger = yes }
                exists = scope:yongle_world_input_regiment
                scope:yongle_world_input_regiment = { is_maa_type = yongle_painted_host }
            }
            if = {
                limit = { NOT = { any_in_global_list = { variable = yongle_world_event_regiments this = scope:yongle_world_input_regiment } } }
                add_to_global_variable_list = { name = yongle_world_event_regiments target = scope:yongle_world_input_regiment }
            }
            if = {
                limit = { NOT = { any_in_list = { variable = yongle_world_owned_event_regiments this = scope:yongle_world_input_regiment } } }
                add_to_variable_list = { name = yongle_world_owned_event_regiments target = scope:yongle_world_input_regiment }
                debug_log = "YONGLE_WORLD registry: native event regiment registered"
            }
            every_character_artifact = {
                limit = {
                    has_variable = yongle_is_encyclopedia
                    has_variable = yongle_world_host_active
                    exists = var:yongle_world_host_owner
                    var:yongle_world_host_owner = root
                }
                set_variable = { name = yongle_world_registry_ready value = yes }
            }
        }
    }
}
''', True)
    write('common/scripted_triggers/yongle_host_registry.txt', '''
yongle_world_has_host_trigger = {
    OR = {
        any_in_list = { variable = yongle_world_owned_event_regiments is_maa_type = yongle_painted_host }
        any_army = { any_army_maa_regiment = { is_maa_type = yongle_painted_host } }
        any_maa_regiment = { is_maa_type = yongle_painted_host }
    }
}
yongle_world_has_raised_host_trigger = {
    OR = {
        any_in_list = { variable = yongle_world_owned_event_regiments is_maa_type = yongle_painted_host is_raised = yes }
        any_army = { any_army_maa_regiment = { is_maa_type = yongle_painted_host } }
    }
}
''', True)
    path = 'common/script_values/yongle_world_army_values.txt'
    text = (mod / path).read_text(encoding='utf-8-sig')
    text = PatchContext(path, 'world_host_registry.patch').replace(text, 'every_maa_regiment = {\n        limit = { is_maa_type = yongle_painted_host }', 'every_in_list = {\n        variable = yongle_world_owned_event_regiments\n        limit = { is_maa_type = yongle_painted_host }', expected=1)
    write(path, text, True)
    # A pending cleanup transaction must follow a newly created book object.
    path = 'common/scripted_effects/yongle_world_effects.txt'
    text = (mod / path).read_text(encoding='utf-8-sig')
    marker = '    scope:yongle_current = {\n        yongle_world_prepare_book_effect = yes'
    assert text.count(marker) == 1
    text = PatchContext(path, 'world_host_registry.patch').replace(text, marker, marker + '\n        yongle_world_relink_cleanup_book_effect = yes', expected=1, count=1)
    write(path, text, True)
    for path in ('common/scripted_effects/yongle_world_army_effects.txt',
                 'events/yongle_world_army_events.txt',
                 'common/decisions/yongle_world_army_decisions.txt'):
        text = (mod / path).read_text(encoding='utf-8-sig')
        if path.endswith('yongle_world_army_events.txt'):
            text = PatchContext(path, 'world_host_registry.patch').replace(text, 'any_maa_regiment = { is_maa_type = yongle_painted_host is_raised = yes }', 'yongle_world_has_raised_host_trigger = yes', expected=1)
        text = PatchContext(path, 'world_host_registry.patch').replace(text, 'any_maa_regiment = { is_maa_type = yongle_painted_host }', 'yongle_world_has_host_trigger = yes', expected=1)
        if path.endswith('yongle_world_army_effects.txt'):
            old = '''        every_maa_regiment = {
            limit = { is_maa_type = yongle_painted_host }
            destroy_maa_regiment = yes
        }'''
            assert old in text
            # Finalization must not initiate a second deletion. Recall commits
            # only after its collected targets have actually disappeared.
            wrapper = '    var:yongle_world_host_owner ?= {\n' + old + '\n    }\n'
            assert wrapper in text
            text = PatchContext(path, 'world_host_registry.patch').replace(text, wrapper, '', expected=1)
            text = PatchContext(path, 'world_host_registry.patch').replace(text, '    remove_variable = yongle_world_host_active', '    remove_variable = yongle_world_registry_ready\n    remove_variable = yongle_world_host_active', expected=1)
            text = PatchContext(path, 'world_host_registry.patch').replace(text, '                set_variable = { name = yongle_world_host_active value = yes }', '                remove_variable = yongle_world_registry_ready\n                set_variable = { name = yongle_world_host_active value = yes }', expected=1)
            # The army watcher starts only after its native regiment is registered.
            text = PatchContext(path, 'world_host_registry.patch').replace(text, '                name = yongle_world_host_name\n            }', '                name = yongle_world_host_name\n            }\n            open_view_data = { view = military player = root }', expected=1)
            text = text[:text.index('# Character root; explicit recall')] + '''
yongle_world_recall_host_effect = {
    if = {
        limit = { NOT = { yongle_world_owned_book_cleanup_busy_trigger = yes } }
        yongle_world_begin_normal_cleanup_effect = yes
    }
}
'''
        elif path.endswith('yongle_world_army_events.txt'):
            text = PatchContext(path, 'world_host_registry.patch').replace(text, 'limit = { has_variable = yongle_world_host_active }', '''limit = {
                has_variable = yongle_world_host_active
                has_variable = yongle_world_registry_ready
                artifact_owner = { NOT = { has_variable = yongle_world_cleanup_pending } }
                trigger_if = {
                    limit = { exists = var:yongle_world_host_owner var:yongle_world_host_owner = { is_alive = yes } }
                    var:yongle_world_host_owner = { NOT = { has_variable = yongle_world_cleanup_pending } }
                }
            }''', expected=1)
            old = '''                save_scope_value_as = { name = yongle_world_cooldown_length value = 365 }
                yongle_world_end_host_effect = yes
                artifact_owner ?= {
                    send_interface_message = { type = yongle_notice_message title = yongle_world_host_recalled_title desc = yongle_world_host_recalled_desc right_icon = scope:yongle_world_book }
                }'''
            assert text.count(old) == 1
            text = PatchContext(path, 'world_host_registry.patch').replace(text, old, '''                scope:yongle_world_watched_owner = {
                    if = {
                        limit = { NOT = { has_variable = yongle_world_cleanup_pending } }
                        yongle_world_begin_normal_cleanup_effect = yes
                    }
                }''', expected=1)
        else:
            at = text.index('yongle_world_recall_host_decision = {')
            recall = PatchContext(path, 'world_host_registry.patch').replace(text[at:], 'is_valid = { always = yes }', 'is_valid = { NOT = { yongle_world_owned_book_cleanup_busy_trigger = yes } }', expected=1)
            recall = PatchContext(path, 'world_host_registry.patch').replace(recall, 'any_character_artifact = { has_variable = yongle_is_encyclopedia has_variable = yongle_world_host_active }', 'OR = { any_character_artifact = { has_variable = yongle_is_encyclopedia has_variable = yongle_world_host_active } yongle_world_has_host_trigger = yes }', expected=1)
            text = text[:at] + recall
        write(path, text, True)

    # Implement the transaction separately from UI registration and book upkeep.
    from world_host_cleanup import write_host_cleanup
    write_host_cleanup(write)
    texts = {
        'yongle_world_recall_host_decision_tooltip': ('登记并遣返所属画中军，确认清理完成后休整一年。', 'Register and recall owned painted regiments. Begin one year of rest only after verified removal.'),
        'yongle_world_recall_effect_tt': ('遣返所有所属画中人兵团。清理完成后休整一年。', 'Recall all owned painted regiments. Begin one year of rest after verified removal.'),
        'yongle_world_debug_cleanup_decision': ('【DEBUG】强制清理所有画中军', 'DEBUG: Purge All Painted Hosts'),
        'yongle_world_debug_cleanup_decision_desc': ('清理所有画中军，包括重复生成、未集结及合编中的画中人兵团。确认清理完成后，重置各部大典的召集和休整状态。', 'Remove all registered painted regiments, including duplicates, unraised and merged units. Reset book host/cooldown state and restore human effects.'),
        'yongle_world_debug_cleanup_decision_tooltip': ('打开军事栏登记事件兵并清理画中人兵团。清理期间请保留军事栏；未找到兵团或清理未完成时会提示失败。', 'Keep the military panel open to register and remove painted regiments. Missing targets or remaining regiments produce a failure notice.'),
        'yongle_world_debug_cleanup_decision_confirm': ('清理所有画中军', 'Purge all painted hosts'),
        'yongle_world_cleanup_failed_title': ('画中军·清理未完成', 'Painted Host: Cleanup Incomplete'),
        'yongle_world_cleanup_missing_desc': ('未登记到可清理的画中人兵团。召集状态和休整时间未重置；请保持军事栏打开后重试。', 'No painted regiments were registered. Host and rest state were not reset. Keep the military panel open and retry.'),
        'yongle_world_cleanup_remaining_desc': ('仍有画中人兵团未清理。召集状态和休整时间未重置。', 'Painted regiments remain. Host and rest state were not reset.'),
        'yongle_world_cleanup_done_desc': ("已清理[ROOT.Char.MakeScope.Var('yongle_world_cleanup_count').GetValue|0]支画中人兵团。", "Removed [ROOT.Char.MakeScope.Var('yongle_world_cleanup_count').GetValue|0] painted regiments."),
    }
    for key, (chinese, english) in texts.items():
        zh[key], en[key] = chinese, english
    for heading, groups in LAYOUT:
        if heading.startswith('31｜'):
            groups.append(('事件兵登记与强制清理', ' '.join(k for k in texts if k.startswith('yongle_world_debug_') or k.startswith('yongle_world_cleanup_'))))
    # Move both personal and court forms to the same new registry state.
    path = 'common/scripted_effects/yongle_world_effects.txt'
    text = (mod / path).read_text(encoding='utf-8-sig')
    marker = '    scope:yongle_current = {\n        yongle_world_prepare_book_effect = yes'
    text = PatchContext(path, 'world_host_registry.patch').replace(text, marker, '''    scope:yongle_form_source = {
        if = { limit = { has_variable = yongle_world_registry_ready } scope:yongle_current = { set_variable = { name = yongle_world_registry_ready value = yes } } }
    }
''' + marker, expected=1, count=1)
    write(path, text, True)
