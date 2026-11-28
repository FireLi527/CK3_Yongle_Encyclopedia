"""Exercise generated priority predicates and verify capture/timer boundaries."""
import re
from script_blocks import blocks
from prisoner_automation import FALLBACK_CATEGORY, PRIORITIES_PER_PAGE, SLOTS, settings_page
from world_rules import CATEGORIES, REWARD_CATEGORY_IDS


def check_prisoner_automation(mod, block):
    read = lambda rel: (mod / rel).read_text(encoding='utf-8-sig')
    effects = read('common/scripted_effects/yongle_prison_effects.txt')
    events = read('events/yongle_prison_events.txt')
    triggers = read('common/scripted_triggers/yongle_prison_triggers.txt')
    _, _, selection = block(effects, 'yongle_prison_choose_category_effect')
    # Read the generated rules, including the existence gate on every optional slot.
    ids = tuple(REWARD_CATEGORY_IDS.values())
    masks = [{n for bit, n in enumerate(ids) if mask & (1 << bit)} for mask in range(1 << len(ids))]
    rules = []
    for name, _, opening, end in blocks(selection):
        if name != 'if':
            continue
        body = selection[opening + 1:end - 1]
        _, _, limit = block(body, 'limit')
        assert f'scope:yongle_world_category = {FALLBACK_CATEGORY}' in limit
        slot = re.search(r'has_variable = yongle_prison_priority_(\d+)', limit)
        branches = [body[o + 1:e - 1] for field, _, o, e in blocks(body) if field in ('if', 'else_if')]
        for branch in branches if slot else [body]:
            _, _, predicate = block(branch, 'limit')
            cat = re.search(r'yongle_world_(\w+)_tier >= 1', predicate)[1]
            target = int(re.search(r'name = yongle_world_category value = (\d+)', branch)[1])
            assert CATEGORIES[target - 1] == cat
            if slot:
                assert f'var:yongle_prison_priority_{slot[1]} = {target}' in predicate
            rules.append((int(slot[1]) - 1 if slot else None, target))
    assert rules == [(slot, category) for slot in range(SLOTS) for category in ids] + [(None, category) for category in ids]
    # Include every pattern of empty slots with both forward and reverse orders.
    partial_orders = [tuple(category if mask & (1 << i) else None for i, category in enumerate(order))
                      for order in (ids, ids[::-1]) for mask in range(1 << SLOTS)]
    cases = 0
    for order in partial_orders:
        actual_order = tuple(dict.fromkeys(target for slot, target in rules if slot is None or order[slot] == target))
        expected_order = (*(category for category in order if category is not None),
                          *(category for category in ids if category not in order))
        assert actual_order == expected_order
        for eligible in masks:
            selected = next((category for category in actual_order if category in eligible), FALLBACK_CATEGORY)
            expected = next((category for category in expected_order if category in eligible), FALLBACK_CATEGORY)
            assert selected == expected, (order, eligible, selected, expected)
            cases += 1

    assert 'yongle_prison_priorities_complete_trigger' not in events + triggers
    assert 'yongle_prison_prepare_effect' not in events + effects
    _, _, main = block(events, 'yongle_prison.0001')
    assert f'name = yongle_prison_priorities_open\n        hidden_effect = {{ trigger_event = {settings_page(1)} }}' in main
    assert 'name = yongle_prison_slot_' not in main
    assert main.count('trigger_event = yongle_prison.0001') == 3
    assert 'name = yongle_prison_notices' in main
    assert 'name = yongle_prison_notices_muted value = yes' in main
    assert 'name = yongle_prison_start' in main and 'name = yongle_prison_stop' in main
    assert 'name = yongle_prison_back_auto hidden_effect = { trigger_event = yongle_auto.0001 }' in main
    assert 'option = { name = yongle_close }' in main
    for first in range(1, SLOTS + 1, PRIORITIES_PER_PAGE):
        page = settings_page(first)
        end = min(first + PRIORITIES_PER_PAGE, SLOTS + 1)
        _, _, settings = block(events, page)
        assert [int(n) for n in re.findall(r'name = yongle_prison_slot_(\d+)', settings)] == list(range(first, end))
        for slot in range(first, end):
            assert f'trigger_event = yongle_prison.{10 + slot:04d}' in settings
        for key, destination in [('previous', settings_page(first - 1) if first > 1 else None),
                                 ('next', settings_page(end) if end <= SLOTS else None)]:
            navigation = f'name = yongle_world_{key}_page'
            if destination:
                assert f'{navigation} hidden_effect = {{ trigger_event = {destination} }}' in settings
            else:
                assert navigation not in settings
        assert 'name = yongle_prison_start' not in settings and 'name = yongle_prison_stop' not in settings
        assert 'name = yongle_prison_back_people hidden_effect = { trigger_event = yongle_prison.0001 }' in settings

    edits = 0
    for slot in range(1, SLOTS + 1):
        _, _, picker = block(events, f'yongle_prison.{10 + slot:04d}')
        options = [(picker[o + 1:e - 1]) for name, _, o, e in blocks(picker) if name == 'option']
        assert len(options) == len(ids) + 2  # Reward classes, leave blank, and return.
        assert all(f'trigger_event = {settings_page(slot)}' in option for option in options)
        assert 'name = yongle_prison_unset' in options[-2]
        assert f'remove_variable = yongle_prison_priority_{slot}' in options[-2]
        assert 'name = yongle_prison_back' in options[-1]
        for category, option in zip(ids, options[:-2], strict=True):
            excluded = [int(n) for n in re.findall(r'NOT = \{ var:yongle_prison_priority_(\d+) = ' + str(category) + r' \}', option)]
            assert excluded == list(range(1, slot)) * 2
            cleared = [int(n) for n in re.findall(r'remove_variable = yongle_prison_priority_(\d)', option)]
            assert cleared == list(range(slot + 1, SLOTS + 1))
            assert f'name = yongle_prison_priority_{slot} value = {category}' in option
            for order in partial_orders:
                if category in order[:slot - 1]:
                    continue  # Hidden by the generated picker predicates.
                updated = list(order)
                for other in cleared:
                    if updated[other - 1] == category:
                        updated[other - 1] = None
                updated[slot - 1] = category
                assert len([v for v in updated if v is not None]) == len(set(v for v in updated if v is not None))
                assert updated[slot - 1] == category
                edits += 1

    _, _, target = block(triggers, 'yongle_prison_eligible_trigger')
    for rule in ('is_alive = yes', 'is_imprisoned = yes', 'imprisoner = root', 'NOT = { this = root }',
                 'NOT = { yongle_is_archive_keeper_trigger = yes }',
                 'NOT = { has_character_flag = yongle_world_recorded }',
                 'NOT = { has_variable = yongle_world_category }'):
        assert rule in target
    _, _, process = block(effects, 'yongle_prison_process_one_effect')
    assert 'random_prisoner = {' not in process
    assert 'every_prisoner' not in process and 'death =' not in process
    assert process.count('yongle_world_record_person_effect = yes') == 1
    assert process.index('name = yongle_prison_automatic_entry value = yes') < process.index('yongle_world_record_person_effect = yes') < process.index('clear_saved_scope = yongle_prison_automatic_entry')
    assert 'var:yongle_prison_pending_subject ?=' in process
    assert 'scope:yongle_world_subject = { yongle_prison_eligible_trigger = yes }' in process
    assert process.index('yongle_world_record_person_effect') < process.index('yongle_prison_prepare_next_effect')
    assert 'yongle_prison_skipped_notice_effect = yes' in process
    assert 'limit = { yongle_prison_notices_allowed_trigger = yes }' in process
    _, _, planning = block(effects, 'yongle_prison_prepare_next_effect')
    assert planning.count('random_prisoner = {') == 1
    assert planning.index('name = yongle_prison_pending_subject') < planning.index('yongle_prison_wait_two_weeks_effect') < planning.index('title = yongle_prison_planned_title')
    # An inherited person scope is not a successful fresh selection.
    _, _, selected_only = block(planning, 'random_prisoner')
    assert 'name = yongle_prison_pending_subject value = scope:yongle_world_subject' in selected_only
    assert planning.index('remove_variable = yongle_prison_pending_subject') < planning.index('random_prisoner')
    _, _, announcement = block(planning, 'if')
    _, _, announcement_gate = block(announcement, 'limit')
    assert 'has_variable = yongle_prison_pending_subject' in announcement_gate
    assert 'scope:yongle_world_subject = { yongle_prison_eligible_trigger = yes }' in announcement_gate
    assert 'set_variable = { name = yongle_prison_pending_subject' not in announcement
    assert 'else = { yongle_prison_enter_monitor_effect = yes }' in planning
    assert 'right_icon = scope:yongle_world_subject' in planning
    assert 'limit = { yongle_prison_notices_allowed_trigger = yes }' in announcement
    assert 'send_interface_toast' not in effects + events
    _, _, callback = block(events, 'yongle_prison.0100')
    assert 'scope = artifact' in callback
    assert 'var:yongle_prison_generation = scope:yongle_prison_ticket' in callback
    assert 'has_variable = yongle_prison_enabled' in callback
    assert 'trigger_event = yongle_prison.0101' in callback
    _, _, dispatch = block(events, 'yongle_prison.0101')
    assert 'type = character_event' in dispatch
    assert 'any_character_artifact = { this = scope:yongle_world_book' in dispatch
    assert 'var:yongle_prison_generation = scope:yongle_prison_ticket' in dispatch
    assert dispatch.count('yongle_prison_process_one_effect = yes') == 1
    branches = [dispatch[o + 1:e - 1] for name, _, o, e in blocks(dispatch) if name == 'immediate'][0]
    clauses = [(name, branches[o + 1:e - 1]) for name, _, o, e in blocks(branches)]
    assert 'var:yongle_prison_mode = 2' in clauses[0][1]
    assert 'yongle_prison_prepare_next_effect = yes' in clauses[0][1]
    assert 'yongle_prison_process_one_effect' not in clauses[0][1]
    assert clauses[1][0] == 'else'
    assert clauses[1][1].index('name = yongle_prison_generation add = 1') < clauses[1][1].index('yongle_prison_process_one_effect')
    for effect, days in [('yongle_prison_wait_two_weeks_effect', 14), ('yongle_prison_monitor_effect', 180)]:
        _, _, body = block(effects, effect)
        assert f'value = current_date add = {days}' in body
        assert 'yongle_prison_schedule_effect = yes' in body
    _, _, stop = block(effects, 'yongle_prison_stop_effect')
    assert 'remove_variable = yongle_prison_enabled' in stop
    assert 'change_variable = { name = yongle_prison_generation add = 1 }' in stop
    assert 'yongle_prison_priority_' not in stop
    assert 'remove_variable = yongle_prison_pending_subject' in stop
    _, _, copied = block(read('common/scripted_effects/yongle_world_effects.txt'), 'yongle_world_copy_book_effect')
    for key in ['yongle_prison_enabled', 'yongle_prison_deadline', 'yongle_prison_mode', 'yongle_prison_pending_subject'] + [f'yongle_prison_priority_{n}' for n in range(1, SLOTS + 1)]:
        assert f'value = scope:yongle_form_source.var:{key}' in copied
    assert 'value = scope:yongle_form_source.var:yongle_prison_generation' not in copied
    assert 'yongle_prison_schedule_effect = yes' in copied
    assert 'value = scope:yongle_form_source.var:yongle_prison_notices_muted' in copied
    return {'classification_cases': cases, 'priority_edit_cases': edits, 'slots': SLOTS, 'capture_days': 14, 'monitor_days': 180}
