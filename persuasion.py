"""Native probabilistic interaction; voluntary intake reuses the existing ledger."""
from script_patch import PatchContext


def write_persuasion(write, mod, zh, en):
    from localization_layout import LAYOUT
    def edit(relative, old, new):
        path = mod / relative
        write(relative, PatchContext(relative, 'persuasion').once(path.read_text(encoding='utf-8-sig'), old, new), True)

    # Accepted consent follows the existing selection/confirmation event chain.
    # Its exact subject, owner, book and payment remain valid until settlement.
    edit('common/scripted_triggers/yongle_world_triggers.txt',
         'AND = { is_imprisoned = yes imprisoner = root }',
         '''AND = { is_imprisoned = yes imprisoner = root }
            trigger_if = {
                limit = { exists = scope:yongle_persuasion_consent }
                this = scope:yongle_persuasion_consent
                yongle_persuasion_target_trigger = { PERSUADER = root }
            }
            trigger_else = { always = no }''')
    edit('common/scripted_triggers/yongle_world_triggers.txt',
         'yongle_world_capture_valid_trigger = {', '''yongle_world_capture_valid_trigger = {
    trigger_if = {
        limit = { exists = scope:yongle_persuasion_consent }
        yongle_persuasion_request_valid_trigger = yes
        trigger_if = {
            limit = { exists = scope:yongle_world_subject exists = scope:yongle_world_book }
            this = scope:actor
            scope:yongle_world_subject = scope:yongle_persuasion_consent
            scope:yongle_world_subject = scope:recipient
            scope:yongle_world_book = scope:yongle_persuasion_book
        }
        trigger_else = { always = no }
    }''')
    # Charge only inside the authoritative final settlement, after all guards.
    edit('common/scripted_effects/yongle_world_effects.txt',
         '        save_scope_as = yongle_world_collector',
         '''        if = { limit = { exists = scope:yongle_persuasion_consent } yongle_persuasion_pay_effect = yes }
        save_scope_as = yongle_world_collector''')
    edit('common/scripted_effects/yongle_world_effects.txt',
         '        scope:yongle_world_book = { yongle_world_refresh_reader_effect = yes }',
         '''        scope:yongle_world_book = { yongle_world_refresh_reader_effect = yes }
        if = { limit = { exists = scope:yongle_persuasion_consent } yongle_persuasion_clear_effect = yes }''')
    # These are the original two cancel buttons, not a separate selection UI.
    event_path = mod / 'events/yongle_world_events.txt'
    event_text = event_path.read_text(encoding='utf-8-sig')
    cancel = 'option = { name = yongle_world_cancel }'
    assert event_text.count(cancel) == 2
    event_text = PatchContext('events/yongle_world_events.txt', 'persuasion.patch').replace(event_text, cancel, '''option = { name = yongle_world_cancel
        hidden_effect = { if = { limit = { exists = scope:yongle_persuasion_consent } yongle_persuasion_clear_effect = yes } }
    }''', expected=2)
    event_text = PatchContext('events/yongle_world_events.txt', 'persuasion').once(event_text, '        custom_tooltip = yongle_world_death_warning', '''        if = {
            limit = { exists = scope:yongle_persuasion_consent }
            if = { limit = { scope:yongle_persuasion_gold = yes } custom_tooltip = yongle_persuasion_payment_tt }
            if = { limit = { scope:yongle_persuasion_hook = yes } custom_tooltip = yongle_persuasion_hook_tt }
        }
        custom_tooltip = yongle_world_death_warning''')
    # Invalidating a pending dialogue cannot leave an authorization context.
    from script_blocks import blocks
    for key, _, opening, end in reversed(list(blocks(event_text))):
        if key in ('yongle_world.0010', 'yongle_world.0012'):
            point = end - 1
            event_text = event_text[:point] + '''    on_trigger_fail = {
        if = {
            limit = { exists = scope:yongle_persuasion_consent }
            send_interface_message = { type = yongle_failure_message title = yongle_persuasion_cancelled desc = yongle_persuasion_cancelled_desc }
            yongle_persuasion_clear_effect = yes
        }
    }
''' + event_text[point:]
    write('events/yongle_world_events.txt', event_text, True)
    write('common/scripted_triggers/yongle_persuasion.txt', '''
yongle_persuasion_target_trigger = {
    is_alive = yes
    is_adult = yes
    is_imprisoned = no
    NOT = { this = $PERSUADER$ }
    NOT = { has_trait = incapable }
    NOT = { yongle_is_archive_keeper_trigger = yes }
    NOT = { has_trait = yongle_painted_knight_trait }
    NOT = { has_character_flag = yongle_world_recorded }
    NOT = { has_variable = yongle_world_category }
    OR = {
        is_courtier_of = $PERSUADER$
        is_knight_of = $PERSUADER$
        is_vassal_of = $PERSUADER$
    }
}
yongle_persuasion_request_valid_trigger = {
    trigger_if = {
        limit = { exists = scope:actor exists = scope:recipient exists = scope:yongle_persuasion_book }
        scope:actor = {
            is_alive = yes is_adult = yes is_ai = no
            is_imprisoned = no NOT = { has_trait = incapable }
            NOT = { yongle_is_archive_keeper_trigger = yes }
            NOT = { has_trait = yongle_painted_knight_trait }
            any_character_artifact = { this = scope:yongle_persuasion_book has_variable = yongle_is_encyclopedia }
        }
        scope:recipient = { yongle_persuasion_target_trigger = { PERSUADER = scope:actor } }
        trigger_if = {
            limit = { scope:yongle_persuasion_hook = yes }
            scope:actor = { has_usable_hook = scope:recipient }
        }
        trigger_if = {
            limit = { scope:yongle_persuasion_gold = yes }
            scope:actor = { gold >= 100 }
        }
    }
    trigger_else = { always = no }
}
''', True)
    write('common/character_interactions/yongle_persuasion.txt', '''
yongle_persuade_into_painting_interaction = {
    category = interaction_category_friendly
    icon = artifact
    interface_priority = 46
    desc = yongle_persuade_into_painting_interaction_desc
    notification_text = yongle_persuasion_proposal
    ai_maybe = yes
    ai_min_reply_days = 4
    ai_max_reply_days = 9
    can_send_despite_rejection = yes
    popup_on_receive = yes
    pause_on_receive = yes
    auto_accept = no
    pre_answer_maybe_key = ANSWER_MIGHT_SUCCEED
    pre_answer_no_key = ANSWER_CANT_SUCCEED
    pre_answer_yes_key = ANSWER_WILL_SUCCEED
    pre_answer_maybe_breakdown_key = ANSWER_SUM_CHANCE
    cooldown_against_recipient = { years = 1 }
    is_available = {
        is_ai = no is_alive = yes is_adult = yes is_imprisoned = no
        NOT = { has_trait = incapable }
        NOT = { yongle_is_archive_keeper_trigger = yes }
        NOT = { has_trait = yongle_painted_knight_trait }
        yongle_world_has_book_trigger = yes
    }
    is_shown = {
        scope:actor = { is_ai = no yongle_world_has_book_trigger = yes NOT = { yongle_is_archive_keeper_trigger = yes } NOT = { has_trait = yongle_painted_knight_trait } }
        scope:recipient = { yongle_persuasion_target_trigger = { PERSUADER = scope:actor } }
    }
    is_valid = {
        scope:recipient = { yongle_persuasion_target_trigger = { PERSUADER = scope:actor } }
    }
    can_send = {
        trigger_if = { limit = { scope:yongle_persuasion_hook = yes } scope:actor = { has_usable_hook = scope:recipient } }
        trigger_if = { limit = { scope:yongle_persuasion_gold = yes } scope:actor = { gold >= 100 } }
    }
    send_option = {
        flag = yongle_persuasion_hook
        localization = yongle_persuasion_use_hook
        is_valid = { scope:actor = { has_usable_hook = scope:recipient } }
        can_invalidate_interaction = yes
    }
    send_option = {
        flag = yongle_persuasion_gold
        localization = yongle_persuasion_offer_gold
        is_valid = { scope:actor = { gold >= 100 } }
        can_invalidate_interaction = yes
    }
    send_options_exclusive = no
    on_send = {
        scope:actor = {
            random_character_artifact = {
                limit = { has_variable = yongle_is_encyclopedia }
                save_scope_as = yongle_persuasion_book
            }
        }
    }
    on_accept = {
        scope:recipient = { custom_tooltip = yongle_persuasion_enter_tt }
        if = { limit = { scope:yongle_persuasion_gold = yes } custom_tooltip = yongle_persuasion_payment_tt }
        if = { limit = { scope:yongle_persuasion_hook = yes } custom_tooltip = yongle_persuasion_hook_tt }
        hidden_effect = { scope:actor = { trigger_event = yongle_persuasion.0001 } }
    }
    on_decline = {
        scope:actor = {
            send_interface_message = { type = yongle_failure_message title = yongle_persuasion_declined desc = yongle_persuasion_declined_desc right_icon = scope:recipient }
        }
    }
    ai_accept = {
        base = 0
        modifier = { add = { value = scope:actor.diplomacy subtract = scope:recipient.diplomacy multiply = 2 min = -40 max = 40 } desc = yongle_persuasion_diplomacy }
        modifier = { add = { value = scope:recipient.age subtract = 40 multiply = 0.5 min = -10 max = 25 } desc = yongle_persuasion_age }
        modifier = { add = { value = 5 subtract = scope:recipient.health multiply = 10 min = -20 max = 40 } desc = yongle_persuasion_health }
        opinion_modifier = { who = scope:recipient opinion_target = scope:actor multiplier = 0.5 desc = AI_OPINION_REASON }
        ai_value_modifier = { who = scope:recipient ai_boldness = -0.15 }
        modifier = { add = 30 scope:yongle_persuasion_hook = yes scope:actor = { NOT = { has_strong_hook = scope:recipient } } desc = yongle_persuasion_weak_hook }
        modifier = { add = 60 scope:yongle_persuasion_hook = yes scope:actor = { has_strong_hook = scope:recipient } desc = yongle_persuasion_strong_hook }
        modifier = { add = 25 scope:yongle_persuasion_gold = yes desc = yongle_persuasion_gold_reason }
        modifier = { add = 10 scope:yongle_persuasion_gold = yes scope:recipient = { has_trait = greedy } desc = yongle_persuasion_greedy }
        modifier = { add = -15 scope:recipient = { has_trait = ambitious } desc = ai_acceptance_trait_ambitious }
        modifier = { add = 10 scope:recipient = { has_trait = content } desc = ai_acceptance_trait_content }
        modifier = { add = 10 scope:recipient = { has_dread_level_towards = { target = scope:actor level = 1 } } desc = INTIMIDATED_REASON }
        modifier = { add = 20 scope:recipient = { has_dread_level_towards = { target = scope:actor level = 2 } } desc = COWED_REASON }
        modifier = { add = -30 scope:recipient = { has_relation_rival = scope:actor NOT = { has_relation_nemesis = scope:actor } } desc = yongle_persuasion_rival }
        modifier = { add = -60 scope:recipient = { has_relation_nemesis = scope:actor } desc = yongle_persuasion_nemesis }
        modifier = { add = 15 scope:recipient = { has_relation_friend = scope:actor NOT = { has_relation_best_friend = scope:actor } } desc = yongle_persuasion_friend }
        modifier = { add = 25 scope:recipient = { has_relation_best_friend = scope:actor } desc = yongle_persuasion_best_friend }
        modifier = { add = -10 scope:recipient = { is_landed = yes highest_held_title_tier < tier_duchy } desc = yongle_persuasion_rank }
        modifier = { add = -20 scope:recipient = { highest_held_title_tier = tier_duchy } desc = yongle_persuasion_rank }
        modifier = { add = -30 scope:recipient = { highest_held_title_tier >= tier_kingdom } desc = yongle_persuasion_rank }
        modifier = {
            scope:actor = { is_ruler = yes }
            scope:recipient = { is_ruler = yes }
            add = { value = 1 subtract = { value = scope:recipient.current_military_strength divide = { value = scope:actor.current_military_strength min = 1 } } multiply = 20 min = -20 max = 10 }
            desc = yongle_persuasion_military
        }
        modifier = { add = 5 scope:actor = { has_royal_court = yes has_dlc_feature = royal_court court_grandeur_current_level >= 7 court_grandeur_current_level < 9 } desc = GRANDEUR_REASON }
        modifier = { add = 10 scope:actor = { has_royal_court = yes has_dlc_feature = royal_court court_grandeur_current_level >= 9 } desc = GRANDEUR_REASON }
    }
    ai_will_do = { base = 0 }
}
''', True)
    effects = '''
# Actor root. Acceptance opens the existing volume selection without mutation.
yongle_persuasion_complete_effect = {
    if = {
        limit = { yongle_persuasion_request_valid_trigger = yes this = scope:actor }
        scope:recipient = { save_scope_as = yongle_world_subject save_scope_as = yongle_persuasion_consent }
        scope:yongle_persuasion_book = { save_scope_as = yongle_world_book }
        clear_saved_scope = yongle_world_category
        trigger_event = yongle_world.0010
    }
    else = {
        send_interface_message = { type = yongle_failure_message title = yongle_persuasion_cancelled desc = yongle_persuasion_cancelled_desc }
    }
}
# Only called inside the guarded shared record-person settlement.
yongle_persuasion_pay_effect = {
    if = { limit = { scope:yongle_persuasion_hook = yes } use_hook = scope:recipient }
    if = { limit = { scope:yongle_persuasion_gold = yes } pay_short_term_gold = { gold = 100 target = scope:recipient } }
}
# Local event scopes only: never clear another request or edit the dead source.
yongle_persuasion_clear_effect = {
    clear_saved_scope = yongle_persuasion_consent
    clear_saved_scope = yongle_persuasion_book
    clear_saved_scope = yongle_persuasion_hook
    clear_saved_scope = yongle_persuasion_gold
    clear_saved_scope = yongle_world_category
    clear_saved_scope = yongle_world_subject
    clear_saved_scope = yongle_world_book
}
'''
    write('common/scripted_effects/yongle_persuasion.txt', effects, True)
    write('events/yongle_persuasion.txt', '''
namespace = yongle_persuasion
yongle_persuasion.0001 = {
    type = character_event
    hidden = yes
    immediate = { yongle_persuasion_complete_effect = yes }
}
''', True)
    entries = {
        'yongle_persuade_into_painting_interaction': ('说服入画', 'Invite into the Painted World'),
        'yongle_persuade_into_painting_interaction_desc': ('说服自己的成年廷臣、骑士或直属封臣进入《永乐大典》。接受后打开入画选择事件，选择类别并最终确认后离开现世，头衔与财产按正常继承处理。基础成功率为0，外交差、年龄、健康、好感、性格、关系、身份、畏惧、军力与宫廷显赫度影响接受率。可使用牵制或赠金；同一对象每年可尝试一次。', 'Invite an adult courtier, knight or direct vassal into the Yongle Encyclopedia. Acceptance opens volume selection and final confirmation. Confirming entry removes them from the living world; titles and wealth pass through normal succession. The base chance is zero, modified by diplomacy, age, health, opinion, personality, relationships, rank, dread, military strength and court grandeur. A hook or payment can help. One attempt per target each year.'),
        'yongle_persuasion_proposal': ('[actor.GetShortUIName]邀请你进入《永乐大典》的画中世界。接受意味着离开现世。', '[actor.GetShortUIName] invites you into the painted world of the Yongle Encyclopedia. Accepting means leaving the living world.'),
        'yongle_persuasion_use_hook': ('使用牵制（弱牵制+30，强牵制+60）', 'Use a hook (+30 weak, +60 strong)'),
        'yongle_persuasion_offer_gold': ('赠予100金币（接受率+25）', 'Offer 100 gold (+25 acceptance)'),
        'yongle_persuasion_enter_tt': ('接受后打开入画选择事件，由你选择类别并最终确认；取消不会入画或消耗金币、牵制。', 'Acceptance opens the existing volume selection and final confirmation. Cancelling does not cause entry or spend gold or a hook.'),
        'yongle_persuasion_payment_tt': ('仅在实际入画前支付100金币给对方；拒绝或资格失效不扣款。', 'Transfer 100 gold to the recipient only when entry proceeds. Refusal or invalidation costs nothing.'),
        'yongle_persuasion_hook_tt': ('仅在实际入画前使用所选牵制；不会强制玩家接受。', 'Use the selected hook only when entry proceeds. Player recipients retain their choice.'),
        'yongle_persuasion_declined': ('说服入画 · 已拒绝', 'Painted World Invitation Declined'),
        'yongle_persuasion_declined_desc': ('[recipient.GetShortUIName]拒绝入画。没有支付金币或使用牵制，也不会因此引发叛乱。', '[recipient.GetShortUIName] declined. No gold or hook was spent, and this does not cause a rebellion.'),
        'yongle_persuasion_cancelled': ('说服入画 · 已取消', 'Painted World Invitation Cancelled'),
        'yongle_persuasion_cancelled_desc': ('人物关系、大典归属或支付条件已变化，取消此次入画，不消耗金币与牵制。', 'Eligibility, ownership or payment conditions changed. Entry was cancelled without spending gold or a hook.'),
    }
    for suffix, chinese, english in (
        ('diplomacy', '双方外交差', 'Difference in diplomacy'), ('age', '年龄', 'Age'), ('health', '健康状况', 'Health'),
        ('weak_hook', '使用弱牵制', 'Weak hook used'), ('strong_hook', '使用强牵制', 'Strong hook used'),
        ('gold_reason', '赠予100金币', 'Offer of 100 gold'), ('greedy', '贪婪者的赠金偏好', 'Greedy recipient offered gold'),
        ('rival', '仇敌关系', 'Rivalry'), ('nemesis', '死敌关系', 'Nemesis'), ('friend', '朋友关系', 'Friendship'),
        ('best_friend', '至交关系', 'Best friendship'), ('rank', '有意保留现世地位', 'Reluctance to leave a landed position'),
        ('military', '双方军力差距', 'Relative military strength'),
    ):
        entries['yongle_persuasion_' + suffix] = chinese + '：$VALUE|=+0$', english + ': $VALUE|=+0$'
    for key, (chinese, english) in entries.items():
        zh[key], en[key] = chinese, english
    LAYOUT.insert(-1, ('33｜说服入画：原版概率互动与接受结算', [('互动、选项、结果与接受率说明', ' '.join(entries))]))


