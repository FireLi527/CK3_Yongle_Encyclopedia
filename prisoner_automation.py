"""Book-owned prisoner automation with optional priorities and versioned timers."""
from script_patch import PatchContext

from world_rules import CATEGORY_IDS, REWARD_CATEGORY_IDS

SLOTS = len(REWARD_CATEGORY_IDS)
PRIORITIES_PER_PAGE = 5
FALLBACK_CATEGORY = CATEGORY_IDS['ordinary']


def settings_page(slot):
    return f'yongle_prison.{2 + (slot - 1) // PRIORITIES_PER_PAGE:04d}'


def write_prisoner_automation(write, mod, zh, en):
    from localization_layout import LAYOUT
    keys = []

    def loc(key, chinese, english):
        zh[key], en[key] = chinese, english
        keys.append(key)

    _patch_automation_menu(write, mod)
    _write_prisoner_eligibility(write)
    _write_prisoner_effects(write)
    _write_prisoner_events(write)
    _write_prisoner_status_and_hook(write)
    _patch_book_transfer(write, mod)
    _register_prisoner_text(loc, zh, en)
    LAYOUT.insert(next((i for i, (heading, _) in enumerate(LAYOUT) if heading.startswith('30｜')), len(LAYOUT)), ('29｜地牢囚犯自动入画与优先级', [('设置、运行与监控', ' '.join(keys))]))



def _patch_automation_menu(write, mod):
    path = 'events/yongle_auto_events.txt'
    text = (mod / path).read_text(encoding='utf-8-sig')
    from script_blocks import blocks
    entries = [(start, opening, end) for name, start, opening, end in blocks(text)
               if name == 'yongle_auto.0001']
    assert len(entries) == 1
    start, opening, end = entries[0]
    artifact_menu = PatchContext(path, 'prisoner_automation.patch').replace(text[start:end], 'yongle_auto.0001 = {', 'yongle_auto.0005 = {', expected=1, count=1)
    artifact_menu = PatchContext(path, 'prisoner_automation.patch').replace(artifact_menu, 'title = yongle_auto_settings_title', 'title = yongle_auto_artifact_settings_title', expected=1, count=1)
    artifact_menu = artifact_menu[:-1] + '''    option = {
        name = yongle_prison_back_auto
        hidden_effect = { trigger_event = yongle_auto.0001 }
    }
    option = { name = yongle_close }
}
'''
    hub = '''yongle_auto.0001 = {
    type = character_event
    title = yongle_auto_settings_title
    desc = yongle_auto_mode_desc
    theme = learning
    left_portrait = root
    trigger = { yongle_prison_owner_valid_trigger = yes }
    option = {
        name = yongle_auto_choose_people
        hidden_effect = { trigger_event = yongle_prison.0001 }
    }
    option = {
        name = yongle_auto_choose_artifacts
        hidden_effect = { trigger_event = yongle_auto.0005 }
    }
    option = { name = yongle_close }
}
'''
    text = text[:start] + hub + artifact_menu + text[end:]
    write(path, text, True)


def _write_prisoner_eligibility(write):
    triggers = '''
yongle_prison_owner_valid_trigger = {
    is_alive = yes
    is_ai = no
    NOT = { yongle_is_archive_keeper_trigger = yes }
    yongle_world_has_book_trigger = yes
}
yongle_prison_settings_book_valid_trigger = {
    trigger_if = {
        limit = { yongle_prison_owner_valid_trigger = yes exists = scope:yongle_world_book }
        any_character_artifact = { this = scope:yongle_world_book has_variable = yongle_is_encyclopedia }
    }
    trigger_else = { always = no }
}
yongle_prison_notices_allowed_trigger = {
    trigger_if = {
        limit = { exists = scope:yongle_world_book }
        scope:yongle_world_book = { NOT = { has_variable = yongle_prison_notices_muted } }
    }
    trigger_else = { always = yes }
}
# Prisoner scope; root is always the prospective collector, never the book.
yongle_prison_eligible_trigger = {
    is_alive = yes
    is_imprisoned = yes
    imprisoner = root
    NOT = { this = root }
    NOT = { yongle_is_archive_keeper_trigger = yes }
    NOT = { has_character_flag = yongle_world_recorded }
    NOT = { has_variable = yongle_world_category }
}
'''
    write('common/scripted_triggers/yongle_prison_triggers.txt', triggers, True)
    write('common/script_values/yongle_prison_values.txt', '''
yongle_prison_days_remaining = {
    value = var:yongle_prison_deadline
    subtract = current_date
    min = 1
    floor = yes
}
yongle_prison_count = {
    value = 0
    every_prisoner = { limit = { yongle_prison_eligible_trigger = yes } add = 1 }
}
''', True)


