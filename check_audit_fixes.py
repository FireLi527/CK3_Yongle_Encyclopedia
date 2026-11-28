"""Regressions for optional-scope safety, death cleanup and bulk recall order."""
from script_blocks import blocks, body as body



def check_audit_fixes(mod):
    read = lambda relative: (mod / relative).read_text(encoding='utf-8-sig')
    busy = body(read('common/scripted_triggers/yongle_host_cleanup.txt'), 'yongle_world_owned_book_cleanup_busy_trigger')
    candidates = body(body(busy, 'OR'), 'any_character_artifact')
    # Not merely an exists sibling: both unsafe links must be inside guards.
    guard = body(candidates, 'trigger_if')
    assert 'exists = var:yongle_world_host_owner' in body(guard, 'limit')
    owner = body(guard, 'var:yongle_world_host_owner')
    alive = body(owner, 'trigger_if')
    assert 'is_alive = yes' in body(alive, 'limit')
    assert 'has_variable = yongle_world_cleanup_pending' in alive
    assert 'always = no' in body(candidates, 'trigger_else')
    assert 'always = no' in body(owner, 'trigger_else')

    hooks = read('common/on_action/yongle_knights.txt')
    native = body(hooks, 'on_death')
    assert 'on_actions = { yongle_knight_before_death }' in native and 'effect =' not in native
    callback = body(hooks, 'yongle_knight_before_death')
    assert 'has_trait = yongle_painted_knight_trait' in body(callback, 'trigger')
    effects = read('common/scripted_effects/yongle_knights.txt')
    death = body(effects, 'yongle_world_knight_before_death_effect')
    assert death.index('is_alive = yes') < death.index('exists = var:yongle_world_knight_owner') < death.index('var:yongle_world_knight_owner = {')
    assert death.index('remove_list_variable = { name = yongle_world_owned_knights') < death.index('yongle_world_refresh_knight_capacity_effect = yes')
    for preserved in ('yongle_world_knight_count', 'yongle_world_knight_sources', 'yongle_world_deployed_knight_count', 'yongle_world_host_roster_count'):
        assert preserved not in death, preserved
    recall = body(effects, 'yongle_world_clear_deployed_knights_effect')
    assert recall.index('remove_list_variable = { name = yongle_world_owned_knights') < recall.index('death = {') < recall.index('clear_variable_list = yongle_world_deployed_knights') < recall.index('yongle_world_refresh_knight_capacity_effect = yes')
    assert recall.count('yongle_world_refresh_knight_capacity_effect = yes') == 1
    assert 'any_in_list = { variable = yongle_world_owned_knights this = scope:yongle_world_dying_knight }' in death
    begin = body(read('common/scripted_effects/yongle_host_cleanup.txt'), 'yongle_world_begin_cleanup_request_effect')
    guarded = [begin[a+1:e-1] for name, _, a, e in blocks(begin) if name == 'if'
               and body(begin[a+1:e-1], 'limit').strip() == 'has_variable = yongle_world_cleanup_generation']
    assert len(guarded) == 1
    ticket = 'name = yongle_world_cleanup_ticket value = var:yongle_world_cleanup_generation'
    assert ticket in guarded[0] and begin.count(ticket) == 1
    assert begin.index('name = yongle_world_cleanup_generation add = 1') < begin.index(ticket)
    assert 'trigger_event = { id = yongle_world.0091 days = 1 }' in guarded[0]
    keeper = body(read('common/scripted_triggers/yongle_keeper_triggers.txt'), 'yongle_is_archive_keeper_trigger')
    guarded_keeper = body(keeper, 'trigger_if')
    assert body(guarded_keeper, 'limit').strip() == 'exists = this'
    assert 'has_trait = yongle_archive_keeper_trait' in body(guarded_keeper, 'OR')
    assert 'has_character_flag = yongle_archive_keeper' in body(guarded_keeper, 'OR')
    assert body(keeper, 'trigger_else').strip() == 'always = no'
    return {'optional_scope': 'nested existence and living guards', 'death_slots': 'detach before recount', 'bulk_recall': 'one final recount', 'deployment_snapshots': 'unchanged'}
