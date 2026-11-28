"""Check generated automatic/manual routing and shared job invariants."""
import re
from pathlib import Path

from script_blocks import blocks, body as named, top_scalar


def _check_inheritance(read, schedule):
    hooks = read('common/on_action/yongle_auto_inheritance.txt')
    assert named(named(hooks, 'on_death'), 'on_actions').strip() == 'yongle_auto_before_succession'
    assert named(named(hooks, 'on_artifact_changed_owner'), 'on_actions').strip() == 'yongle_auto_book_inherited'
    snapshot = named(named(hooks, 'yongle_auto_before_succession'), 'effect')
    assert 'has_variable = yongle_is_encyclopedia' in snapshot
    assert 'name = yongle_auto_inheritance_from value = root' in snapshot
    artifact = named(snapshot, 'every_character_artifact')
    [legacy] = [artifact[o + 1:e - 1] for field, _, o, e in blocks(artifact)
                if field == 'if' and 'has_variable = yongle_auto_max_rarity' in artifact[o + 1:e - 1]]
    assert 'root = { has_variable = yongle_auto_max_rarity }' in named(legacy, 'limit')
    assert 'name = yongle_auto_inherited_rarity value = root.var:yongle_auto_max_rarity' in legacy
    assert 'name = yongle_auto_inherited_running value = yes' in legacy
    transfer = named(hooks, 'yongle_auto_book_inherited')
    gate = named(transfer, 'trigger')
    assert all(rule in gate for rule in ('artifact_owner = scope:owner', 'exists = scope:old_owner',
                                         'var:yongle_auto_inheritance_from = scope:old_owner'))
    effect = named(transfer, 'effect')
    heir = named(effect, 'scope:owner')
    [ranked] = [heir[o + 1:e - 1] for field, _, o, e in blocks(heir)
                if field == 'if' and 'has_variable = yongle_auto_inherited_rarity' in heir[o + 1:e - 1]]
    resume = named(ranked, 'if')
    assert 'has_variable = yongle_auto_inherited_running' in named(resume, 'limit')
    assert 'id = yongle_auto.0004 days = 1' in resume and heir.count('id = yongle_auto.0004') == 1
    assert 'is_ai = no' in named(named(schedule, 'if'), 'limit')
    assert 'value = root.var:yongle_auto_inherited_rarity' in ranked
    assert 'value = root.var:yongle_auto_inherited_threshold' in heir
    assert 'add_character_flag = yongle_auto_always_self' in heir
    assert 'name = yongle_auto_inherited_mute value = 1' in snapshot
    assert 'add_character_flag = yongle_auto_artifact_notices_muted' in heir
    assert 'limit = { root.var:yongle_auto_inherited_mute = 1 }' in heir
    assert 'yongle_auto_artifact_failures_muted' not in hooks
    assert effect.index('scope:owner') < effect.index('remove_variable = yongle_auto_inheritance_from')
    for transient in ('yongle_auto_food', 'yongle_pending_food', 'yongle_auto_job',
                      'yongle_auto_generation', 'yongle_research_busy'):
        assert transient not in hooks


