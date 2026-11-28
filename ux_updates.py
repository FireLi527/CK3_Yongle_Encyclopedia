"""Visible availability dates and delayed story transitions."""
from script_patch import PatchContext

import re


def wait_event(event_id, days):
    return f'''hidden_effect = {{
            remove_character_flag = yongle_research_busy
            add_character_flag = {{ flag = yongle_research_busy days = 30 }}
            set_variable = {{ name = yongle_research_due value = yes days = {days} }}
            trigger_event = {{ id = yongle_research.{event_id} days = {days} }}
        }}'''


def update_ux(write, effects, events, search, zh, en):
    # Search internals must never be walked by the option-tooltip evaluator.
    events = PatchContext('events/yongle_research_events.txt', 'ux_updates.patch').replace(events, 'yongle_find_scholars_effect = yes', wait_event('0026', 3), expected=3)
    events = PatchContext('events/yongle_research_events.txt', 'ux_updates.patch').replace(events, 'yongle_begin_remote_search_effect = yes', wait_event('0027', 5), expected=1)
    events = PatchContext('events/yongle_research_events.txt', 'ux_updates.patch').replace(events, 'trigger_event = yongle_research.0021', wait_event('0021', 2), expected=1)
    events = PatchContext('events/yongle_research_events.txt', 'ux_updates.patch').replace(events, 'trigger_event = yongle_research.0004', wait_event('0004', 2), expected=1)
    # Contact is an actual trip/letter, while Back only navigates the menu.
    for contact, days in [('0001', 2), ('0002', 5)]:
        # Replace only the contact in named candidate options, not notifications.
        pattern = r'(scope:yongle_candidate_\d = \{ save_scope_as = yongle_scholar \}\s*)trigger_event = yongle_research\.' + contact
        events = PatchContext('events/yongle_research_events.txt', 'ux_updates.contact_delays').replace_regex(events, pattern, lambda m: m[1] + wait_event('01' + contact[-2:], days), expected=3)

    from search_optimization import remove_block
    search = remove_block(search, 'yongle_next_local_page_effect')

    effects = PatchContext('common/scripted_effects/yongle_research_effects.txt', 'ux_updates.patch').replace(effects, 'trigger_event = yongle_research.0010', '''set_variable = { name = yongle_research_due value = yes days = 1 }
        trigger_event = { id = yongle_research.0010 days = 1 }''', expected=1)
    effects = PatchContext('common/scripted_effects/yongle_research_effects.txt', 'ux_updates.patch').replace(effects, '''        scope:yongle_scholar = {
            duel = {''', '''        set_variable = { name = yongle_research_due value = yes days = 3 }
        scope:yongle_scholar = {
            duel = {''', expected=1)
    for result in ('0031', '0032'):
        effects = PatchContext('common/scripted_effects/yongle_research_effects.txt', 'ux_updates.patch').replace(effects, 'scope:yongle_owner = { trigger_event = yongle_research.' + result + ' }', 'scope:yongle_owner = { trigger_event = { id = yongle_research.01' + result[-2:] + ' days = 3 } }', expected=1)
    # The fee was transferred before the delayed challenge result.
    # Completion validates the helper and artifact, not the remaining balance.
    events += '''
yongle_research.0026 = {
    type = character_event
    hidden = yes
    immediate = {
        if = {
            limit = { yongle_job_valid_trigger = yes }
            yongle_find_scholars_effect = yes
        }
        else = { trigger_event = yongle_research.0013 }
    }
}
yongle_research.0027 = {
    type = character_event
    hidden = yes
    immediate = {
        if = {
            limit = { yongle_job_valid_trigger = yes }
            yongle_begin_remote_search_effect = yes
        }
        else = { trigger_event = yongle_research.0013 }
    }
}
'''
    # Delayed contacts/results retain ownership and living-character checks.
    for result in ('0001', '0002', '0031', '0032'):
        validation = 'yongle_helper_still_valid_trigger = yes' if result == '0031' else 'yongle_job_valid_trigger = yes'
        events += f'''
yongle_research.01{result[-2:]} = {{
    type = character_event
    hidden = yes
    immediate = {{
        if = {{
            limit = {{
                {validation}
                exists = scope:yongle_scholar
                scope:yongle_scholar = {{ is_alive = yes }}
            }}
            trigger_event = yongle_research.{result}
        }}
        else = {{ trigger_event = yongle_research.0013 }}
    }}
}}
'''
    search = PatchContext('common/scripted_effects/yongle_search_effects.txt', 'ux_updates.patch').replace(search, 'trigger_event = { id = yongle_research.0023 days = 1 }', '''set_variable = { name = yongle_research_due value = yes days = 1 }
            trigger_event = { id = yongle_research.0023 days = 1 }''', expected=1)
    search = PatchContext('common/scripted_effects/yongle_search_effects.txt', 'ux_updates.patch').replace(search, 'trigger_event = { id = yongle_research.0025 days = 1 }', '''set_variable = { name = yongle_research_due value = yes days = 1 }
            trigger_event = { id = yongle_research.0025 days = 1 }''', expected=1)

    # Use the player directly in UI localization, instead of relying on THIS
    # surviving a scripted-trigger tooltip's scope stack.
    for language in (zh, en):
        for key in ('yongle_compile_date_tt', 'yongle_research_date_tt', 'yongle_cooldown_date_tt'):
            language[key] = language[key].replace('THIS.Char.MakeScope', 'GetPlayer.MakeScope')
    zh.update({
        'yongle_research_back': '返回',
        'yongle_research_date_tt': "预计可继续：#V [GetCurrentDateWithDiff( GetVarTimeRemaining( GetPlayer.MakeScope, 'yongle_research_due') )]#!",
        'yongle_availability_none': '',
        'yongle_availability_pending': '等候下一步消息。',
        'yongle_availability_legacy': '原有休整尚未结束。',
    })
    en.update({
        'yongle_research_back': 'Back',
        'yongle_research_date_tt': "Next update: #V [GetCurrentDateWithDiff( GetVarTimeRemaining( GetPlayer.MakeScope, 'yongle_research_due') )]#!",
        'yongle_availability_none': '',
        'yongle_availability_pending': 'Awaiting the next update.',
        'yongle_availability_legacy': 'The existing rest period has not ended.',
    })
    write('common/customizable_localization/yongle_availability.txt', '''
yongle_availability = {
    type = character
    text = {
        trigger = { has_variable = yongle_compile_due }
        localization_key = yongle_compile_date_tt
    }
    text = {
        trigger = { has_variable = yongle_research_due }
        localization_key = yongle_research_date_tt
    }
    text = {
        trigger = { has_variable = yongle_cooldown_due }
        localization_key = yongle_cooldown_date_tt
    }
    text = {
        trigger = { has_character_flag = yongle_research_busy }
        localization_key = yongle_availability_pending
    }
    text = {
        trigger = { has_character_flag = yongle_record_cooldown }
        localization_key = yongle_availability_legacy
    }
    text = { localization_key = yongle_availability_none }
}
''', True)
    write('common/scripted_effects/yongle_research_effects.txt', effects, True)
    write('common/scripted_effects/yongle_search_effects.txt', search, True)
    write('events/yongle_research_events.txt', events, True)
    return effects, events, search
