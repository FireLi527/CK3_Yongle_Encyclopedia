"""Regression checks for audited scope, cancellation and stale-callback paths."""
from itertools import product
import re
from prisoner_automation import SLOTS
from script_blocks import blocks
from world_rules import BITS, POOLS


def check_audit_boundaries(mod, block):
    read = lambda rel: (mod / rel).read_text(encoding='utf-8-sig')
    prison = read('events/yongle_prison_events.txt')
    _, _, artifact_tick = block(prison, 'yongle_prison.0100')
    _, _, character_tick = block(prison, 'yongle_prison.0101')
    assert 'scope = artifact' in artifact_tick and 'type = character_event' in character_tick
    for body in (artifact_tick, character_tick):
        assert 'exists = scope:yongle_prison_ticket' in body
        assert 'var:yongle_prison_generation = scope:yongle_prison_ticket' in body
        assert 'var:yongle_prison_deadline <= current_date' in body
    assert 'imprisoner = root' not in artifact_tick and 'any_prisoner' not in artifact_tick
    assert 'artifact_owner = { trigger_event = yongle_prison.0101 }' in artifact_tick
    for slot in range(1, SLOTS + 1):
        _, _, body = block(prison, f'yongle_prison.{10 + slot:04d}')
        for field, _, a, b in blocks(body):
            if field != 'option':
                continue
            option = body[a + 1:b - 1]
            if ('set_variable = { name = yongle_prison_priority_' in option
                    or 'name = yongle_prison_unset' in option):
                _, _, effect = block(option, 'hidden_effect')
                _, _, guarded = block(effect, 'if')
                _, _, limit = block(guarded, 'limit')
                assert 'yongle_prison_settings_book_valid_trigger = yes' in limit

    cleanup = read('common/scripted_effects/yongle_host_cleanup.txt')
    _, _, begin = block(cleanup, 'yongle_world_begin_cleanup_request_effect')
    assert 'save_scope_as = yongle_world_cleanup_requester' in begin
    assert 'open_view_data = { view = military player = this }' in begin
    assert 'player = root' not in begin
    assert 'yongle_world_cleanup_books' in begin
    assert 'var:yongle_world_host_owner = scope:yongle_world_cleanup_requester' in begin
    assert 'has_variable = yongle_world_host_active' in begin
    assert 'name = yongle_world_cleanup_generation add = 1' in begin
    callbacks = read('events/yongle_host_cleanup.txt')
    for event in ('yongle_world.0091', 'yongle_world.0092'):
        _, _, body = block(callbacks, event)
        _, _, gate = block(body, 'trigger')
        _, _, failed = block(body, 'on_trigger_fail')
        assert 'exists = scope:yongle_world_cleanup_ticket' in gate
        assert 'var:yongle_world_cleanup_generation = scope:yongle_world_cleanup_ticket' in gate
        assert 'var:yongle_world_cleanup_generation = scope:yongle_world_cleanup_ticket' in failed
    _, _, commit = block(cleanup, 'yongle_world_commit_host_cleanup_effect')
    assert 'variable = yongle_world_cleanup_books' in commit
    _, _, relink = block(cleanup, 'yongle_world_relink_cleanup_book_effect')
    assert 'target = scope:yongle_form_source' in relink
    assert 'target = scope:yongle_world_cleanup_linked_book' in relink
    assert 'name = yongle_reset_pending_book value = scope:yongle_world_cleanup_linked_book' in relink
    world = read('common/scripted_effects/yongle_world_effects.txt')
    _, _, copy = block(world, 'yongle_world_copy_book_effect')
    assert 'yongle_world_relink_cleanup_book_effect = yes' in copy
    hook = read('common/on_action/yongle_world_on_actions.txt')
    _, _, handover = block(hook, 'yongle_world_book_changed_owner')
    assert 'yongle_world_begin_normal_cleanup_effect = yes' in handover
    assert 'target = scope:yongle_world_transferred_book' in handover
    # A living previous owner must go through verified cleanup. Direct
    # finalization is reserved for an absent/deceased non-inheritable owner.
    assert handover.index('yongle_world_begin_normal_cleanup_effect') < handover.index('yongle_world_end_host_effect')
    watch = read('events/yongle_world_army_events.txt')
    assert 'var:yongle_world_host_owner = { NOT = { has_variable = yongle_world_cleanup_pending } }' in watch
    army = read('common/scripted_effects/yongle_world_army_effects.txt')
    _, _, summon = block(army, 'yongle_world_summon_host_effect')
    assert summon.index('name = yongle_world_host_roster_count value = var:yongle_world_people_count') < summon.index('name = yongle_world_host_active value = yes') < summon.index('spawn_army = {')
    assert 'men = scope:yongle_world_book.var:yongle_world_host_infantry_count' in summon
    assert 'value = scope:yongle_form_source.var:yongle_world_host_roster_count' in copy
    _, _, record_person = block(world, 'yongle_world_record_person_effect')
    assert 'yongle_world_host_roster_count' not in record_person
    assert 'spawn_army' not in record_person and 'change_maa_regiment_size' not in record_person
    _, _, refresh = block(world, 'yongle_world_refresh_modifiers_effect')
    _, _, secrecy = block(world, 'yongle_world_refresh_secrecy_effect')
    assert 'yongle_world_host_active' not in refresh + secrecy
    assert (refresh + secrecy).count('add_artifact_modifier') == sum(map(len, POOLS.values())) * BITS
    assert 'yongle_world_refresh_modifiers_effect' not in summon
    registration = read('common/scripted_guis/yongle_host_registry.txt')
    assert 'var:yongle_world_host_owner = root' in registration
    assert 'has_variable = yongle_world_host_active' in registration
    assert 'name = yongle_world_host_active value = yes' not in registration
    assert 'name = yongle_world_host_owner value = root' not in registration
    _, _, recall = block(army, 'yongle_world_recall_host_effect')
    assert 'limit = { NOT = { yongle_world_owned_book_cleanup_busy_trigger = yes } }' in recall

    research = read('common/scripted_effects/yongle_research_effects.txt')
    _, _, start = block(research, 'yongle_start_compilation_effect')
    _, _, cancel = block(research, 'yongle_clear_research_effect')
    assert start.index('name = yongle_job_compiler value = scope:yongle_compiler') < start.index('add_character_modifier')
    assert cancel.index('var:yongle_job_compiler ?=') < cancel.index('remove_variable = yongle_job_compiler')
    assert 'remove_character_modifier = yongle_scholarly_exhaustion' in cancel
    manual = read('events/yongle_research_events.txt')
    _, _, interrupted = block(manual, 'yongle_research.0013')
    assert 'immediate = { yongle_clear_research_effect = yes }' in interrupted
    _, _, close_interrupted = block(interrupted, 'option')
    assert 'yongle_clear_research_effect' not in close_interrupted
    lifecycle = read('common/on_action/yongle_research_lifecycle.txt')
    assert 'on_death = { on_actions = { yongle_research_owner_before_death } }' in lifecycle
    assert 'remove_character_modifier = yongle_scholarly_exhaustion' in lifecycle
    reset = read('common/scripted_effects/yongle_reset_effects.txt')
    _, _, reset_world = block(reset, 'yongle_reset_world_effect')
    _, _, request_reset = block(reset, 'yongle_request_world_reset_effect')
    assert 'yongle_prison_stop_effect = yes' in reset_world and 'yongle_prison_stop_effect = yes' in request_reset

    # Evaluate the actual flat artifact trigger for early/stale/missing inputs.
    # An omitted generated guard must fail a case, rather than merely testing a
    # hand-written copy of the intended boolean expression.
    _, _, actual_gate = block(artifact_tick, 'trigger')
    lines = [line.strip() for line in actual_gate.splitlines() if line.strip()]

    def accepts(variables, ticket, now):
        for line in lines:
            has = re.fullmatch(r'has_variable = (\w+)', line)
            if has:
                if has[1] not in variables:
                    return False
                continue
            if line == 'exists = scope:yongle_prison_ticket':
                if ticket is None:
                    return False
                continue
            comparison = re.fullmatch(r'var:(\w+) (<=|=) (current_date|scope:yongle_prison_ticket)', line)
            assert comparison, ('Unsupported predicate in tested trigger', line)
            value = variables.get(comparison[1])
            other = now if comparison[3] == 'current_date' else ticket
            if value is None or other is None:
                return False
            if comparison[2] == '<=' and not value <= other:
                return False
            if comparison[2] == '=' and value != other:
                return False
        return True

    gate_cases = 0
    for enabled, deadline_exists, ticket_exists, matches, due in product((False, True), repeat=5):
        variables = {'yongle_prison_generation': 7}
        if enabled:
            variables['yongle_prison_enabled'] = 1
        if deadline_exists:
            variables['yongle_prison_deadline'] = 40 if due else 60
        ticket = (7 if matches else 8) if ticket_exists else None
        assert accepts(variables, ticket, 50) == all((enabled, deadline_exists, ticket_exists, matches, due))
        gate_cases += 1
    return {'callback_gate_cases': gate_cases, 'scope_handoffs': ['artifact-to-character', 'book-to-host-owner'],
            'covered': ['stale settings', 'early timer', 'stale timer failure', 'transfer during cleanup',
                        'form change during cleanup', 'cancel compilation', 'owner death', 'reset during automation']}
