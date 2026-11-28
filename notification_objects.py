"""Attach native artifact links without replacing player-authored message text."""
from script_patch import PatchContext

import re
from textwrap import dedent, indent
from script_blocks import blocks


def _message_block(content):
    return 'send_interface_message = {\n' + indent(dedent(content).strip(), '    ') + '\n}'


def write_notification_objects(write, mod, zh, en):
    from localization_layout import LAYOUT

    write('common/scripted_effects/yongle_notification_effects.txt', '''
yongle_save_notification_object_effect = {
    clear_saved_scope = yongle_notification_artifact
    scope:yongle_food ?= {
        if = {
            limit = { exists = artifact_owner }
            save_scope_as = yongle_notification_artifact
        }
    }
    if = {
        limit = { NOT = { exists = scope:yongle_notification_artifact } }
        var:yongle_pending_food ?= {
            if = {
                limit = { exists = artifact_owner }
                save_scope_as = yongle_notification_artifact
            }
        }
    }
}
''', True)
    linked_keys = {'yongle_auto_no_funds_desc', 'yongle_compile_done_desc'}
    for path in (
        'common/scripted_effects/yongle_effects.txt',
        'common/scripted_effects/yongle_auto_effects.txt',
        'common/scripted_effects/yongle_research_effects.txt',
        'events/yongle_research_events.txt',
    ):
        text = (mod / path).read_text(encoding='utf-8-sig')
        # Snapshot at message creation, before any later job can change the target.
        edits = []

        def find_messages(fragment, offset=0):
            for name, start, opening, end in blocks(fragment):
                if name == 'send_interface_message':
                    body = fragment[opening + 1:end - 1]
                    assert 'right_icon = scope:yongle_notification_artifact' in body
                    desc = re.search(r'(?m)^\s*desc\s*=\s*(yongle\w+)\s*$', body)
                    assert desc, path
                    key = desc[1]
                    linked = body[:desc.start(1)] + key + '_with_artifact' + body[desc.end(1):]
                    linked_keys.add(key)
                    no_icon = PatchContext(path, 'notification_objects.right_icon').replace_regex(body, r'(?m)^\s*right_icon\s*=\s*scope:yongle_notification_artifact\s*$', '', expected=1)
                    replacement = (
                        'yongle_save_notification_object_effect = yes\n'
                        'if = {\n'
                        '    limit = { exists = scope:yongle_notification_artifact }\n'
                        + indent(_message_block(linked), '    ') + '\n'
                        '}\nelse = {\n'
                        + indent(_message_block(no_icon), '    ') + '\n}'
                    )
                    replacement = ('if = {\n'
                                   '    limit = { yongle_auto_artifact_notices_allowed_trigger = yes }\n'
                                   + indent(replacement, '    ') + '\n}')
                    padding = re.match(r'[ \t]*', fragment[start:])[0]
                    replacement = indent(replacement, padding)
                    edits.append((offset + start, offset + end, replacement))
                else:
                    find_messages(fragment[opening + 1:end - 1], offset + opening + 1)
        find_messages(text)
        assert edits, path
        for start, end, replacement in sorted(edits, reverse=True):
            text = text[:start] + replacement + text[end:]
        if path.endswith('yongle_auto_effects.txt'):
            marker = '        yongle_auto_stop_scheduling_effect = yes'
            assert text.count(marker) == 1
            text = PatchContext(path, 'notification_objects.patch').replace(text, marker, '        yongle_save_notification_object_effect = yes\n' + marker, expected=1)
        write(path, text, True)

    write('common/customizable_localization/yongle_notification_objects.txt', '''
yongle_notification_pending_object = {
    type = character
    text = {
        trigger = {
            trigger_if = {
                limit = { exists = var:yongle_pending_food }
                var:yongle_pending_food = { exists = artifact_owner }
            }
            trigger_else = { always = no }
        }
        localization_key = yongle_notification_pending_object_link
    }
    text = { localization_key = yongle_notification_object_none }
}
''', True)
    values = {
        'yongle_notification_object_link': (r'\n当前宝物：[yongle_notification_artifact.GetName]', r'\nCurrent artifact: [yongle_notification_artifact.GetName]'),
        'yongle_notification_pending_object_link': (r"\n当前宝物：[ROOT.Char.MakeScope.Var('yongle_pending_food').Artifact.GetName]", r"\nCurrent artifact: [ROOT.Char.MakeScope.Var('yongle_pending_food').Artifact.GetName]"),
        'yongle_notification_object_none': ('', ''),
    }
    for key, (chinese, english) in values.items():
        zh[key] = chinese
        en[key] = english
    for _, groups in LAYOUT:
        if any('yongle_auto_no_funds_title' in keys.split() for _, keys in groups):
            groups.append(('自动编撰提示：当前宝物原版超链接；无对象时留空', ' '.join(values)))
            break
    else:
        raise AssertionError('Missing automatic-compilation localization section')

    legacy_custom = "[ROOT.Char.Custom('yongle_notification_object')]"
    legacy_conditional = "[AddLocalizationIf( yongle_notification_artifact.IsValid, 'yongle_notification_object_link' )]"
    for key in sorted(linked_keys):
        for language in (zh, en):
            # Resolve in the parent message, not a nested localization function.
            base = language[key].replace(legacy_custom, '').replace(legacy_conditional, '')
            language[key] = base
            language[key + '_with_artifact'] = base + language['yongle_notification_object_link']
    for _, groups in LAYOUT:
        if any('yongle_auto_no_funds_title' in keys.split() for _, keys in groups):
            groups.append(('有效宝物消息正文：复用玩家正文与原版超链接',
                           ' '.join(key + '_with_artifact' for key in sorted(linked_keys))))
            break
    for path, key in (
        ('events/yongle_auto_events.txt', 'yongle_auto_no_funds_desc'),
        ('events/yongle_research_events.txt', 'yongle_compile_done_desc'),
    ):
        text = (mod / path).read_text(encoding='utf-8-sig')
        marker = '    desc = ' + key
        assert text.count(marker) == 1
        text = PatchContext(path, 'notification_objects.patch').replace(text, marker, f'''    desc = {{
        first_valid = {{
            triggered_desc = {{
                trigger = {{ exists = scope:yongle_notification_artifact }}
                desc = {key}_with_artifact
            }}
            desc = {key}
        }}
    }}''', expected=1)
        write(path, text, True)
    for key in ('yongle_auto_progress_working', 'yongle_auto_progress_manual',
                'yongle_auto_settings_desc', 'yongle_auto_decision_tooltip'):
        for language in (zh, en):
            token = "[ROOT.Char.Custom('yongle_notification_pending_object')]"
            if token not in language[key]:
                language[key] += token