def _write_prisoner_effects(write):
    effects = '''
# Artifact scope. Reissuing a timer invalidates all older callbacks, including
# callbacks left by stop/start or ownership changes. No duplicate kill channel.
yongle_prison_schedule_effect = {
    if = {
        limit = { has_variable = yongle_prison_enabled has_variable = yongle_prison_deadline }
        if = { limit = { NOT = { has_variable = yongle_prison_generation } } set_variable = { name = yongle_prison_generation value = 0 } }
        change_variable = { name = yongle_prison_generation add = 1 }
        save_scope_value_as = { name = yongle_prison_ticket value = var:yongle_prison_generation }
        set_variable = { name = yongle_prison_due value = yes days = yongle_prison_days_remaining }
        trigger_event = { id = yongle_prison.0100 days = yongle_prison_days_remaining }
    }
}
yongle_prison_wait_two_weeks_effect = {
    set_variable = { name = yongle_prison_mode value = 1 }
    set_variable = { name = yongle_prison_deadline value = { value = current_date add = 14 } }
    yongle_prison_schedule_effect = yes
}
yongle_prison_monitor_effect = {
    set_variable = { name = yongle_prison_mode value = 2 }
    set_variable = { name = yongle_prison_deadline value = { value = current_date add = 180 } }
    yongle_prison_schedule_effect = yes
}
yongle_prison_stop_effect = {
    remove_variable = yongle_prison_enabled
    remove_variable = yongle_prison_deadline
    remove_variable = yongle_prison_due
    remove_variable = yongle_prison_mode
    remove_variable = yongle_prison_pending_subject
    if = { limit = { has_variable = yongle_prison_generation } change_variable = { name = yongle_prison_generation add = 1 } }
}

# Character root, with a real book and a still-imprisoned subject. Earlier slots
# win classification; the remaining reward classes follow in category order.
yongle_prison_choose_category_effect = {
    clear_saved_scope = yongle_world_category
''' + f'    save_scope_value_as = {{ name = yongle_world_category value = {FALLBACK_CATEGORY} }}\n'
    for slot in range(1, SLOTS + 1):
        effects += f'''    if = {{
        limit = {{
            scope:yongle_world_category = {FALLBACK_CATEGORY}
            scope:yongle_world_book = {{ has_variable = yongle_prison_priority_{slot} }}
        }}
'''
        for index, (cat, category) in enumerate(REWARD_CATEGORY_IDS.items()):
            branch = 'if' if index == 0 else 'else_if'
            effects += f'''        {branch} = {{
            limit = {{
                scope:yongle_world_book = {{ var:yongle_prison_priority_{slot} = {category} }}
                scope:yongle_world_subject = {{ yongle_world_{cat}_tier >= 1 }}
            }}
            save_scope_value_as = {{ name = yongle_world_category value = {category} }}
        }}
'''
        effects += '    }\n'
    for cat, category in REWARD_CATEGORY_IDS.items():
        effects += f'''    if = {{
        limit = {{ scope:yongle_world_category = {FALLBACK_CATEGORY} scope:yongle_world_subject = {{ yongle_world_{cat}_tier >= 1 }} }}
        save_scope_value_as = {{ name = yongle_world_category value = {category} }}
    }}
'''
    effects += '''}

# Character root. Save the named prisoner for the full reaction period.
yongle_prison_prepare_next_effect = {
    # Only a fresh book record proves this search selected a new prisoner.
    # A still-visible inherited subject scope must never schedule another job.
    scope:yongle_world_book = { remove_variable = yongle_prison_pending_subject }
    clear_saved_scope = yongle_world_subject
    random_prisoner = {
        limit = { yongle_prison_eligible_trigger = yes }
        save_scope_as = yongle_world_subject
        scope:yongle_world_book = {
            set_variable = { name = yongle_prison_pending_subject value = scope:yongle_world_subject }
        }
    }
    if = {
        limit = {
            scope:yongle_world_book = { has_variable = yongle_prison_pending_subject }
            exists = scope:yongle_world_subject
            scope:yongle_world_subject = { yongle_prison_eligible_trigger = yes }
        }
        scope:yongle_world_book = { yongle_prison_wait_two_weeks_effect = yes }
        if = {
            limit = { yongle_prison_notices_allowed_trigger = yes }
            send_interface_message = {
                type = yongle_notice_message
                title = yongle_prison_planned_title
                desc = yongle_prison_planned_desc
                right_icon = scope:yongle_world_subject
            }
        }
    }
    else = { yongle_prison_enter_monitor_effect = yes }
}
yongle_prison_enter_monitor_effect = {
    clear_saved_scope = yongle_prison_already_monitoring
    scope:yongle_world_book = {
        if = { limit = { has_variable = yongle_prison_mode var:yongle_prison_mode = 2 } save_scope_value_as = { name = yongle_prison_already_monitoring value = 1 } }
        remove_variable = yongle_prison_pending_subject
        yongle_prison_monitor_effect = yes
    }
    if = {
        limit = { NOT = { exists = scope:yongle_prison_already_monitoring } yongle_prison_notices_allowed_trigger = yes }
        send_interface_message = {
            type = yongle_notice_message
            title = yongle_prison_monitor_title
            desc = yongle_prison_monitor_desc
            right_icon = scope:yongle_world_book
        }
    }
}
yongle_prison_skipped_notice_effect = {
    if = {
        limit = { exists = scope:yongle_world_subject }
        send_interface_message = {
            type = yongle_failure_message
            title = yongle_prison_skipped_title
            desc = yongle_prison_skipped_desc
            right_icon = scope:yongle_world_subject
        }
    }
    else = {
        send_interface_message = {
            type = yongle_failure_message
            title = yongle_prison_skipped_title
            desc = yongle_prison_skipped_missing_desc
            right_icon = scope:yongle_world_book
        }
    }
}

# Revalidate the announced person; never substitute an unannounced prisoner.
yongle_prison_process_one_effect = {
    clear_saved_scope = yongle_world_subject
    scope:yongle_world_book = {
        var:yongle_prison_pending_subject ?= { save_scope_as = yongle_world_subject }
    }
    if = {
        limit = { exists = scope:yongle_world_subject scope:yongle_world_subject = { yongle_prison_eligible_trigger = yes } }
        yongle_prison_choose_category_effect = yes
        save_scope_value_as = { name = yongle_prison_automatic_entry value = yes }
        yongle_world_record_person_effect = yes
        clear_saved_scope = yongle_prison_automatic_entry
    }
    else_if = {
        limit = { yongle_prison_notices_allowed_trigger = yes }
        yongle_prison_skipped_notice_effect = yes
    }
    scope:yongle_world_book = { remove_variable = yongle_prison_pending_subject }
    yongle_prison_prepare_next_effect = yes
}
'''
    write('common/scripted_effects/yongle_prison_effects.txt', effects, True)


