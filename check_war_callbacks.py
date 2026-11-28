"""Guard append-only integration without masking errors in native war resolution."""
from script_blocks import blocks, body as named



def check_war_callbacks(mod, game):
    assert not (mod / 'common/on_action/war_on_actions.txt').exists(), 'Do not vendor or patch native war resolution'
    hooks = (mod / 'common/on_action/yongle_world_on_actions.txt').read_text(encoding='utf-8-sig')
    assert 'on_war_started' not in hooks and 'yongle_world_record_rebel_start' not in hooks
    from war_callbacks import CALLBACKS, event_id
    for index, native, child, _ in CALLBACKS:
        body = named(hooks, native)
        assert [key for key, *_ in blocks(body)] == ['on_actions'], native
        assert named(body, 'on_actions').strip() == child
        handler = named(hooks, child)
        assert [key for key, *_ in blocks(handler)] == ['events'], child
        assert 'root.war' not in handler and 'effect =' not in handler and 'trigger =' not in handler
        assert named(handler, 'events').strip() == event_id(index)
        events = (mod / 'events/yongle_war_history_events.txt').read_text(encoding='utf-8-sig')
        event = named(events, event_id(index))
        from script_blocks import top_scalar
        assert top_scalar(event, 'scope') == 'none'
        assert top_scalar(event, 'hidden') == 'yes'
        effect = named(event, 'immediate')
        attacker = named(effect, 'scope:attacker')
        assert 'scope:attacker ?= {' in effect
        alive = named(attacker, 'if')
        assert 'is_alive = yes' in named(alive, 'limit')
        present = named(alive, 'if')
        assert named(present, 'limit').strip() == 'exists = scope:war'
        civil = named(present, 'if')
        assert named(named(civil, 'limit'), 'scope:war').strip() == 'using_civil_war_cb_trigger = yes'
        assert 'root.' not in effect
        assert 'add_character_flag = yongle_world_rebel_leader' in effect
        for forbidden in ('trigger_event', 'set_variable', 'save_scope_as', 'end_war', 'death', 'remove_list_variable'):
            assert forbidden not in effect, (child, forbidden)
    original = (game / 'common/character_interactions/00_war.txt').read_text(encoding='utf-8-sig')
    mirror = (mod / 'common/character_interactions/00_war.txt').read_text(encoding='utf-8-sig')
    for interaction in ('end_war_attacker_victory_interaction', 'end_war_attacker_defeat_interaction'):
        assert named(named(original, interaction), 'on_accept') == named(named(mirror, interaction), 'on_accept'), interaction
    from test_rebel_callbacks import exercise_callbacks
    cases = exercise_callbacks(hooks, named, events)
    return {'lifetime_cases': cases, 'native_war_effect_overrides': 0, 'append_only_hooks': 3, 'preserved_native_interaction_accepts': 2}
