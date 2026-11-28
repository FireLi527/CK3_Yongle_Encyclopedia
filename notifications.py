"""Use expandable feed messages centred on the artifact being researched."""
from script_patch import PatchContext



def write_notifications(write, mod, zh, en):
    def read(path):
        return (mod / path).read_text(encoding='utf-8-sig')

    write('common/messages/yongle_messages.txt', '''
yongle_notice_message = {
    display = feed
    title = event_message_title
    desc = event_message_text
    icon = "artifact"
    style = neutral
    combine_into_one = no
}
yongle_success_message = {
    display = feed
    title = event_message_title
    desc = event_message_text
    icon = "artifact"
    style = good
    combine_into_one = no
}
yongle_failure_message = {
    display = feed
    title = event_message_title
    desc = event_message_text
    icon = "artifact"
    style = bad
    combine_into_one = no
}
''', True)
    path = 'common/scripted_effects/yongle_effects.txt'
    text = read(path)
    assert text.count('send_interface_toast = {') == 1
    text = PatchContext(path, 'notifications.patch').replace(PatchContext(path, 'notifications.patch').replace(PatchContext(path, 'notifications.patch').replace(PatchContext(path, 'notifications.patch').replace(text, '    send_interface_toast = {', '''    if = {
        limit = { NOT = { exists = scope:yongle_compiler } }
        save_scope_as = yongle_compiler
    }
    send_interface_message = {''', expected=1), 'type = event_toast_effect_neutral', 'type = yongle_success_message', expected=1), 'left_icon = root', 'right_icon = scope:yongle_notification_artifact', expected=1), 'custom_tooltip = yongle_fed_desc', 'desc = yongle_fed_desc', expected=1)
    write(path, text, True)
    path = 'common/scripted_effects/yongle_auto_effects.txt'
    text = read(path)
    for kind in ('success', 'failure'):
        old = f'''    send_interface_toast = {{
        type = event_toast_effect_neutral
        title = yongle_auto_{kind}_title
        left_icon = root
        custom_tooltip = yongle_auto_{kind}_desc
    }}'''
        new = f'''    send_interface_message = {{
        type = yongle_{kind}_message
        title = yongle_auto_{kind}_title
        right_icon = scope:yongle_notification_artifact
        desc = yongle_auto_{kind}_desc
    }}'''
        assert text.count(old) == 1
        text = PatchContext(path, 'notifications.patch').replace(text, old, new, expected=1)
    write(path, text, True)
    path = 'common/scripted_effects/yongle_research_effects.txt'
    text = read(path)
    marker = '    else = { scope:yongle_scholar = { save_scope_as = yongle_compiler } }'
    assert text.count(marker) == 1
    text = PatchContext(path, 'notifications.patch').replace(text, marker, marker + '''
    if = {
        limit = { has_character_flag = yongle_auto_job }
        set_variable = { name = yongle_auto_compiler value = scope:yongle_compiler }
    }
    send_interface_message = {
        type = yongle_notice_message
        title = yongle_compile_started_title
        right_icon = scope:yongle_notification_artifact
        desc = yongle_compile_started_desc
    }''', expected=1)
    marker = '        pay_short_term_gold = { target = scope:yongle_scholar gold = yongle_helper_fee }'
    assert text.count(marker) == 1
    text = PatchContext(path, 'notifications.patch').replace(text, marker, marker + '''
        send_interface_message = {
            type = yongle_notice_message
            title = yongle_research_started_title
            right_icon = scope:yongle_notification_artifact
            desc = yongle_helper_started_desc
        }''', expected=1)
    write(path, text, True)
    path = 'events/yongle_research_events.txt'
    text = read(path)
    marker = '        set_variable = { name = yongle_research_due value = yes days = 7 }'
    assert text.count(marker) == 1
    text = PatchContext(path, 'notifications.patch').replace(text, marker, marker + '''
        send_interface_message = {
            type = yongle_notice_message
            title = yongle_research_started_title
            right_icon = scope:yongle_notification_artifact
            desc = yongle_self_started_desc
        }''', expected=1)
    write(path, text, True)
    zh.update({
        'yongle_research_started_title': '永乐大典 · 开始考订',
        'yongle_helper_started_desc': '[yongle_scholar.GetTitledFirstName]开始考订宝物。',
        'yongle_self_started_desc': '[ROOT.Char.GetTitledFirstName]开始考订宝物。',
        'yongle_compile_started_title': '永乐大典 · 开始编撰',
        'yongle_compile_started_desc': '[yongle_compiler.GetTitledFirstName]着手编撰新的篇章。',
        'yongle_auto_success_desc': '[yongle_scholar.GetTitledFirstName]的考订通过。',
    })
    en.update({
        'yongle_research_started_title': 'Research Started',
        'yongle_helper_started_desc': '[yongle_scholar.GetTitledFirstName] has started researching the artifact.',
        'yongle_self_started_desc': '[ROOT.Char.GetTitledFirstName] has started researching the artifact.',
        'yongle_compile_started_title': 'Compilation Started',
        'yongle_compile_started_desc': '[yongle_compiler.GetTitledFirstName] has begun compiling a new entry.',
        'yongle_auto_success_desc': '[yongle_scholar.GetTitledFirstName] passed the research challenge.',
    })