def _write_prisoner_events(write):
    # The authoritative processing event has a CHARACTER root, as does manual
    # capture. The artifact callback only validates its ticket and dispatches.
    events = '''namespace = yongle_prison

yongle_prison.0100 = {
    scope = artifact
    hidden = yes
    trigger = {
        has_variable = yongle_prison_enabled
        has_variable = yongle_prison_deadline
        var:yongle_prison_deadline <= current_date
        exists = scope:yongle_prison_ticket
        var:yongle_prison_generation = scope:yongle_prison_ticket
    }
    immediate = {
        save_scope_as = yongle_world_book
        if = {
            limit = { exists = artifact_owner artifact_owner = { is_alive = yes is_ai = no NOT = { yongle_is_archive_keeper_trigger = yes } } }
            artifact_owner = { trigger_event = yongle_prison.0101 }
        }
        else = { yongle_prison_stop_effect = yes }
    }
}
yongle_prison.0101 = {
    type = character_event
    hidden = yes
    trigger = {
        yongle_prison_owner_valid_trigger = yes
        exists = scope:yongle_world_book
        exists = scope:yongle_prison_ticket
        any_character_artifact = { this = scope:yongle_world_book has_variable = yongle_is_encyclopedia has_variable = yongle_prison_enabled has_variable = yongle_prison_deadline var:yongle_prison_deadline <= current_date var:yongle_prison_generation = scope:yongle_prison_ticket }
    }
    immediate = {
        if = {
            limit = { scope:yongle_world_book = { var:yongle_prison_mode = 2 } }
            # Discovering a new person announces a fresh two-week wait.
            yongle_prison_prepare_next_effect = yes
        }
        else = {
            # Invalidate before death on-actions; processing schedules the next.
            scope:yongle_world_book = { change_variable = { name = yongle_prison_generation add = 1 } }
            yongle_prison_process_one_effect = yes
        }
    }
}
'''
    events += _render_prisoner_settings_pages()
    for slot in range(1, SLOTS + 1):
        events += _render_prisoner_priority_picker(slot)
    write('events/yongle_prison_events.txt', events, True)


