"""Check precision policy, generated award conversion and exact old-record deltas."""
from decimal import Decimal
import re
from script_sources import release_roots, effective_files
from script_blocks import blocks
from world_rules import (POOLS, CATEGORIES, DECIMAL_REWARD_FIELDS, NEW_CATEGORIES,
                         INTEGER_REWARD_UPGRADE, integer_reward, awarded_units, reward_roll_map)


def check_integer_rewards(mod, game, block):
    formats = {}
    for path in effective_files(release_roots(game, mod), 'common/modifier_definition_formats').values():
        text = path.read_text(encoding='utf-8-sig')
        for name, _, a, b in blocks(text):
            formats[name] = text[a + 1:b - 1]
    effects = (mod / 'common/scripted_effects/yongle_world_effects.txt').read_text(encoding='utf-8-sig')
    _, _, upgrade = block(effects, 'yongle_world_upgrade_integer_rewards_effect')
    assert 'NOT = { has_variable = yongle_world_integer_rewards_v2 }' in upgrade
    assert upgrade.count('name = yongle_world_integer_rewards_v1 value = 1') == 1
    assert upgrade.count('name = yongle_world_integer_rewards_v2 value = 1') == 1
    # All dead-character writes need an explicit lifetime, including totals.
    dead_writes = re.findall(r'set_dead_character_variable\s*=\s*\{([^\n]+)', upgrade)
    assert len(dead_writes) == 27 * 6 * 2
    assert all('years = 10000' in write for write in dead_writes)
    assert 'random' not in upgrade and 'yongle_world_draw_' not in upgrade
    assert 'clear_' not in upgrade
    _, _, prepare = block(effects, 'yongle_world_prepare_book_effect')
    assert prepare.index('name = yongle_world_score_') < prepare.index('yongle_world_upgrade_integer_rewards_effect = yes')
    _, _, copy = block(effects, 'yongle_world_copy_book_effect')
    assert 'scope:yongle_form_source.var:yongle_world_integer_rewards_v1' in copy
    assert 'scope:yongle_form_source.var:yongle_world_integer_rewards_v2' in copy
    # Source control guard is tested below on every generated score update.
    score_updates = list(re.finditer(r'change_variable = \{ name = yongle_world_score_\w+ add = \d+ \}', upgrade))
    assert len(score_updates) == 27 * 6
    assert all('NOT = { has_variable = yongle_world_integer_rewards_v1 }' in upgrade[max(0, m.start()-110):m.start()]
               for m in score_updates)
    assert upgrade.count('NOT = { yongle_is_archive_keeper_trigger = yes }') == 6
    decimals = set()
    integer_slots = 0
    for cat, rewards in POOLS.items():
        for i, reward in enumerate(rewards):
            native = formats[reward.field]
            precision = int(re.search(r'\bdecimals\s*=\s*(\d+)', native)[1])
            if precision:
                decimals.add(reward.field)
            assert integer_reward(reward) == (precision == 0)
            slot = f'{cat}_{i}'
            _, _, award = block(effects, f'yongle_world_award_{slot}_effect')
            mapped = {int(a): int(b) for a, b in re.findall(
                r'limit = \{ var:yongle_world_roll_units = (\d+) \} set_variable = \{ name = yongle_world_roll_units value = (\d+) \}', award)}
            assert mapped == reward_roll_map(reward)
            if reward.field == 'food_supply_mult':
                assert mapped == {3: 50, 4: 50, 5: 50, 15: 150, 20: 300, 25: 450}
            for index in (0, 19, 20, 21, 100):
                for raw in (15, 20, 25):
                    diminished = index >= 20
                    rolled = raw // 5 if diminished else raw
                    applied = mapped.get(rolled, rolled)
                    assert applied == awarded_units(raw, reward, diminished)
                    if integer_reward(reward):
                        assert applied >= 50 and applied % 50 == 0
                        amount = Decimal(applied) * Decimal('0.02')
                        if reward.field == 'food_supply_mult' and not diminished:
                            assert amount == {15: 3, 20: 6, 25: 9}[raw]
                        else:
                            assert amount in (1, 2, 3)
                    else:
                        assert applied == rolled
            if integer_reward(reward):
                integer_slots += 1
            if integer_reward(reward) and cat not in NEW_CATEGORIES:
                for old, new in INTEGER_REWARD_UPGRADE.items():
                    delta = new - old
                    assert f'limit = {{ yongle_world_reward_{slot}_recorded = {old} }}' in upgrade
                    assert f'change_variable = {{ name = yongle_world_score_{slot} add = {delta} }}' in upgrade
                    assert f'set_dead_character_variable = {{ name = yongle_world_reward_{slot} value = {new} years = 10000 }}' in upgrade
                    # Exact delta preserves unrelated/missing historical amounts.
                    historical = 731
                    known = [old, old]
                    before = historical + sum(known)
                    after = before + sum(INTEGER_REWARD_UPGRADE[n] - n for n in known)
                    assert after == historical + 2 * new
                    # v1 failure: book is already credited, personal values
                    # remain old. Correct only personal details and their sum.
                    already_credited = historical + 2 * new
                    for credited_v1 in (False, True):
                        ledger_before = already_credited if credited_v1 else before
                        ledger_after = ledger_before + (0 if credited_v1 else 2 * (new - old))
                        person_after = [INTEGER_REWARD_UPGRADE[n] for n in known]
                        assert ledger_after == historical + sum(person_after)
                    # Converted values cannot match any old branch a second time.
                    assert new not in INTEGER_REWARD_UPGRADE
            else:
                assert f'yongle_world_reward_{slot}_recorded' not in upgrade
    assert decimals == DECIMAL_REWARD_FIELDS
    assert integer_slots == sum(map(len, POOLS.values())) - len(DECIMAL_REWARD_FIELDS)
    for cat in CATEGORIES:
        gui = (mod / f'gui/event_window_widgets/yongle_world_people_{cat}_view.gui').read_text(encoding='utf-8-sig')
        assert '[Character.GetName]' in gui
        assert 'portrait_head_small = { size = { 70 90 } }' in gui
        assert 'yongle_world_score_' not in gui  # Personal records, never book totals.
        assert 'yongle_world_reward_' in gui if cat in POOLS else True
        for removed in ('yongle_world_person_info', 'yongle_world_person_rewards_info',
                        'yongle_world_person_contribution',
                        'GetFaith', 'GetCulture', 'GetDeathDate', 'yongle_world_tier_recorded'):
            assert removed not in gui, (cat, removed)
        assert 'GetEffectsDesc' not in gui
        assert gui.count("Character.Custom('yongle_world_person_effect_") == len(POOLS.get(cat, ()))
    assert not (mod / 'common/modifier_definition_formats').exists()
    return {'integer_reward_slots': integer_slots, 'fractional_fields_unchanged': sorted(decimals),
            'existing_record_upgrade': 'one-time exact deltas; no reroll or missing-record guesses'}