def check_persuasion(mod):
    from localization_safety import parse_mod_language
    from script_blocks import blocks
    read = lambda rel: (mod / rel).read_text(encoding='utf-8-sig')
    interaction = read('common/character_interactions/yongle_persuasion.txt')
    trigger = read('common/scripted_triggers/yongle_persuasion.txt')
    effects = read('common/scripted_effects/yongle_persuasion.txt')
    capture = read('common/scripted_triggers/yongle_world_triggers.txt')
    assert 'death =' not in interaction
    assert 'scope:recipient = { custom_tooltip = yongle_persuasion_enter_tt }' in interaction
    assert 'desc = trait_content' not in interaction and 'desc = trait_ambitious' not in interaction
    import re
    for language in ('simp_chinese', 'english'):
        entries = parse_mod_language(mod, language)
        pattern = r'yongle_persuasion_(?:diplomacy|age|health|weak_hook|strong_hook|gold_reason|greedy|rival|nemesis|friend|best_friend|rank|military)'
        reasons = [value for key, value in entries.items() if re.fullmatch(pattern, key)]
        assert len(reasons) == 13 and all('$VALUE|=+0$' in value for value in reasons), language
    assert 'base = 0' in interaction and 'ai_maybe = yes' in interaction
    assert 'intrigue' not in interaction and 'scope:actor.diplomacy subtract = scope:recipient.diplomacy' in interaction
    assert interaction.count('send_option = {') == 2 and 'can_send_despite_rejection = yes' in interaction
    for rule in ('is_adult = yes', 'is_imprisoned = no', 'is_courtier_of = $PERSUADER$', 'is_knight_of = $PERSUADER$', 'is_vassal_of = $PERSUADER$', 'has_trait = yongle_painted_knight_trait', 'has_character_flag = yongle_world_recorded', 'has_variable = yongle_world_category'):
        assert rule in trigger, rule
    assert 'exists = scope:yongle_persuasion_consent' in capture and 'this = scope:yongle_persuasion_consent' in capture
    body = lambda text, key: next(text[a+1:e-1] for name,_,a,e in blocks(text) if name == key)
    opening = body(effects, 'yongle_persuasion_complete_effect')
    assert 'trigger_event = yongle_world.0010' in opening
    for forbidden in ('use_hook =', 'add_gold =', 'pay_short_term_gold =', 'yongle_world_record_person_effect =', 'save_scope_value_as =', '_tier >='):
        assert forbidden not in opening, forbidden
    assert 'this = scope:actor' in opening and 'yongle_persuasion_request_valid_trigger = yes' in opening
    assert 'save_scope_as = yongle_persuasion_consent' in opening
    world = read('common/scripted_effects/yongle_world_effects.txt')
    record = body(world, 'yongle_world_record_person_effect')
    assert record.count('yongle_persuasion_pay_effect = yes') == 1
    assert record.index('yongle_world_capture_valid_trigger = yes') < record.index('yongle_persuasion_pay_effect = yes') < record.index('add_character_flag = yongle_world_recorded')
    assert record.index('yongle_world_preserve_person_effect = yes') < record.index('yongle_persuasion_clear_effect = yes')
    assert 'scope:yongle_world_subject = scope:recipient' in capture and 'scope:yongle_world_book = scope:yongle_persuasion_book' in capture
    events = read('events/yongle_world_events.txt')
    for key in ('yongle_world.0010', 'yongle_world.0011'):
        event = body(events, key)
        options = [event[a+1:e-1] for name,_,a,e in blocks(event) if name == 'option']
        cancel = next(option for option in options if 'name = yongle_world_cancel' in option)
        assert 'exists = scope:yongle_persuasion_consent' in cancel and 'yongle_persuasion_clear_effect = yes' in cancel
    selection = body(events, 'yongle_world.0010')
    from world_rules import CATEGORIES, CATEGORY_IDS
    from script_blocks import top_scalar
    options = [selection[a + 1:e - 1] for field, _, a, e in blocks(selection) if field == 'option']
    categories = [cat for cat in CATEGORIES if cat != 'ordinary'] + ['ordinary']
    assert [top_scalar(option, 'name') for option in options] == [
        *(f'yongle_world_choose_{cat}' for cat in categories), 'yongle_world_cancel'
    ]
    for cat, option in zip(categories, options[:-1], strict=True):
        assert f'name = yongle_world_category value = {CATEGORY_IDS[cat]}' in option
        assert f'name = yongle_world_pending_category value = {CATEGORY_IDS[cat]}' in option
    assert 'trigger = { always = yes }' in options[-2]
    assert 'yongle_world_record_person_effect = yes' not in selection
    assert 'yongle_persuasion_clear_effect = yes' in body(body(events, 'yongle_world.0012'), 'on_trigger_fail')
    assert effects.count('use_hook = scope:recipient') == 1
    assert effects.count('pay_short_term_gold = { gold = 100 target = scope:recipient }') == 1
    assert 'add_gold =' not in effects, 'Use one native payment, never a negative grant or a second recipient grant'
    assert 'death =' not in effects and 'imprison =' not in effects and 'random_list' not in effects
    declined = next(interaction[a+1:e-1] for k,_,a,e in blocks(next(interaction[a+1:e-1] for k,_,a,e in blocks(interaction))) if k == 'on_decline')
    assert 'use_hook =' not in declined and 'add_gold =' not in declined and 'pay_short_term_gold =' not in declined
    return {'base': 0, 'random_reply': 'native ai_maybe', 'options': 2, 'confirmation': 'native interaction only', 'settlement': 'existing category selection, final confirmation and single-entry ledger'}