def _render_prisoner_settings_pages():
    events = f'''yongle_prison.0001 = {{
    type = character_event
    title = yongle_prison_title
    desc = yongle_prison_desc
    theme = learning
    trigger = {{ yongle_prison_owner_valid_trigger = yes }}
    immediate = {{
        yongle_find_or_create_effect = yes
        scope:yongle_current = {{ save_scope_as = yongle_world_book }}
    }}
    option = {{
        name = yongle_prison_priorities_open
        hidden_effect = {{ trigger_event = {settings_page(1)} }}
    }}
''' + '''    option = {
        name = yongle_prison_notices
        trigger = { yongle_prison_settings_book_valid_trigger = yes }
        hidden_effect = {
            if = {
                limit = { yongle_prison_settings_book_valid_trigger = yes }
                scope:yongle_world_book = {
                    if = {
                        limit = { has_variable = yongle_prison_notices_muted }
                        remove_variable = yongle_prison_notices_muted
                    }
                    else = { set_variable = { name = yongle_prison_notices_muted value = yes } }
                }
            }
            trigger_event = yongle_prison.0001
        }
    }
    option = {
        name = yongle_prison_start
        trigger = { yongle_prison_settings_book_valid_trigger = yes scope:yongle_world_book = { NOT = { has_variable = yongle_prison_enabled } } }
        custom_tooltip = yongle_prison_start_warning
        hidden_effect = {
            if = {
                limit = { yongle_prison_settings_book_valid_trigger = yes scope:yongle_world_book = { NOT = { has_variable = yongle_prison_enabled } } }
                scope:yongle_world_book = { set_variable = { name = yongle_prison_enabled value = yes } }
                yongle_prison_prepare_next_effect = yes
            }
            trigger_event = yongle_prison.0001
        }
    }
    option = {
        name = yongle_prison_stop
        trigger = { yongle_prison_settings_book_valid_trigger = yes scope:yongle_world_book = { has_variable = yongle_prison_enabled } }
        hidden_effect = {
            if = {
                limit = { yongle_prison_settings_book_valid_trigger = yes scope:yongle_world_book = { has_variable = yongle_prison_enabled } }
                scope:yongle_world_book = { yongle_prison_stop_effect = yes }
                if = {
                    limit = { yongle_prison_notices_allowed_trigger = yes }
                    send_interface_message = { type = yongle_notice_message title = yongle_prison_stopped_title desc = yongle_prison_stopped_desc right_icon = scope:yongle_world_book }
                }
            }
            trigger_event = yongle_prison.0001
        }
    }
    option = { name = yongle_prison_back_auto hidden_effect = { trigger_event = yongle_auto.0001 } }
    option = { name = yongle_close }
}
'''
    for first in range(1, SLOTS + 1, PRIORITIES_PER_PAGE):
        end = min(first + PRIORITIES_PER_PAGE, SLOTS + 1)
        page = settings_page(first)
        events += f'''{page} = {{
    type = character_event
    title = yongle_prison_priorities_open
    desc = yongle_prison_desc
    theme = learning
    trigger = {{ yongle_prison_owner_valid_trigger = yes }}
    immediate = {{
        yongle_find_or_create_effect = yes
        scope:yongle_current = {{ save_scope_as = yongle_world_book }}
    }}
'''
        for slot in range(first, end):
            events += f'    option = {{ name = yongle_prison_slot_{slot} hidden_effect = {{ trigger_event = yongle_prison.{10 + slot:04d} }} }}\n'
        if first > 1:
            events += f'    option = {{ name = yongle_world_previous_page hidden_effect = {{ trigger_event = {settings_page(first - 1)} }} }}\n'
        if end <= SLOTS:
            events += f'    option = {{ name = yongle_world_next_page hidden_effect = {{ trigger_event = {settings_page(end)} }} }}\n'
        events += '''    option = { name = yongle_prison_back_people hidden_effect = { trigger_event = yongle_prison.0001 } }
}
'''
    return events