def check_automatic(mod, block):
    def read(path):
        return (mod / path).read_text(encoding='utf-8-sig')

    events = read('events/yongle_auto_events.txt')
    effects = read('common/scripted_effects/yongle_auto_effects.txt')
    manual = read('events/yongle_research_events.txt')
    research = read('common/scripted_effects/yongle_research_effects.txt')
    triggers = read('common/scripted_triggers/yongle_research_triggers.txt')
    auto_triggers = read('common/scripted_triggers/yongle_auto_triggers.txt')
    _, _, artifact_eligibility = block(auto_triggers, 'yongle_auto_artifact_trigger')
    _, _, guarded = block(artifact_eligibility, 'trigger_if')
    assert 'limit = { exists = artifact_owner }' in guarded
    assert 'is_equipped = no' in guarded
    assert 'trigger_else = { always = no }' in artifact_eligibility
    _, _, continuation_guard = block(auto_triggers, 'yongle_auto_continue_trigger')
    _, _, inventory = block(continuation_guard, 'any_character_artifact')
    assert 'this = scope:yongle_food' in inventory
    assert 'yongle_auto_artifact_trigger = yes' in inventory
    assert 'scope:yongle_food = {' not in continuation_guard
    _, _, origin = block(auto_triggers, 'yongle_auto_job_trigger')
    assert 'has_character_flag = yongle_auto_job' in origin
    assert 'var:yongle_auto_food = scope:yongle_food' in origin
    assert 'yongle_auto_max_rarity' not in origin

    # All callbacks distinguish this job's origin, even when automation is on.
    from automatic_compilation import ROUTES, SELF_FUNDING_THRESHOLDS, route_id
    for code in ROUTES:
        _, _, router = block(events, route_id(code))
        assert 'limit = { yongle_auto_job_trigger = yes }' in router
        if code == '0041':
            assert 'else = { yongle_finish_record_effect = yes' in router
            assert router.index('else = { yongle_finish_record_effect = yes') < router.index('trigger_event = yongle_research.0041')
        else:
            assert f'else = {{ trigger_event = yongle_research.{code} }}' in router
        assert 'yongle_auto_max_rarity' not in router
    _, _, completion = block(manual, 'yongle_research.0041')
    assert 'hidden = yes' not in completion
    assert 'yongle_finish_record_effect' not in completion
    assert 'character = scope:yongle_compiler' in completion
    assert 'NOT = { scope:yongle_compiler = root }' in completion

    # The auto interval never locks manual entry. Both entry paths share the
    # pending artifact lock throughout research, dialogs and compilation.
    _, _, ready = block(triggers, 'yongle_ready_trigger')
    assert 'exists = var:yongle_pending_food' in ready
    assert 'yongle_research_busy' in ready
    assert 'yongle_auto_next_allowed' not in ready
    _, _, tick = block(events, 'yongle_auto.0002')
    assert 'yongle_ready_trigger = yes' in tick
    assert 'NOT = { has_variable = yongle_auto_next_allowed }' in tick
    assert tick.index('add_character_flag = yongle_auto_job') < tick.index('yongle_begin_research_effect = yes')
    assert tick.count('id = yongle_auto.0002 days = 7') == 1
    assert 'gold < yongle_helper_fee' not in tick  # No helper payment is needed for self research.
    _, _, schedule = block(effects, 'yongle_auto_schedule_tick_effect')
    _check_inheritance(read, schedule)
    assert 'NOT = { has_character_flag = yongle_auto_tick_queued }' not in schedule
    assert 'name = yongle_auto_generation add = 1' in schedule
    assert 'name = yongle_auto_ticket value = var:yongle_auto_generation' in schedule
    assert 'var:yongle_auto_generation = scope:yongle_auto_ticket' in tick
    assert tick.index('var:yongle_auto_generation = scope:yongle_auto_ticket') < tick.index('remove_character_flag = yongle_auto_tick_queued')
    _, _, finish = block(events, 'yongle_auto.1041')
    assert 'name = yongle_auto_next_allowed value = yes days = 30' in finish
    assert 'yongle_finish_record_effect = yes' in finish
    assert finish.index('name = yongle_auto_finishing_record value = yes') < finish.index('yongle_finish_record_effect = yes')
    assert finish.index('yongle_finish_record_effect = yes') < finish.index('clear_saved_scope = yongle_auto_finishing_record')
    assert 'yongle_auto_silent_record' not in finish
    _, _, record = block(research, 'yongle_finish_record_effect')
    assert 'yongle_devour_effect = yes' in record
    _, _, devour = block(read('common/scripted_effects/yongle_effects.txt'), 'yongle_devour_effect')
    assert devour.index('copy_artifact_modifiers') < devour.index('destroy_owned_artifact') < devour.index('send_interface_message')
    assert 'title = yongle_fed_title' in devour
    assert 'right_icon = scope:yongle_notification_artifact' in devour
    assert 'send_interface_toast' not in devour
    assert 'yongle_auto_silent_record' not in devour
    message_types = read('common/messages/yongle_messages.txt')
    for kind in ('notice', 'success', 'failure'):
        _, _, message_type = block(message_types, f'yongle_{kind}_message')
        assert 'display = feed' in message_type
        assert 'combine_into_one = no' in message_type
    for kind in ('success', 'failure'):
        _, _, result_message = block(effects, f'yongle_auto_result_{kind}_effect')
        assert 'send_interface_message = {' in result_message
        assert 'right_icon = scope:yongle_notification_artifact' in result_message
        assert 'send_interface_toast' not in result_message
        assert 'limit = { yongle_auto_artifact_notices_allowed_trigger = yes }' in result_message
    _, _, start_compile = block(research, 'yongle_start_compilation_effect')
    assert start_compile.index('save_scope_as = yongle_compiler') < start_compile.index('title = yongle_compile_started_title')
    assert 'right_icon = scope:yongle_notification_artifact' in start_compile
    _, _, start_paid = block(research, 'yongle_pay_and_record_effect')
    assert start_paid.index('pay_short_term_gold') < start_paid.index('title = yongle_research_started_title')
    assert 'right_icon = scope:yongle_notification_artifact' in start_paid

    _, _, settings = block(events, 'yongle_auto.0001')
    assert settings.count('option = {') == 3
    assert 'trigger_event = yongle_prison.0001' in settings
    assert 'trigger_event = yongle_auto.0005' in settings
    assert 'set_variable' not in settings and 'remove_variable' not in settings
    _, _, settings = block(events, 'yongle_auto.0005')
    assert settings.count('option = {') == 7
    assert 'trigger_event = yongle_auto.0001' in settings
    assert 'yongle_prison.0001' not in settings
    assert 'name = yongle_auto_threshold_open' in settings
    assert 'trigger_event = yongle_auto.0006' in settings
    assert 'name = yongle_auto_rarity_open' in settings
    assert 'trigger_event = yongle_auto.0007' in settings
    assert 'name = yongle_auto_allow_' not in settings
    settings_options = {top_scalar(option, 'name'): option
                        for field, _, o, e in blocks(settings) if field == 'option'
                        for option in [settings[o + 1:e - 1]]}
    start = settings_options['yongle_auto_start']
    stop_option = settings_options['yongle_auto_stop']
    notice = settings_options['yongle_auto_artifact_notices']
    assert 'yongle_auto.0008' not in events
    assert 'yongle_auto_artifact_failures_muted' not in events + effects
    assert 'trigger_event = yongle_auto.0005' in notice
    assert 'add_character_flag = yongle_auto_artifact_notices_muted' in notice
    assert 'remove_character_flag = yongle_auto_artifact_notices_muted' in notice
    assert 'yongle_auto_max_rarity' not in notice
    _, _, can_start = block(start, 'trigger')
    assert 'has_variable = yongle_auto_rarity_setting' in can_start
    assert 'NOT = { has_variable = yongle_auto_max_rarity }' in can_start
    assert 'name = yongle_auto_max_rarity value = var:yongle_auto_rarity_setting' in start
    assert 'id = yongle_auto.0004 days = 1' in start
    assert 'trigger = { has_variable = yongle_auto_max_rarity }' in stop_option
    assert 'yongle_auto_stop_scheduling_effect = yes' in stop_option
    assert all('trigger_event = yongle_auto.0005' in option for option in (start, stop_option))
    assert 'trigger_event' not in settings_options['yongle_close']
    _, _, rarity_menu = block(events, 'yongle_auto.0007')
    rarity_options = [rarity_menu[o + 1:e - 1] for field, _, o, e in blocks(rarity_menu) if field == 'option']
    assert len(rarity_options) == 5
    back = rarity_options[-1]
    assert top_scalar(back, 'name') == 'yongle_auto_back_artifact'
    assert 'trigger_event = yongle_auto.0005' in back and 'set_variable' not in back and 'id = yongle_auto.0004' not in back
    _, _, thresholds = block(events, 'yongle_auto.0006')
    assert thresholds.count('option = {') == len(SELF_FUNDING_THRESHOLDS) + 3
    assert thresholds.count('trigger_event = yongle_auto.0005') == len(SELF_FUNDING_THRESHOLDS) + 3
    assert thresholds.count('remove_variable = yongle_auto_self_threshold') == 2
    assert thresholds.count('remove_character_flag = yongle_auto_always_self') == len(SELF_FUNDING_THRESHOLDS) + 1
    assert 'name = yongle_auto_threshold_always_self' in thresholds
    assert thresholds.count('add_character_flag = yongle_auto_always_self') == 1
    assert 'yongle_auto_max_rarity' not in thresholds
    for amount in SELF_FUNDING_THRESHOLDS:
        assert f'name = yongle_auto_threshold_{amount}' in thresholds
        assert f'name = yongle_auto_self_threshold value = {amount}' in thresholds
    _, _, force_self = block(auto_triggers, 'yongle_auto_force_self_trigger')
    _, _, always_self = block(force_self, 'trigger_if')
    _, _, balance_guard = block(force_self, 'trigger_else_if')
    assert 'is_ai = no' in force_self
    assert 'limit = { has_character_flag = yongle_auto_always_self }' in always_self
    assert 'always = yes' in always_self and 'gold' not in always_self
    assert 'limit = { has_variable = yongle_auto_self_threshold }' in balance_guard
    assert 'gold < var:yongle_auto_self_threshold' in balance_guard
    assert 'trigger_else = { always = no }' in force_self
    for rank, rarity in enumerate(('common', 'masterwork', 'famed', 'illustrious'), 1):
        option = rarity_options[rank - 1]
        assert top_scalar(option, 'name') == f'yongle_auto_allow_{rarity}'
        assert f'name = yongle_auto_rarity_setting value = {rank}' in option
        _, _, choose = block(option, 'hidden_effect')
        _, _, active = block(choose, 'if')
        assert 'limit = { has_variable = yongle_auto_max_rarity }' in active
        assert f'name = yongle_auto_max_rarity value = {rank}' in active
        assert 'id = yongle_auto.0004' not in option and 'trigger_event = yongle_auto.0005' in option
        assert f'rarity = {rarity} artifact_owner = {{ var:yongle_auto_max_rarity >= {rank}' in auto_triggers
    assert 'is_equipped = no' in auto_triggers
    _, _, funds = block(effects, 'yongle_auto_funds_stop_effect')
    assert funds.index('yongle_auto_stop_scheduling_effect = yes') < funds.index('trigger_event = yongle_auto.0003')
    assert 'limit = { NOT = { has_character_flag = yongle_auto_artifact_notices_muted } }' in funds
    _, _, stop = block(effects, 'yongle_auto_stop_scheduling_effect')
    assert stop.index('name = yongle_auto_rarity_setting value = var:yongle_auto_max_rarity') < stop.index('remove_variable = yongle_auto_max_rarity')
    assert 'yongle_auto_cancel_effect = yes' in funds
    _, _, payment = block(effects, 'yongle_auto_pay_effect')
    assert payment.index('gold < yongle_helper_fee') < payment.index('yongle_pay_and_record_effect = yes')
    assert 'yongle_auto_funds_stop_effect = yes' in payment
    assert 'limit = { gold < yongle_helper_fee yongle_helper_still_valid_trigger = yes }' in payment
    _, _, paid = block(research, 'yongle_pay_and_record_effect')
    assert paid.count('pay_short_term_gold') == 1
    assert paid.index('gold = yongle_helper_fee') < paid.index('duel = {')
    _, _, third = block(events, 'yongle_auto.1034')
    assert 'yongle_failed_compilation_opinion' in third
    assert 'yongle_abandon_research_effect = yes' in third

    # The first usable character in descending learning order is the best
    # candidate. Rejected characters leave a persistent queue before checks.
    _, _, scan = block(effects, 'yongle_auto_scan_batch_effect')
    assert 'variable = yongle_auto_search_queue' in scan
    assert 'order_by = learning' in scan and 'max = 32' in scan
    assert scan.index('remove_list_variable = {') < scan.index('yongle_helper_still_valid_trigger = yes')
    assert 'NOT = { exists = var:yongle_auto_selected_scholar }' in scan
    assert 'yongle_auto_begin_search_effect = yes' not in scan
    assert 'id = yongle_auto.0101 days = 1' in scan
    continuation = scan[scan.index('checked next 32 helpers'):scan.index('helper queue exhausted')]
    assert 'set_variable' not in continuation
    assert 'add_character_flag' not in continuation
    assert 'yongle_auto_begin_search_effect' not in continuation
    _, _, payment = block(effects, 'yongle_auto_pay_effect')
    assert 'yongle_auto_next_candidate_effect = yes' in payment
    assert 'yongle_auto_begin_search_effect = yes' not in payment
    assert payment.index('yongle_auto_restore_job_effect = yes') < payment.index('yongle_can_finish_research_trigger = yes')
    assert 'clear_variable_list = yongle_auto_search_queue' not in payment
    _, _, restore = block(effects, 'yongle_auto_restore_job_effect')
    assert 'var:yongle_auto_selected_scholar ?= { save_scope_as = yongle_scholar }' in restore
    assert 'var:yongle_pending_food ?= { save_scope_as = yongle_food }' in restore
    assert restore.index('clear_saved_scope = yongle_food') < restore.index('var:yongle_pending_food ?=')
    _, _, failure_notice = block(effects, 'yongle_auto_result_failure_effect')
    assert 'yongle_auto_invalidate_snapshot_effect = yes' in failure_notice
    _, _, retry = block(effects, 'yongle_auto_retry_effect')
    assert 'id = yongle_auto.0103 days = 2' in retry
    _, _, next_helper = block(events, 'yongle_auto.0103')
    assert 'yongle_auto_begin_search_effect = yes' in next_helper
    _, _, begin_search = block(effects, 'yongle_auto_begin_search_effect')
    assert 'NOT = { has_variable = yongle_auto_snapshot_ready }' in begin_search
    assert 'variable = yongle_auto_snapshot' in begin_search
    _, _, exhausted = block(effects, 'yongle_auto_snapshot_exhausted_effect')
    assert 'else = { yongle_auto_begin_self_research_effect = yes }' in exhausted
    assert 'yongle_auto_abort_effect' not in exhausted
    _, _, self_research = block(effects, 'yongle_auto_begin_self_research_effect')
    assert 'yongle_job_valid_trigger = yes' in self_research
    assert 'yongle_auto_continue_trigger = yes' in self_research
    assert 'NOT = { yongle_is_archive_keeper_trigger = yes }' in self_research
    assert 'set_variable = { name = yongle_auto_selected_scholar value = scope:yongle_owner }' in self_research
    assert 'NOT = { has_character_flag = yongle_auto_self_research }' in self_research
    assert 'pay_short_term_gold' not in self_research and 'yongle_pay_and_record_effect' not in self_research
    assert 'name = yongle_research_due value = yes days = 7' in self_research
    # Recheck queued helper work before selecting or paying a candidate.
    for previous_stage, next_step in ((begin_search, 'every_courtier_or_guest'), (scan, 'ordered_in_list'),
                                      (payment, 'gold < yongle_helper_fee')):
        assert previous_stage.index('limit = { yongle_auto_force_self_trigger = yes }') < previous_stage.index(next_step)
        assert re.search(r'limit = \{ yongle_auto_force_self_trigger = yes \}\s+yongle_auto_begin_self_research_effect = yes', previous_stage)
    assert 'yongle_auto_force_self_trigger' not in self_research
    # The native manual and automatic fallback must use the same challenge and
    # delayed result callbacks, including the same difficulty and random weights.
    _, _, manual_self_menu = block(manual, 'yongle_research.0010')
    _, _, manual_option = block(manual_self_menu, 'option')
    _, _, manual_duel = block(manual_option, 'duel')
    duel_match = re.search(r'\bduel\s*=\s*\{', self_research)
    assert duel_match
    _, _, automatic_duel = block(self_research[duel_match.start():], 'duel')
    assert re.sub(r'\s+', '', manual_duel) == re.sub(r'\s+', '', automatic_duel)
    assert self_research.count('id = yongle_research.0111') == automatic_duel.count('id = yongle_research.0111') == 1
    _, _, self_success = block(events, 'yongle_auto.1011')
    assert 'add_character_flag = yongle_self_record' in self_success
    assert 'yongle_start_compilation_effect = yes' in self_success
    _, _, self_failure = block(events, 'yongle_auto.1012')
    assert 'yongle_abandon_research_effect = yes' in self_failure
    assert 'yongle_auto_retry_effect' not in self_failure
    for callback in ('0111', '0112'):
        _, _, body = block(manual, 'yongle_research.' + callback)
        assert body.index('yongle_auto_restore_job_effect = yes') < body.index('yongle_job_valid_trigger = yes')
    assert payment.index('has_character_flag = yongle_auto_self_research') < payment.index('gold < yongle_helper_fee')
    assert 'yongle_auto_selected_scholar' in scan
    _, _, initialization = block(events, 'yongle_auto.0004')
    assert 'hidden = yes' in initialization
    assert 'immediate = { yongle_auto_schedule_tick_effect = yes }' in initialization
    assert 'id = yongle_auto.0004' not in rarity_menu
    assert settings.count('id = yongle_auto.0004 days = 1') == 1
    assert 'yongle_auto_schedule_tick_effect = yes' not in settings
    _, _, clear = block(research, 'yongle_clear_research_effect')
    assert 'remove_character_flag = yongle_auto_job' in clear
    assert 'remove_character_flag = yongle_auto_self_research' in clear
    assert 'remove_variable = yongle_auto_max_rarity' not in clear
    assert 'remove_variable = yongle_auto_next_allowed' not in clear
    assert 'clear_variable_list = yongle_auto_search_queue' in clear
    assert 'remove_variable = yongle_auto_search_version' in clear
    assert 'remove_variable = yongle_auto_snapshot_ready' not in clear
    assert 'clear_variable_list = yongle_auto_snapshot\n' not in clear
    decision = read('common/decisions/yongle_auto_decision.txt')
    assert 'is_valid = { always = yes }' not in decision
    assert 'text = yongle_auto_requires_book' in decision
    assert 'custom_tooltip = yongle_auto_settings_effect' in decision
    assert manual.count('custom_tooltip = yongle_self_burden_tt') == 1
    assert manual.count('custom_tooltip = yongle_helper_burden_tt') == 1
    assert manual.count('custom_tooltip = yongle_compiler_burden_tt') == 1
    assert 'yongle_clear_research_effect = yes' in record
    _, _, clear_compiler_job = block(research, 'yongle_clear_research_effect')
    assert 'var:yongle_job_compiler ?=' in clear_compiler_job
    assert 'remove_character_modifier = yongle_scholarly_exhaustion' in clear_compiler_job
    assert clear_compiler_job.index('remove_character_modifier') < clear_compiler_job.index('remove_variable = yongle_job_compiler')
    assert record.index('yongle_clear_research_effect') < record.index('yongle_devour_effect')
    assert 'custom_tooltip = yongle_helper_burden_tt' not in research
    assert start_compile.count('add_character_modifier') == 1
    assert 'scope:yongle_compiler = {' in start_compile
    assert 'add_character_modifier' not in record
    assert 'add_character_modifier' not in start_paid

    # References from decisions and effects matter as much as event references.
    all_text = '\n'.join(p.read_text(encoding='utf-8-sig') for p in mod.rglob('*.txt'))
    definitions = set(re.findall(r'(?m)^\s*(yongle\w*\.\d+)\s*=\s*\{', all_text))
    for reference in re.findall(r'(?:trigger_event\s*=|\bid\s*=)\s*(yongle\w*\.\d+)', all_text):
        assert reference in definitions, reference