def check_notification_objects(mod, zh):
    paths = ('common/scripted_effects/yongle_effects.txt',
             'common/scripted_effects/yongle_auto_effects.txt',
             'common/scripted_effects/yongle_research_effects.txt',
             'events/yongle_research_events.txt')
    for path in paths:
        counts = [0, 0]
        def visit(text, guarded=False, can_notify=False):
            for name, _, opening, end in blocks(text):
                body = text[opening + 1:end - 1]
                if name == 'send_interface_message':
                    assert can_notify, path
                    key = re.search(r'\bdesc\s*=\s*(yongle\w+)', body)[1]
                    assert 'AddLocalizationIf' not in zh[key]
                    if 'right_icon' in body:
                        assert guarded and key.endswith('_with_artifact'), (path, key)
                        assert '[yongle_notification_artifact.GetName]' in zh[key]
                        assert zh[key] == zh[key.removesuffix('_with_artifact')] + zh['yongle_notification_object_link']
                        counts[0] += 1
                    else:
                        assert 'yongle_notification_artifact' not in zh[key]
                        counts[1] += 1
                else:
                    has_guard = name == 'if' and 'limit = { exists = scope:yongle_notification_artifact }' in body
                    check_notices = name == 'if' and body.strip().startswith('limit = { yongle_auto_artifact_notices_allowed_trigger = yes }')
                    visit(body, guarded or has_guard, can_notify or check_notices)
        visit((mod / path).read_text(encoding='utf-8-sig'))
        assert counts[0] > 0 and counts[0] == counts[1], (path, counts)
    helper = (mod / 'common/scripted_effects/yongle_notification_effects.txt').read_text(encoding='utf-8-sig')
    assert helper.count('limit = { exists = artifact_owner }') == 2
    assert 'set_variable' not in helper
    events = (mod / 'events/yongle_auto_events.txt').read_text(encoding='utf-8-sig')
    assert 'desc = yongle_auto_no_funds_desc_with_artifact' in events