def _render_prisoner_priority_picker(slot):
    page = settings_page(slot)
    events = f'''yongle_prison.{10 + slot:04d} = {{
    type = character_event
    title = yongle_prison_choose_{slot}
    desc = yongle_prison_choose_desc
    theme = learning
    trigger = {{ yongle_prison_owner_valid_trigger = yes }}
    immediate = {{ yongle_find_or_create_effect = yes scope:yongle_current = {{ save_scope_as = yongle_world_book }} }}
'''
    for cat, category in REWARD_CATEGORY_IDS.items():
        valid = 'yongle_prison_settings_book_valid_trigger = yes'
        if slot > 1:
            conditions = ' '.join(f'trigger_if = {{ limit = {{ has_variable = yongle_prison_priority_{earlier} }} NOT = {{ var:yongle_prison_priority_{earlier} = {category} }} }}' for earlier in range(1, slot))
            valid += f' scope:yongle_world_book = {{ {conditions} }}'
        events += f'''    option = {{
        name = yongle_world_cat_{cat}
        trigger = {{ {valid} }}
        hidden_effect = {{
            if = {{
                limit = {{ {valid} }}
                scope:yongle_world_book = {{
'''
        # A newly assigned category displaces the same category in a later slot.
        for other in range(slot + 1, SLOTS + 1):
            events += f'                    if = {{ limit = {{ has_variable = yongle_prison_priority_{other} var:yongle_prison_priority_{other} = {category} }} remove_variable = yongle_prison_priority_{other} }}\n'
        events += f'''                    set_variable = {{ name = yongle_prison_priority_{slot} value = {category} }}
                }}
            }}
            trigger_event = {page}
        }}
    }}
'''
    events += f'''    option = {{
        name = yongle_prison_unset
        trigger = {{ yongle_prison_settings_book_valid_trigger = yes scope:yongle_world_book = {{ has_variable = yongle_prison_priority_{slot} }} }}
        hidden_effect = {{
            if = {{
                limit = {{ yongle_prison_settings_book_valid_trigger = yes }}
                scope:yongle_world_book = {{ remove_variable = yongle_prison_priority_{slot} }}
            }}
            trigger_event = {page}
        }}
    }}
    option = {{ name = yongle_prison_back hidden_effect = {{ trigger_event = {page} }} }}
}}
'''
    return events


def _write_prisoner_status_and_hook(write):
    custom = ''
    for slot in range(1, SLOTS + 1):
        custom += f'yongle_prison_priority_{slot}_label = {{\n    type = artifact\n'
        for cat, category in REWARD_CATEGORY_IDS.items():
            custom += f'    text = {{ trigger = {{ has_variable = yongle_prison_priority_{slot} var:yongle_prison_priority_{slot} = {category} }} localization_key = yongle_world_cat_{cat} }}\n'
        custom += '    text = { localization_key = yongle_prison_unset }\n}\n'
    custom += '''yongle_prison_notice_status = {
    type = artifact
    text = { trigger = { has_variable = yongle_prison_notices_muted } localization_key = yongle_auto_notices_off }
    text = { localization_key = yongle_auto_notices_on }
}
yongle_prison_status = {
    type = artifact
    text = { trigger = { NOT = { has_variable = yongle_prison_enabled } } localization_key = yongle_prison_status_off }
    text = { trigger = { var:yongle_prison_mode = 2 } localization_key = yongle_prison_status_monitor }
    text = { localization_key = yongle_prison_status_waiting }
}
'''
    write('common/customizable_localization/yongle_prison_loc.txt', custom, True)
    write('common/on_action/yongle_prison_on_actions.txt', '''
on_artifact_changed_owner = { on_actions = { yongle_prison_book_changed_owner } }
yongle_prison_book_changed_owner = {
    trigger = { has_variable = yongle_is_encyclopedia has_variable = yongle_prison_enabled }
    effect = { yongle_prison_schedule_effect = yes }
}
''', True)


