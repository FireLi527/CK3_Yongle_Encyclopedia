"""Separate helper retry dialogue, escalating failure, and a scoped crime."""
from script_patch import PatchContext

from search_optimization import remove_block
from ux_updates import wait_event


def write_helper_escalation(write, effects, events, zh, en):
    # Only actual paid attempts increment. Hide the bookkeeping from previews.
    payment = '        pay_short_term_gold = { target = scope:yongle_scholar gold = yongle_helper_fee }'
    assert effects.count(payment) == 1
    effects = PatchContext('common/scripted_effects/yongle_research_effects.txt', 'helper_escalation.patch').replace(effects, payment, '''        hidden_effect = {
            if = {
                limit = { exists = var:yongle_attempt_scholar }
                if = {
                    limit = { NOT = { var:yongle_attempt_scholar = scope:yongle_scholar } }
                    remove_variable = yongle_helper_attempts
                }
            }
            else = { remove_variable = yongle_helper_attempts }
            if = {
                limit = { NOT = { has_variable = yongle_helper_attempts } }
                set_variable = { name = yongle_helper_attempts value = 0 }
            }
            set_variable = { name = yongle_attempt_scholar value = scope:yongle_scholar }
            change_variable = { name = yongle_helper_attempts add = 1 }
        }
''' + payment, expected=1)
    effects = PatchContext('common/scripted_effects/yongle_research_effects.txt', 'helper_escalation.patch').replace(effects, '        remove_variable = yongle_pending_food', '''        remove_variable = yongle_helper_attempts
        remove_variable = yongle_attempt_scholar
        remove_variable = yongle_pending_food''', expected=1)

    # The second payment has its own reply; the initial payment stays untouched.
    start = events.index('yongle_research.0004 = {')
    end = events.index('yongle_research.0010 = {', start)
    events = events[:start] + PatchContext('events/yongle_research_events.txt', 'helper_escalation.patch').replace(events[start:end], 'name = yongle_research_pay', 'name = yongle_helper_second_payment', expected=1) + events[end:]

    events = remove_block(events, 'yongle_research.0132')
    events += '''
yongle_research.0132 = {
    type = character_event
    hidden = yes
    immediate = {
        if = {
            limit = {
                yongle_job_valid_trigger = yes
                exists = scope:yongle_scholar
                scope:yongle_scholar = { is_alive = yes }
            }
            if = {
                limit = { has_variable = yongle_helper_attempts }
                if = {
                    limit = { var:yongle_helper_attempts >= 3 }
                    trigger_event = yongle_research.0034
                }
                else_if = {
                    limit = { var:yongle_helper_attempts >= 2 }
                    trigger_event = yongle_research.0033
                }
                else = { trigger_event = yongle_research.0032 }
            }
            else = { trigger_event = yongle_research.0032 }
        }
        else = { trigger_event = yongle_research.0013 }
    }
}
yongle_research.0033 = {
    type = character_event
    title = yongle_helper_second_failure_title
    desc = yongle_helper_second_failure_desc
    theme = learning
    left_portrait = root
    right_portrait = scope:yongle_scholar
    option = {
        name = yongle_helper_keep_last
        trigger = { yongle_helper_still_valid_trigger = yes }
        show_as_unavailable = { always = yes }
        stress_impact = { base = 30 }
''' + wait_event('0105', 2) + '''
    }
    option = {
        name = yongle_helper_replace_second
        trigger = { yongle_job_valid_trigger = yes }
        stress_impact = { base = 10 }
''' + wait_event('0026', 3) + '''
    }
}
yongle_research.0105 = {
    type = character_event
    hidden = yes
    immediate = {
        if = {
            limit = {
                yongle_job_valid_trigger = yes
                exists = scope:yongle_scholar
                scope:yongle_scholar = { is_alive = yes }
            }
            trigger_event = yongle_research.0005
        }
        else = { trigger_event = yongle_research.0013 }
    }
}
yongle_research.0005 = {
    type = character_event
    title = yongle_helper_last_request_title
    desc = yongle_helper_last_request_desc
    theme = learning
    left_portrait = root
    right_portrait = scope:yongle_scholar
    option = {
        name = yongle_helper_last_payment
        trigger = { yongle_can_finish_research_trigger = yes }
        show_as_unavailable = { always = yes }
        yongle_pay_and_record_effect = yes
    }
    option = {
        name = yongle_helper_replace_second
        trigger = { yongle_job_valid_trigger = yes }
        stress_impact = { base = 10 }
''' + wait_event('0026', 3) + '''
    }
}
yongle_research.0034 = {
    type = character_event
    title = yongle_helper_final_failure_title
    desc = yongle_helper_final_failure_desc
    theme = learning
    left_portrait = root
    right_portrait = scope:yongle_scholar
    option = {
        name = yongle_helper_wretch
        add_opinion = {
            target = scope:yongle_scholar
            modifier = yongle_failed_compilation_opinion
        }
        yongle_abandon_research_effect = yes
    }
}
'''
    write('common/opinion_modifiers/yongle_compilation_opinions.txt', '''
# The owner's opinion of this particular helper; a normal imprisonment reason.
# No decay/expiry and no stacking, execution, or title-revocation permissions.
yongle_failed_compilation_opinion = {
    opinion = -50
    imprisonment_reason = yes
    decaying = no
    stacking = no
}
''', True)
    zh.update({
        'yongle_helper_second_payment': '再给你二十金币。我要的是书稿，不是借口。',
        'yongle_helper_second_failure_title': '永乐大典 · 一再推诿',
        'yongle_helper_second_failure_desc': r'[yongle_scholar.GetTitledFirstName]又呈来一份说明，前半篇说考据艰难，后半篇说经费不足。至于答应的书稿，仍旧没有。\n\n这已经是第二回了。',
        'yongle_helper_keep_last': '最后一次，把话说清楚。',
        'yongle_helper_replace_second': '够了，换个人来。',
        'yongle_helper_last_request_title': '永乐大典 · 最后一次',
        'yongle_helper_last_request_desc': r'[yongle_scholar.GetTitledFirstName]这次不再兜圈子，直说还缺二十金币。\n\n“容我最后再试一次。这回若还交不出书稿，任凭处置。”',
        'yongle_helper_last_payment': '最后二十金币。别再拿空话来搪塞我。',
        'yongle_helper_final_failure_title': '永乐大典 · 编录失败',
        'yongle_helper_final_failure_desc': r'三笔经费已经送去，三次保证也都落了空。[yongle_scholar.GetTitledFirstName]仍然拿不出书稿，只又递来一份求谅的陈词。\n\n这篇编录，到此为止。',
        'yongle_helper_wretch': '这个废物。',
        'yongle_failed_compilation_opinion': '骗取编书经费',
    })
    en.update({
        'yongle_helper_second_payment': 'Another twenty gold. I want a manuscript, not excuses.',
        'yongle_helper_second_failure_title': 'Excuses Again',
        'yongle_helper_second_failure_desc': r'[yongle_scholar.GetTitledFirstName] sends another explanation: difficult sources, insufficient funds, and still no manuscript.\n\nThis is the second time.',
        'yongle_helper_keep_last': 'One last chance. Speak plainly.',
        'yongle_helper_replace_second': 'Enough. Find someone else.',
        'yongle_helper_last_request_title': 'One Last Chance',
        'yongle_helper_last_request_desc': r'[yongle_scholar.GetTitledFirstName] asks for another twenty gold.\n\nLet me try once more. If I fail again, I will accept the consequences.',
        'yongle_helper_last_payment': 'The last twenty gold. No more excuses.',
        'yongle_helper_final_failure_title': 'Compilation Failed',
        'yongle_helper_final_failure_desc': r'Three payments and three broken promises. [yongle_scholar.GetTitledFirstName] has no manuscript, only another plea for forgiveness.\n\nThis commission is over.',
        'yongle_helper_wretch': 'This useless fool.',
        'yongle_failed_compilation_opinion': 'Squandered Compilation Funds',
    })
    write('common/scripted_effects/yongle_research_effects.txt', effects, True)
    write('events/yongle_research_events.txt', events, True)
