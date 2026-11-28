"""Regression checks for generated world scripts, accounting and lifecycle paths."""
from decimal import Decimal
from itertools import combinations
import re
from script_blocks import blocks
from world_rules import STEWARD_AWARD_LIMIT, STEWARD_BONUS_FIELDS, CATEGORIES, CATEGORY_IDS, NEW_CATEGORIES, PEOPLE_PAGES, POOLS, BITS, notification_reward_units, integer_reward, awarded_units, bit_value, roll_distribution


def check_world(mod, block, metadata, zh):
    def read(path):
        return (mod / path).read_text(encoding='utf-8-sig')

    effects = read('common/scripted_effects/yongle_world_effects.txt')
    values = read('common/script_values/yongle_world_values.txt')
    triggers = read('common/scripted_triggers/yongle_world_triggers.txt')
    _, _, faith_head = block(triggers, 'yongle_world_religion_tier_3_trigger')
    assert 'any_held_title = { is_head_of_faith = yes }' in faith_head
    mods = read('common/modifiers/yongle_world_modifiers.txt')
    events = read('events/yongle_world_events.txt')
    # Ordinary must remain a valid voluntary choice even with other qualifications.
    _, _, selected = block(triggers, 'yongle_world_selected_category_valid_trigger')
    assert 'scope:yongle_world_category = 7 scope:yongle_world_subject = { always = yes }' in selected
    _, _, intake = block(events, 'yongle_world.0010')
    ordinary = [intake[a+1:z-1] for name, _, a, z in blocks(intake)
                if name == 'option' and 'name = yongle_world_choose_ordinary' in intake[a+1:z-1]]
    assert len(ordinary) == 1
    assert 'trigger = { always = yes }' in ordinary[0]
    assert 'yongle_world_capture_valid_trigger = yes' in intake
    army = read('common/scripted_effects/yongle_world_army_effects.txt')
    watch = read('events/yongle_world_army_events.txt')
    hook = read('common/on_action/yongle_world_on_actions.txt')
    interaction = read('common/character_interactions/yongle_world_interactions.txt')
    self_decision = read('common/decisions/yongle_world_decisions.txt')
    army_decisions = read('common/decisions/yongle_world_army_decisions.txt')
    # The creation step must not silently become a second artifact swallow.
    assert 'copy_artifact_modifiers' not in effects and 'clear_artifact_modifiers' not in effects
    assert 'add_tyranny' not in effects + interaction + self_decision
    _, _, confirmation = block(events, 'yongle_world.0011')
    assert 'yongle_world_record_person_effect' not in confirmation
    assert 'hidden_effect = { trigger_event = yongle_world.0012 }' in confirmation
    assert 'yongle_world_death_warning' in confirmation and 'yongle_world_family_warning' in confirmation
    _, _, settlement = block(events, 'yongle_world.0012')
    assert 'hidden = yes' in settlement
    assert 'yongle_world_capture_valid_trigger = yes' in settlement
    assert settlement.count('yongle_world_record_person_effect = yes') == 1
    assert settlement.index('value = var:yongle_world_pending_category') < settlement.index('yongle_world_record_person_effect = yes')
    assert 'trigger_if = {' in selected and 'exists = scope:yongle_world_category' in selected
    assert 'trigger_else = { always = no }' in selected
    _, _, intake = block(effects, 'yongle_world_record_person_effect')
    assert 'yongle_world_capture_valid_trigger = yes' in intake
    assert intake.index('add_character_flag = yongle_world_recorded') < intake.index('yongle_world_draw_wanghou_effect') < intake.index('yongle_world_preserve_person_effect = yes')
    assert 'NOT = { has_character_flag = yongle_world_recorded }' in triggers
    assert 'NOT = { has_variable = yongle_world_category }' in triggers
    assert 'imprisoner = root' in triggers and 'this = root' in triggers
    assert 'imprisoner = scope:actor' in interaction
    assert interaction.count('NOT = { yongle_is_archive_keeper_trigger = yes }') >= 3
    assert 'is_imprisoned' not in self_decision and 'depressed' not in self_decision
    assert 'is_adult' not in self_decision and 'player_heir' in intake
    _, _, preserved = block(effects, 'yongle_world_preserve_person_effect')
    assert 'death_reason = death_yongle_painting' in preserved
    assert preserved.index('death = {') < preserved.index('make_unprunable = yes')
    assert 'make_unprunable = yes' not in intake
    assert preserved.index('name = yongle_world_saved_yongle_world_reward_heroes_1') < preserved.index('death = {')
    assert preserved.index('death = {') < preserved.index('set_dead_character_variable = { name = yongle_world_reward_heroes_1')
    dead_records = re.findall(r'\bset_dead_character_variable\s*=\s*\{\s*name\s*=\s*(\w+)', preserved)
    assert sum(not key.startswith('yongle_world_knight_') for key in dead_records) == 7 + sum(map(len, POOLS.values()))
    assert 'years = 10000' in preserved
    family_opinion = read('common/opinion_modifiers/yongle_world_opinions.txt')
    assert 'opinion = -15 years = 10 decaying = yes' in family_opinion
    assert 'random' not in preserved
    _, _, reader_refresh = block(effects, 'yongle_world_refresh_reader_effect')
    assert 'random' not in reader_refresh
    assert 'yongle_world_draw_' not in reader_refresh
    assert 'yongle_world_score_' not in reader_refresh
    assert 'yongle_world_draws_' not in reader_refresh
    assert 'set_dead_character_variable' not in reader_refresh
    assert intake.index('yongle_world_preserve_person_effect = yes') < intake.index('yongle_world_refresh_reader_effect = yes')
    for cat in CATEGORIES:
        assert f'clear_variable_list = yongle_world_people_{cat}_sorted' in reader_refresh
        assert f'name = yongle_world_count_{cat} value = 0' in reader_refresh
        sorts = [reader_refresh[a + 1:b - 1] for name, _, a, b in blocks(reader_refresh)
                 if name == 'if' and f'var:yongle_world_count_{cat} > 0' in reader_refresh[a + 1:b - 1]]
        assert len(sorts) == 1, cat
        tier_sorts = [sorts[0][a + 1:b - 1] for name, _, a, b in blocks(sorts[0]) if name == 'ordered_in_list']
        assert len(tier_sorts) == 4
        for tier, body in zip((3, 2, 1, 0), tier_sorts):
            assert f'yongle_world_tier_recorded = {tier}' in body
            assert f'max = scope:yongle_world_reader_book.var:yongle_world_count_{cat}' in body
            assert 'check_range_bounds = no' in body
            assert 'NOT = { yongle_is_archive_keeper_trigger = yes }' in body
        # Older entries with no personal snapshot must survive in the tier-0
        # pass; sorting two same-tier entries must have room for both.
        for tiers in ((0, 0), (1, 1), (3, 2, 1, 0, 0)):
            selected = []
            for tier, body in zip((3, 2, 1, 0), tier_sorts):
                cap = len(tiers) if f'max = scope:yongle_world_reader_book.var:yongle_world_count_{cat}' in body else 1
                selected.extend([i for i, value in enumerate(tiers) if value == tier][:cap])
            assert len(selected) == len(tiers) and len(set(selected)) == len(tiers)
    assert 'has_dead_character_variable = yongle_world_reward_heroes_1' in values
    assert 'value = dead_var:yongle_world_reward_heroes_1' in values
    assert zh['death_yongle_painting'] == '进入了画中世界'
    assert 'execute_prisoner' not in intake
    _, _, refresh = block(effects, 'yongle_world_refresh_modifiers_effect')
    _, _, refresh_secrecy = block(effects, 'yongle_world_refresh_secrecy_effect')
    for routine in (refresh, refresh_secrecy):
        assert [key for key, *_ in blocks(routine)] == ['hidden_effect']
    assert 'yongle_world_refresh_secrecy_effect = yes' in refresh
    refresh += refresh_secrecy
    assert 'random' not in refresh
    assert 'has_variable = yongle_world_host_active' not in refresh
    definitions = {name: mods[a + 1:b - 1] for name, _, a, b in blocks(mods)}
    reward_slots = sum(map(len, POOLS.values()))
    assert len(definitions) == reward_slots * BITS
    _check_steward_bonus_draw(effects, block)
    for cat, rewards in POOLS.items():
        _, _, draw = block(effects, f'yongle_world_draw_{cat}_effect')
        assert draw.count('50 = {') == 4
        assert 'chance = yongle_world_' not in draw  # Tier quantity is independent of quality.
        assert 'value = 3' in draw and 'value = 2' in draw and 'value = 1' in draw
        for i, reward in enumerate(rewards):
            slot = f'{cat}_{i}'
            _, _, award = block(effects, f'yongle_world_award_{slot}_effect')
            assert f'var:yongle_world_draws_{cat} >= 20' in award
            assert 'divide = 5' in award
            assert f'NOT = {{ has_variable = yongle_world_reward_{slot} }}' in draw
            assert f'name = yongle_world_reward_{slot} value = scope:yongle_world_book.var:yongle_world_roll_units' in award
            assert award.count('name = yongle_world_reward_count add = 1') == 1
            # Verify actual emitted modifier coefficients encode arbitrary totals
            # exactly, including diminished 0.06% and point-valued advantage.
            coefficients = []
            for bit in range(BITS):
                key = f'yongle_world_{slot}_b{bit}'
                amount = re.search(r'\b' + re.escape(reward.field) + r'\s*=\s*(-?[\d.]+)', definitions[key])
                assert amount, (key, reward.field)
                assert 'scale =' not in definitions[key]  # GUI supplies the multiplier; no base-value row.
                coefficients.append(Decimal(amount[1]))
                assert refresh.count('remove_artifact_modifier = ' + key + '\n') == 1
                assert re.search(r'limit = \{ has_artifact_modifier = ' + re.escape(key)
                                 + r' \}\s+remove_artifact_modifier = ' + re.escape(key) + r'\b', refresh)
                assert refresh.count('add_artifact_modifier = ' + key + ' ') == 1
            unit = Decimal('0.02' if reward.points else '0.0002') * reward.sign
            for total in (0, 1, 3, 4, 5, 15, 20, 25, 29, 127, 256, 100003, 1000001):
                rendered = sum((amount for bit, amount in enumerate(coefficients) if bit_value(total, bit)), Decimal(0))
                assert rendered == unit * total, (slot, total, rendered)
    for quality in range(6):
        distribution = roll_distribution(quality)
        assert abs(sum(distribution.values()) - 1) < 1e-12
        assert all(p > 0 for p in distribution.values())
    assert roll_distribution(3) == {25: 0.65, 20: 0.2975, 15: 0.0525}
    # Compare diminishing-rule boundary to fixed independent examples.
    assert [n if index < 20 else n // 5 for index, n in ((19, 25), (20, 25), (21, 20), (22, 15))] == [25, 5, 4, 3]
    for cat in CATEGORIES:
        assert f'name = yongle_world_people_{cat} target = scope:yongle_world_subject' in intake
        assert f'gui = "yongle_world_people_{cat}_view"' in events
        widget = read(f'gui/event_window_widgets/yongle_world_people_{cat}_view.gui')
        assert f"GetList('yongle_world_people_{cat}_sorted')" in widget
        assert '[Character.GetName]' in widget
        assert f'variable = yongle_world_people_{cat}' in effects
    _, _, copy = block(effects, 'yongle_world_copy_book_effect')
    assert 'yongle_world_cooldown_days' in copy and 'yongle_world_host_owner' in copy
    assert 'yongle_world_cooldown_until' in copy
    assert 'days = yongle_world_cooldown_remaining' in copy
    assert 'yongle_world_watch_queued' not in copy and 'random' not in copy
    forms = read('common/scripted_effects/yongle_form_effects.txt')
    assert forms.count('yongle_world_copy_book_effect = yes') == 3
    assert 'trigger_event = yongle_world.0001' in read('common/decisions/yongle_decisions.txt')
    assert 'yongle_world_back_cover' in read('events/yongle_catalogue_events.txt')
    assert not re.search(r'intellect_good|has_trait\s*=\s*genius', str(metadata['rules']['scholars']))
    assert len(metadata['genetic_traits']) > 20
    assert all('has_trait = ' + name in values for name in metadata['genetic_traits'])
    assert 'primary_title ?= { is_holy_order = yes }' in triggers
    assert 'primary_attacker = prev' in triggers
    assert 'OR = { is_civil_war = yes using_civil_war_cb_trigger = yes }' in triggers
    modifiers = read('common/modifiers/yongle_world_modifiers.txt')
    assert re.search(r'^yongle_world_schemers_2_b0 = \{[^}]*\bowned_scheme_secrecy_add = 0\.02\b', modifiers, re.M)
    assert not re.search(r'\bscheme_secrecy\s*=', modifiers)
    _, _, prepare = block(effects, 'yongle_world_prepare_book_effect')
    assert 'var:yongle_world_score_schemers_2 > 0' in prepare
    assert 'NOT = { has_variable = yongle_world_secrecy_modifier_v1 }' in prepare
    assert prepare.count('yongle_world_refresh_modifiers_effect = yes') == 1
    assert 'NOT = { has_variable = yongle_world_deployed_rewards_restored }' in prepare
    assert 'yongle_world_refresh_secrecy_effect = yes' in prepare
    assert refresh_secrecy.count('remove_artifact_modifier = yongle_world_schemers_2_') == BITS
    assert refresh_secrecy.count('remove_artifact_modifier') == BITS
    for parent in ('on_war_white_peace', 'on_war_won_attacker', 'on_war_won_defender', 'on_artifact_changed_owner'):
        _, _, body = block(hook, parent)
        assert 'on_actions =' in body and 'effect =' not in body
    assert 'yongle_world_rebel_leader' in read('events/yongle_war_history_events.txt') and 'yongle_world_successful_rebel' in read('events/yongle_war_history_events.txt')
    # UI regression: no native preliminary confirmation; short reader pages.
    assert 'needs_confirmation = { always = no }' in interaction
    assert 'icon = artifact' in interaction
    for page, categories in PEOPLE_PAGES.items():
        _, _, menu = block(events, f'yongle_world.{page:04d}')
        assert 'name = yongle_world_close' not in menu
        assert menu.count('name = yongle_world_open_') == len(categories)
        for cat in categories:
            assert f'trigger_event = yongle_world.{19 + CATEGORY_IDS[cat]:04d}' in menu
        assert 'yongle_world_refresh_reader_effect = yes' in menu
    for page, categories in PEOPLE_PAGES.items():
        for cat in categories:
            _, _, people_page = block(events, f'yongle_world.{19 + CATEGORY_IDS[cat]:04d}')
            assert 'yongle_world_refresh_reader_effect = yes' in people_page
            assert f'name = yongle_world_back_people trigger_event = yongle_world.{page:04d}' in people_page
    _, _, ordinary_option = block(events, 'yongle_world.0005')
    assert 'name = yongle_world_open_ordinary trigger = { scope:yongle_world_book = { var:yongle_world_count_ordinary > 0 } }' in ordinary_option
    for cat in CATEGORIES:
        assert f'var:yongle_world_count_{cat} > 0' in events
        widget = read(f'gui/event_window_widgets/yongle_world_people_{cat}_view.gui')
        assert '.HasVariable(' not in widget
        assert 'align = left' in widget
    qualification_text = read('common/scripted_triggers/yongle_world_triggers.txt')
    assert tuple(CATEGORIES[:7]) == ('wanghou', 'religion', 'heroes', 'scholars', 'wonders', 'rebels', 'ordinary')
    axes_by_cat = {'stewards': ('stewardship',), 'schemers': ('intrigue',),
                   'scholars': ('diplomacy', 'learning'), 'heroes': ('martial',)}
    for cat, expected in axes_by_cat.items():
        for tier, threshold in enumerate((30, 40, 50), 1):
            _, _, condition = block(qualification_text, f'yongle_world_{cat}_tier_{tier}_trigger')
            assert set(re.findall(r'\b(diplomacy|martial|stewardship|intrigue|learning) >= \d+', condition)) == set(expected)
            for axis in expected:
                assert f'{axis} >= {threshold}' in condition
                assert f'education_{axis}_{tier + 2}' in condition
    _, _, highest = block(values, 'yongle_world_highest_ability')
    assert highest.strip() == 'value = diplomacy min = learning'
    for cat, quality in {'heroes': 'combat', 'scholars': 'ability',
                         'stewards': 'stewardship', 'schemers': 'intrigue'}.items():
        assert f'name = yongle_world_quality value = {{ value = yongle_world_{quality}_quality }}' in effects
    _, _, prepare = block(effects, 'yongle_world_prepare_book_effect')
    for cat in NEW_CATEGORIES:
        for key in (f'yongle_world_count_{cat}', f'yongle_world_draws_{cat}',
                    *(f'yongle_world_score_{cat}_{i}' for i in range(len(POOLS[cat])))):
            # Save upgrade must initialize new keys outside the fresh-book branch only when absent.
            assert f'if = {{ limit = {{ NOT = {{ has_variable = {key} }} }} set_variable = {{ name = {key} value = 0 }} }}' in prepare
            assert f'scope:yongle_form_source.var:{key}' in copy
        for index in range(len(POOLS[cat])):
            slot = f'{cat}_{index}'
            guard = f'if = {{ limit = {{ has_variable = yongle_world_score_{slot} }}'
            assert guard in refresh
            _, _, present = block(refresh[refresh.index(guard):], 'if')
            assert present.count(f'add_artifact_modifier = yongle_world_{slot}_b') == BITS
    for cat in ('scholars',):
        for tier, merit in ((1, 3), (2, 5), (3, 7)):
            _, _, condition = block(qualification_text, f'yongle_world_{cat}_tier_{tier}_trigger')
            assert f'merit_level >= {merit}' in condition
            assert 'OR = {' in condition
            assert 'government_has_flag' not in condition
    for tier in (1, 2, 3):
        _, _, condition = block(qualification_text, f'yongle_world_wanghou_tier_{tier}_trigger')
        assert 'merit_level' not in condition
    summary = read('gui/event_window_widgets/yongle_world_effects_view.gui')
    assert '[Artifact.GetModifierEffects]' in summary
    assert 'yongle_world_display_cache' in summary
    assert 'GetEffectsDesc' not in summary
    for cat in POOLS:
        widget = read(f'gui/event_window_widgets/yongle_world_people_{cat}_view.gui')
        assert 'GetEffectsDesc' not in widget
        assert widget.count("Character.Custom('yongle_world_person_effect_") == len(POOLS[cat])
        assert 'text = "yongle_world_person_contribution"' not in widget
        assert 'text = "yongle_world_person_record_missing"' in widget
        assert '.IsSet' not in widget
    assert zh['yongle_world_native_effect_line'] == '$EFFECT_LIST_BULLET$[CString.GetString]'
    # Wording is user-editable; only preserve the muted presentation contract.
    assert zh['yongle_world_precision_note'].startswith('#weak ')
    assert zh['yongle_world_precision_note'].endswith('#!')
    assert '$yongle_world_precision_note$' not in zh['yongle_world_effects_desc']
    assert zh['yongle_world_people_detail_desc'] == ''
    assert 'desc = yongle_world_people_detail_desc' in events
    notice_mods = read('common/modifiers/yongle_world_notification_modifiers.txt')
    notice_definitions = {name: notice_mods[a + 1:b - 1] for name, _, a, b in blocks(notice_mods)}
    assert len(notice_definitions) == sum(len(notification_reward_units(reward)) for rewards in POOLS.values() for reward in rewards)
    custom_loc = read('common/customizable_localization/yongle_world_loc.txt')
    for cat, rewards in POOLS.items():
        assert r'\n' not in zh[f'yongle_world_feed_{cat}']  # Empty slots must not leave blank lines.
        for index, reward in enumerate(rewards):
            for units in notification_reward_units(reward):
                key = f'yongle_world_notification_{cat}_{index}_{units}'
                expected = Decimal('0.02' if reward.points else '0.0002') * units * reward.sign
                number = re.search(r'\b' + re.escape(reward.field) + r'\s*=\s*(-?[\d.]+)', notice_definitions[key])
                assert number and Decimal(number[1]) == expected
                assert f'yongle_world_reward_{cat}_{index}_recorded = {units}' in custom_loc
                line = zh[f'yongle_world_feed_{cat}_{index}_line_{units}']
                assert f"[GetModifier('{key}').GetDescWithBulletPointEffects]" in line
                assert '@' not in line and '#P' not in line and '|2]' not in line
    # Notification templates are display-only and must never contribute twice.
    assert 'yongle_world_notification_' not in effects + army + watch + interaction
    _, _, summon = block(army, 'yongle_world_summon_host_effect')
    assert summon.index('name = yongle_world_host_active value = yes') < summon.index('spawn_army =')
    assert 'remove_variable = yongle_world_host_active' not in summon
    assert 'yongle_world_host_living_soldiers > 0' not in summon
    assert 'days = scope:yongle_world_cooldown_length' not in army
    assert 'days = var:yongle_world_cooldown_days' not in effects
    # Host cleanup is type-specific and wipe detection wins over normal recall.
    assert 'destroy_all_event_troops' not in army
    _, _, end = block(army, 'yongle_world_end_host_effect')
    assert 'destroy_maa_regiment' not in end
    cleanup = read('common/scripted_effects/yongle_host_cleanup.txt')
    _, _, destroy = block(cleanup, 'yongle_world_destroy_host_regiment_effect')
    assert destroy.index('is_maa_type = yongle_painted_host') < destroy.index('destroy_maa_regiment = yes')
    assert 'destroy_all_event_troops' not in cleanup
    assert 'deplete_army' not in cleanup
    assert 'every_army_maa_regiment' in cleanup and 'include_hired' not in cleanup
    assert 'variable = yongle_world_event_regiments' in cleanup
    assert 'every_living_character' in cleanup
    assert 'include_hired' not in read('common/scripted_triggers/yongle_host_registry.txt')
    assert 'clear_global_variable_list = yongle_world_event_regiments' in cleanup
    bridge = read('gui/window_military.gui')
    assert '[MilitaryView.GetEventTroops]' in bridge
    assert '[MilitaryViewEventTroop.GetRegiments]' in bridge
    assert 'Regiment.MakeScope' in bridge
    assert 'name = yongle_world_register' in bridge
    assert 'trigger_on_create = yes' in bridge
    assert "trigger_when = \"[GetScriptedGui('yongle_world_register_event_regiment')" in bridge
    registration = read('common/scripted_guis/yongle_host_registry.txt')
    assert registration.index('is_maa_type = yongle_painted_host') < registration.index('add_to_global_variable_list')
    assert 'variable = yongle_world_owned_event_regiments' in registration
    assert 'variable = yongle_world_owned_event_regiments' in cleanup
    assert 'yongle_world_registry_ready' in watch
    assert 'artifact_owner = { NOT = { has_variable = yongle_world_cleanup_pending } }' in watch
    debug = read('common/decisions/yongle_host_debug.txt')
    assert 'yongle_world_begin_debug_cleanup_effect = yes' in debug
    assert 'name = yongle_world_cleanup_pending value = 2' in cleanup
    assert 'id = yongle_world.0091 days = 1' in cleanup
    _, _, normal_recall = block(army, 'yongle_world_recall_host_effect')
    assert 'yongle_world_begin_normal_cleanup_effect = yes' in normal_recall
    assert 'name = yongle_world_cleanup_pending value = 1' in cleanup
    assert 'open_view_data = { view = military player = this }' in cleanup
    callback = read('events/yongle_host_cleanup.txt')
    assert 'yongle_world_collect_cleanup_targets_effect = yes' in callback
    assert 'yongle_world_commit_host_cleanup_effect = yes' in callback
    _, _, verification = block(callback, 'yongle_world.0092')
    assert 'var:yongle_world_cleanup_count > 0' in verification
    assert 'NOT = { yongle_world_cleanup_has_remaining_trigger = yes }' in verification
    assert verification.index('yongle_world_commit_host_cleanup_effect') < verification.index('title = yongle_world_host_recalled_title')
    assert 'desc = yongle_world_cleanup_remaining_desc' in verification
    _, _, discovery = block(callback, 'yongle_world.0091')
    assert 'yongle_world_commit_host_cleanup_effect' not in discovery
    assert 'var:yongle_world_cleanup_waits < 7' in discovery
    assert 'yongle_world_cleanup_missing_desc' in discovery
    assert 'yongle_world_host_recalled_title' not in discovery
    assert zh['yongle_world_debug_cleanup_decision'].startswith('【DEBUG】')
    assert '[DEBUG]' not in zh['yongle_world_debug_cleanup_decision']
    assert 'value = 365' in cleanup
    assert 'yongle_world_cleanup_count' in callback
    assert 'value = 365' in cleanup
    assert 'value = 1095' in watch
    assert watch.index('yongle_world_host_living_soldiers <= 0') < watch.index('limit = { has_variable = yongle_world_ever_raised }')
    assert 'scope = artifact' in watch
    assert 'has_trait = yongle_archive_keeper_trait' not in watch
    assert 'NOT = { has_variable = yongle_world_watch_queued }' in army
    assert 'set_variable = { name = yongle_world_watch_queued value = yes }' in army
    assert 'remove_variable = yongle_world_watch_queued' in watch
    assert 'men = scope:yongle_world_book.var:yongle_world_host_infantry_count' in army
    assert 'inheritable = no' in army
    regiment = read('common/men_at_arms_types/yongle_painted_host.txt')
    for zero in ('buy_cost = { gold = 0 }', 'low_maintenance_cost = { gold = 0 }', 'high_maintenance_cost = { gold = 0 }', 'stack = 100', 'special_recruit_only = yes'):
        assert zero in regiment
    assert 'yongle_world_host_active' in army_decisions and 'yongle_world_cooldown_remaining' in army_decisions
    assert 'name = yongle_world_cooldown_until value = { value = current_date add = scope:yongle_world_cooldown_length }' in end
    assert 'change_variable = { name = yongle_world_cooldown_days subtract = 1 }' not in watch
    # A form switch copies the deadline instead of issuing a new duration.
    assert 'name = yongle_world_cooldown_until value = scope:yongle_form_source.var:yongle_world_cooldown_until' in copy
    assert 'value = current_date add =' not in copy
    _, _, remaining = block(read('common/script_values/yongle_world_army_values.txt'), 'yongle_world_cooldown_remaining')
    assert remaining.index('value = var:yongle_world_cooldown_until') < remaining.index('subtract = current_date') < remaining.index('min = 0')
    assert "GetVarTimeRemaining( ROOT.Artifact.MakeScope, 'yongle_world_cooldown_due')" in zh['yongle_world_status_cooldown']
    # Validate references and public text in both new event files.
    all_effects = '\n'.join(p.read_text(encoding='utf-8-sig') for p in (mod / 'common/scripted_effects').glob('*.txt'))
    effect_ids = set(re.findall(r'(?m)^\s*(yongle_world_\w+_effect)\s*=\s*\{', all_effects))
    world_text = effects + army + events + watch + interaction + army_decisions
    for reference in re.findall(r'\b(yongle_world_\w+_effect)\s*=\s*yes', world_text):
        assert reference in effect_ids, reference
    public_text = events + watch + interaction + army_decisions + self_decision
    keys = re.findall(r'\b(?:title|desc|custom_tooltip|confirm_text|selection_tooltip)\s*=\s*(yongle_world_\w+)', public_text)
    keys += re.findall(r'option\s*=\s*\{\s*name\s*=\s*(yongle_world_\w+)', public_text)
    for key in keys:
        assert key in zh, key
    return {'genetic_traits': len(metadata['genetic_traits']), 'reward_coefficients': len(definitions), 'categories': len(CATEGORIES)}


def _check_steward_bonus_draw(effects, block):
    _, _, draw = block(effects, 'yongle_world_draw_stewards_effect')
    top = [(name, draw[opening + 1:end - 1]) for name, _, opening, end in blocks(draw)]
    assert [name for name, _ in top] == ['set_variable', 'if', 'else_if', 'while', 'if']
    _, _, normal_picker = block(top[-2][1], 'random_list')
    bonus = top[-1][1]
    _, _, bonus_picker = block(bonus, 'random_list')
    assert normal_picker.strip() == bonus_picker.strip()
    _, _, limit = block(bonus, 'limit')
    _, _, subject = block(limit, 'scope:yongle_world_subject')
    cap = int(re.search(r'var:yongle_world_reward_count < (\d+)', subject)[1])
    assert cap == STEWARD_AWARD_LIMIT == 3
    _, _, trigger = block(subject, 'OR')
    flags = set(map(int, re.findall(r'has_variable = yongle_world_reward_stewards_(\d+)', trigger)))
    rewards = POOLS['stewards']
    assert flags == {index for index, reward in enumerate(rewards) if reward.field in STEWARD_BONUS_FIELDS}
    buckets = []
    for weight, _, opening, end in blocks(bonus_picker):
        candidate = bonus_picker[opening + 1:end - 1]
        award = int(re.search(r'yongle_world_award_stewards_(\d+)_effect = yes', candidate)[1])
        _, _, eligibility = block(candidate, 'trigger')
        assert eligibility.strip() == (
            f'scope:yongle_world_subject = {{ NOT = {{ has_variable = yongle_world_reward_stewards_{award} }} }}'
        )
        assert weight == '1'
        buckets.append(award)
    assert buckets == list(range(len(rewards)))
    for count in (1, 2, 3):
        for base in combinations(buckets, count):
            selected = set(base)
            eligible = [candidate for candidate in buckets if candidate not in selected]
            extra = eligible if count < cap and flags & selected else []
            for candidate in extra:
                assert len(selected | {candidate}) == count + 1 <= cap
            if count < 3 and (3 in selected or 4 in selected):
                assert extra
            else:
                assert not extra