def _patch_book_transfer(write, mod):
    # Settings and the absolute deadline belong to the book. Never copy a live
    # callback ticket to a replacement object: schedule a fresh one instead.
    path = 'common/scripted_effects/yongle_world_effects.txt'
    text = (mod / path).read_text(encoding='utf-8-sig')
    marker = 'yongle_world_copy_book_effect = {\n    scope:yongle_form_source = {'
    assert text.count(marker) == 1
    copied = [f'yongle_prison_priority_{slot}' for slot in range(1, SLOTS + 1)] + ['yongle_prison_enabled', 'yongle_prison_mode', 'yongle_prison_deadline', 'yongle_prison_pending_subject', 'yongle_prison_notices_muted']
    extra = ''.join(f'\n        if = {{ limit = {{ has_variable = {key} }} scope:yongle_current = {{ set_variable = {{ name = {key} value = scope:yongle_form_source.var:{key} }} }} }}' for key in copied)
    text = PatchContext(path, 'prisoner_automation.patch').replace(text, marker, marker + extra, expected=1, count=1)
    marker = '    scope:yongle_current = {\n        yongle_world_prepare_book_effect = yes'
    assert text.count(marker) == 1
    text = PatchContext(path, 'prisoner_automation.patch').replace(text, marker, marker + '\n        yongle_prison_schedule_effect = yes', expected=1, count=1)
    write(path, text, True)


