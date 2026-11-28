"""Evaluate the small generated callback grammar against missing/dead scopes.

This is a regression model, not a CK3 interpreter or an engine playtest.
The root deliberately cannot be read: all decisions must use saved scopes.
"""
from itertools import product
import re
from script_blocks import blocks
from war_callbacks import CALLBACKS, event_id


def split(text):
    children = list(blocks(text))
    residual = text
    for _, start, _, end in reversed(children):
        residual = residual[:start] + ' ' * (end-start) + residual[end:]
    residual = re.sub(r'#[^\n]*', '', residual)
    return [(name, text[opening+1:end-1]) for name, _, opening, end in children], residual


def exercise_callbacks(hooks, named, events):
    cases = 0
    # Root lifetime varies independently from attacker and war lifetime.
    for index, native, child, victory in CALLBACKS:
        handler = named(hooks, child)
        assert [key for key, *_ in blocks(handler)] == ['events']
        event = named(events, event_id(index))
        from script_blocks import top_scalar
        assert top_scalar(event, 'scope') == 'none', 'The engine validates CB roots before script guards'
        effect = named(event, 'immediate')
        assert not re.search(r'\broot\b', re.sub(r'#[^\n]*', '', effect))
        for root_valid, attacker_valid, alive, keeper, war_valid, civil in product((False, True), repeat=6):
            flags = set()
            def condition(text):
                children, scalar = split(text)
                results = []
                for name, value in re.findall(r'([\w:]+)\s*=\s*([\w:]+)', scalar):
                    if name == 'is_alive':
                        assert attacker_valid
                        results.append(alive == (value == 'yes'))
                    elif name == 'yongle_is_archive_keeper_trigger':
                        assert attacker_valid
                        results.append(keeper == (value == 'yes'))
                    elif name == 'exists':
                        assert value == 'scope:war'
                        results.append(war_valid)
                    elif name == 'using_civil_war_cb_trigger':
                        assert war_valid, 'Invalid war must never be dereferenced'
                        results.append(civil == (value == 'yes'))
                    else:
                        raise AssertionError((name, value))
                for name, content in children:
                    if name == 'NOT': results.append(not condition(content))
                    elif name == 'scope:war':
                        assert war_valid, 'Read before existence guard'
                        results.append(condition(content))
                    else: raise AssertionError(name)
                return all(results)
            def run(text):
                children, scalar = split(text)
                for name, content in children:
                    if name == 'scope:attacker':
                        assert 'scope:attacker ?=' in text
                        if attacker_valid: run(content)
                    elif name == 'if':
                        if condition(named(content, 'limit')): run(content)
                    elif name == 'limit': continue
                    else: raise AssertionError(name)
                for flag in re.findall(r'add_character_flag\s*=\s*(\w+)', scalar):
                    assert attacker_valid and alive and not keeper and war_valid and civil
                    flags.add(flag)
            run(effect)
            expected = set()
            if attacker_valid and alive and not keeper and war_valid and civil:
                expected.add('yongle_world_rebel_leader')
                if victory: expected.add('yongle_world_successful_rebel')
            assert flags == expected, (child, root_valid, attacker_valid, alive, keeper, war_valid, civil)
            cases += 1
    return cases
