"""Bounded, resumable interpreter searches; saved event lists retain the cursor."""
import re
from script_patch import PatchContext


def remove_block(text, key):
    source = ('common/scripted_effects/yongle_research_effects.txt'
              if key.endswith('_effect') else 'events/yongle_research_events.txt')
    return PatchContext(source, 'search_optimization.remove_block').replace_block(text,key,'')


def optimize_search(write, effects, events, zh, en):
    effects = remove_block(effects, 'yongle_find_scholars_effect')
    effects = PatchContext('common/scripted_effects/yongle_research_effects.txt', 'search_optimization.patch').replace(effects, '        remove_variable = yongle_research_due', '''        remove_variable = yongle_research_due
        remove_variable = yongle_remote_search_initialized
        remove_variable = yongle_search_count
        remove_variable = yongle_checks_left
        remove_variable = yongle_rulers_checked''', expected=1)
    for number in ('0020', '0021', '0022'):
        events = remove_block(events, 'yongle_research.' + number)

    basic = '''is_alive = yes is_adult = yes is_imprisoned = no
        NOT = { has_trait = incapable }'''
    search = '''
yongle_find_scholars_effect = {
    clear_saved_scope = yongle_scholar
    remove_variable = yongle_remote_search_initialized
'''
    for name in ('local_choices', 'remote_choices', 'local_pending', 'remote_pending', 'remote_rulers'):
        search += f'    every_in_list = {{ list = yongle_{name} remove_from_list = yongle_{name} }}\n'
    search += '''    every_courtier_or_guest = {
        limit = { ''' + basic + ''' }
        add_to_list = yongle_local_pending
    }
    yongle_show_local_search_effect = yes
}
'''
    # Checks are inside the loop body: subsequent items see the updated budget.
    # Putting the budget in the iterator's limit can preselect the entire list.
    for place in ('local', 'remote'):
        search += f'''
yongle_fill_{place}_choices_effect = {{
    every_in_list = {{
        list = yongle_{place}_pending
        if = {{
            limit = {{ scope:yongle_owner = {{ var:yongle_search_count < 3 var:yongle_checks_left > 0 }} }}
            scope:yongle_owner = {{ change_variable = {{ name = yongle_checks_left subtract = 1 }} }}
            if = {{
                limit = {{ yongle_scholar_qualified_trigger = yes }}
                add_to_list = yongle_{place}_choices
                scope:yongle_owner = {{ change_variable = {{ name = yongle_search_count add = 1 }} }}
            }}
            remove_from_list = yongle_{place}_pending
        }}
    }}
}}
'''
    search += '''
yongle_show_local_search_effect = {
    if = {
        limit = { yongle_job_valid_trigger = yes }
        set_variable = { name = yongle_checks_left value = 32 }
        set_variable = { name = yongle_search_count value = 0 }
        every_in_list = {
            list = yongle_local_choices
            scope:yongle_owner = { change_variable = { name = yongle_search_count add = 1 } }
        }
        yongle_fill_local_choices_effect = yes
        if = {
            limit = { any_in_list = { list = yongle_local_choices always = yes } }
            trigger_event = yongle_research.0020
        }
        else_if = {
            limit = { any_in_list = { list = yongle_local_pending always = yes } }
            remove_character_flag = yongle_research_busy
            add_character_flag = { flag = yongle_research_busy days = 30 }
            trigger_event = { id = yongle_research.0025 days = 1 }
        }
        else_if = {
            limit = { any_vassal_or_below = { always = yes } }
            trigger_event = yongle_research.0020
        }
        else = { trigger_event = yongle_research.0003 }
    }
    else = { trigger_event = yongle_research.0013 }
}
yongle_next_local_page_effect = {
    set_variable = { name = yongle_checks_left value = 32 }
    set_variable = { name = yongle_search_count value = 0 }
    every_in_list = {
        list = yongle_local_choices
        scope:yongle_owner = { change_variable = { name = yongle_search_count add = 1 } }
    }
    yongle_fill_local_choices_effect = yes
    if = {
        limit = { any_in_list = { list = yongle_local_choices always = yes } }
        trigger_event = yongle_research.0021
    }
    else_if = {
        limit = { any_in_list = { list = yongle_local_pending always = yes } }
        remove_character_flag = yongle_research_busy
        add_character_flag = { flag = yongle_research_busy days = 30 }
        trigger_event = { id = yongle_research.0025 days = 1 }
    }
    else_if = {
        limit = { any_vassal_or_below = { always = yes } }
        trigger_event = yongle_research.0020
    }
    else = { trigger_event = yongle_research.0003 }
}
yongle_begin_remote_search_effect = {
    if = {
        limit = { NOT = { has_variable = yongle_remote_search_initialized } }
        set_variable = { name = yongle_remote_search_initialized value = yes }
        # No artifact qualification is evaluated while collecting ruler scopes.
        every_vassal_or_below = { add_to_list = yongle_remote_rulers }
    }
    yongle_search_remote_batch_effect = yes
}
yongle_search_remote_batch_effect = {
    if = {
        limit = { yongle_job_valid_trigger = yes }
        set_variable = { name = yongle_checks_left value = 32 }
        set_variable = { name = yongle_search_count value = 0 }
        set_variable = { name = yongle_rulers_checked value = 0 }
        every_in_list = {
            list = yongle_remote_choices
            scope:yongle_owner = { change_variable = { name = yongle_search_count add = 1 } }
        }
        yongle_fill_remote_choices_effect = yes
        every_in_list = {
            list = yongle_remote_rulers
            if = {
                limit = {
                    scope:yongle_owner = {
                        var:yongle_search_count < 3
                        var:yongle_checks_left > 0
                        var:yongle_rulers_checked < 4
                    }
                }
                if = { limit = { ''' + basic + ''' } add_to_list = yongle_remote_pending }
                every_courtier_or_guest = {
                    limit = { ''' + basic + ''' }
                    add_to_list = yongle_remote_pending
                }
                remove_from_list = yongle_remote_rulers
                scope:yongle_owner = {
                    change_variable = { name = yongle_rulers_checked add = 1 }
                    yongle_fill_remote_choices_effect = yes
                }
            }
        }
        if = {
            limit = { any_in_list = { list = yongle_remote_choices always = yes } }
            trigger_event = yongle_research.0022
        }
        else_if = {
            limit = {
                OR = {
                    any_in_list = { list = yongle_remote_pending always = yes }
                    any_in_list = { list = yongle_remote_rulers always = yes }
                }
            }
            remove_character_flag = yongle_research_busy
            add_character_flag = { flag = yongle_research_busy days = 30 }
            trigger_event = { id = yongle_research.0023 days = 1 }
        }
        else = { trigger_event = yongle_research.0003 }
    }
    else = { trigger_event = yongle_research.0013 }
}
'''
    events += '''
yongle_research.0020 = {
    type = character_event
    title = yongle_research_help_title
    desc = {
        triggered_desc = {
            trigger = { any_in_list = { list = yongle_local_choices always = yes } }
            desc = yongle_research_local_rumour
        }
        triggered_desc = {
            trigger = { any_vassal_or_below = { always = yes } }
            desc = yongle_research_remote_rumour
        }
    }
    theme = learning
    left_portrait = root
    option = {
        name = yongle_research_visit_court
        trigger = { any_in_list = { list = yongle_local_choices always = yes } }
        trigger_event = yongle_research.0021
    }
    option = {
        name = yongle_research_write_abroad
        trigger = { any_vassal_or_below = { always = yes } }
        yongle_begin_remote_search_effect = yes
    }
    option = { name = yongle_research_abandon yongle_abandon_research_effect = yes }
}
yongle_research.0023 = {
    type = character_event
    hidden = yes
    immediate = { yongle_search_remote_batch_effect = yes }
}
yongle_research.0025 = {
    type = character_event
    hidden = yes
    immediate = { yongle_show_local_search_effect = yes }
}
'''
    for event_id, place, confirmation in [('0021', 'local', '0001'), ('0022', 'remote', '0002')]:
        next_effect = 'yongle_next_local_page_effect' if place == 'local' else 'yongle_search_remote_batch_effect'
        events += f'''
yongle_research.{event_id} = {{
    type = character_event
    title = yongle_research_choose_title
    desc = yongle_research_choose_desc
    theme = learning
    left_portrait = root
    immediate = {{
'''
        for slot in range(1, 4):
            events += f'''        clear_saved_scope = yongle_candidate_{slot}
        ordered_in_list = {{
            list = yongle_{place}_choices
            limit = {{ is_alive = yes }}
            order_by = learning
            max = 1
            save_scope_as = yongle_candidate_{slot}
            remove_from_list = yongle_{place}_choices
        }}
'''
        events += '    }\n'
        for slot in range(1, 4):
            events += f'''    option = {{
        name = yongle_research_choose_{slot}
        trigger = {{ exists = scope:yongle_candidate_{slot} }}
        scope:yongle_candidate_{slot} = {{ save_scope_as = yongle_scholar }}
        trigger_event = yongle_research.{confirmation}
    }}
'''
        events += "    option = { name = yongle_research_back\n"
        events += "        hidden_effect = {\n"
        for slot in range(1, 4):
            events += f'''            scope:yongle_candidate_{slot} ?= {{ add_to_list = yongle_{place}_choices }}
'''
        events += "        }\n        trigger_event = yongle_research.0020\n    }\n}\n"
    zh['yongle_research_remote_rumour'] = '也可以写信，请各地的书吏替我打听。'
    en['yongle_research_remote_rumour'] = 'I could also write to clerks elsewhere and ask them to make inquiries.'
    write('common/scripted_effects/yongle_research_effects.txt', effects, True)
    write('common/scripted_effects/yongle_search_effects.txt', search, True)
    write('events/yongle_research_events.txt', events, True)

    return effects, events, search