def _register_prisoner_text(loc, zh, en):
    loc('yongle_auto_mode_desc', '选择要自动编撰的对象。', 'Choose what to compile automatically.')
    loc('yongle_auto_choose_people', '人物', 'Characters')
    loc('yongle_auto_choose_artifacts', '宝物', 'Artifacts')
    loc('yongle_auto_artifact_settings_title', '永乐大典 · 宝物自动编撰', 'Yongle Encyclopedia: Automatic Artifact Compilation')
    zh.update({
        "yongle_auto_decision_desc": r"设置人物入画的分类优先级，或宝物自动编撰的品阶上限。\n\n宝物设置：[GetPlayer.Custom('yongle_auto_status')]\n[GetPlayer.Custom('yongle_auto_progress')]\n[GetPlayer.Custom('yongle_auto_interval_status')]",
        'yongle_auto_settings_effect': '选择人物或宝物，分别设置或停止自动编撰。停止宝物自动接单后，已开始的编撰仍会完成。',
        'yongle_auto_decision_tooltip': '设置人物或宝物的自动编撰',
    })
    en.update({
        "yongle_auto_decision_desc": r"Set classification priorities for prisoners or the rarity limit for automatic artifact compilation.\n\nArtifact setting: [GetPlayer.Custom('yongle_auto_status')]\n[GetPlayer.Custom('yongle_auto_progress')]\n[GetPlayer.Custom('yongle_auto_interval_status')]",
        'yongle_auto_settings_effect': 'Choose characters or artifacts to configure or stop their automatic collection. Stopping artifact automation allows compilation already underway to finish.',
        'yongle_auto_decision_tooltip': 'Configure automatic character or artifact collection',
    })
    loc('yongle_prison_open', '地牢囚犯一键入画', 'Automatic Prisoner Collection')
    loc('yongle_prison_title', '永乐大典 · 囚犯入画', 'Yongle Encyclopedia: Prisoners')
    loc('yongle_prison_notices', "[yongle_world_book.Custom('yongle_prison_notice_status')]", "[yongle_world_book.Custom('yongle_prison_notice_status')]")
    loc('yongle_prison_desc', r"[yongle_world_book.Custom('yongle_prison_status')]\n\n按优先级为囚犯归类，未指定的类别按默认顺序排在最后，均不符合则归入众生。每两周收录一人；无人时每半年查看一次，发现新人后再等两周。\n\n入画会结束囚犯的生命。", r"[yongle_world_book.Custom('yongle_prison_status')]\n\nClassify prisoners in priority order, then the unlisted classes in default order, then Mortals. Collect one every two weeks. With no prisoners, check every six months; new arrivals receive another two-week delay.\n\nEntering the painting ends a prisoner's life.")
    labels = ['最优先', '第二优先', '第三优先', '第四优先', '第五优先', '第六优先', '第七优先', '第八优先']
    labels = [labels[slot - 1] if slot <= len(labels) else f'第{slot}优先' for slot in range(1, SLOTS + 1)]
    for slot, label in enumerate(labels, 1):
        loc(f'yongle_prison_slot_{slot}', f"{label}：[yongle_world_book.Custom('yongle_prison_priority_{slot}_label')]", f"Priority {slot}: [yongle_world_book.Custom('yongle_prison_priority_{slot}_label')]")
        loc(f'yongle_prison_choose_{slot}', '选择' + label + '类别', f'Choose Priority {slot}')
    loc('yongle_prison_choose_desc', '前面已选的类别不会列在这里。重新选择会覆盖旧设置；若占用了后面的类别，后面那一项会清空。', 'Earlier choices are excluded. New choices replace saved settings; a conflicting later slot is cleared.')
    loc('yongle_prison_unset', '未设置', 'Not Set')
    loc('yongle_prison_start', '开启囚犯入画', 'Start Prisoner Collection')
    loc('yongle_prison_stop', '停止囚犯入画', 'Stop Prisoner Collection')
    loc('yongle_prison_start_warning', '开启后，每两周将一名仍由你关押的囚犯收入画中。', 'After enabling, take one prisoner still in your custody every two weeks.')
    loc('yongle_prison_back', '返回优先级设置。', 'Back to Priorities.')
    loc('yongle_prison_back_auto', '返回自动编撰。', 'Back to Automatic Compilation.')
    loc('yongle_prison_priorities_open', '优先级', 'Priorities')
    loc('yongle_prison_back_people', '返回自动入画。', 'Back to Automatic Entry.')
    loc('yongle_prison_status_off', '囚犯入画已停止。', 'Prisoner collection is stopped.')
    loc('yongle_prison_status_monitor', "每半年查看地牢。下次查看：[GetCurrentDateWithDiff( GetVarTimeRemaining( ROOT.Artifact.MakeScope, 'yongle_prison_due') )]", "Checking every six months. Next check: [GetCurrentDateWithDiff( GetVarTimeRemaining( ROOT.Artifact.MakeScope, 'yongle_prison_due') )]")
    loc('yongle_prison_status_waiting', "下次入画：[GetCurrentDateWithDiff( GetVarTimeRemaining( ROOT.Artifact.MakeScope, 'yongle_prison_due') )]", "Next collection: [GetCurrentDateWithDiff( GetVarTimeRemaining( ROOT.Artifact.MakeScope, 'yongle_prison_due') )]")
    loc('yongle_prison_planned_title', '囚犯入画 · 已安排', 'Prisoner Collection: Scheduled')
    loc('yongle_prison_planned_desc', r"[yongle_world_subject.GetTitledFirstName]将在[GetCurrentDateWithDiff( GetVarTimeRemaining( yongle_world_book.MakeScope, 'yongle_prison_due') )]收入[yongle_world_book.GetName]。", r"[yongle_world_subject.GetTitledFirstName] will enter [yongle_world_book.GetName] on [GetCurrentDateWithDiff( GetVarTimeRemaining( yongle_world_book.MakeScope, 'yongle_prison_due') )].")
    loc('yongle_prison_skipped_title', '囚犯入画 · 已跳过', 'Prisoner Collection: Skipped')
    loc('yongle_prison_skipped_desc', '[yongle_world_subject.GetTitledFirstName]已不符合收录条件，取消此次入画。典籍：[yongle_world_book.GetName]。', '[yongle_world_subject.GetTitledFirstName] is no longer eligible. This collection was cancelled. Book: [yongle_world_book.GetName].')
    loc('yongle_prison_skipped_missing_desc', '原定囚犯已不可收录，取消此次入画。典籍：[yongle_world_book.GetName]。', 'The scheduled prisoner is no longer available. This collection was cancelled. Book: [yongle_world_book.GetName].')
    loc('yongle_prison_monitor_title', '囚犯入画 · 查看地牢', 'Prisoner Collection: Monitoring')
    loc('yongle_prison_monitor_desc', r"暂无可收录囚犯，将在[GetCurrentDateWithDiff( GetVarTimeRemaining( yongle_world_book.MakeScope, 'yongle_prison_due') )]再次查看。典籍：[yongle_world_book.GetName]。", r"No eligible prisoners. Next check: [GetCurrentDateWithDiff( GetVarTimeRemaining( yongle_world_book.MakeScope, 'yongle_prison_due') )]. Book: [yongle_world_book.GetName].")
    loc('yongle_prison_stopped_title', '囚犯入画 · 已停止', 'Prisoner Collection: Stopped')
    loc('yongle_prison_stopped_desc', '已停止[yongle_world_book.GetName]的囚犯入画安排。', 'Prisoner collection for [yongle_world_book.GetName] has stopped.')
