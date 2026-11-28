"""Exclude the storage character from current interactions and common gates.

There is no engine-wide event/kill veto. This does not claim to intercept a
third-party script which directly targets the keeper without using these gates.
"""
from script_patch import PatchContext

import json
import re
from pathlib import Path
from script_blocks import blocks, top_scalar, declaration_prefix
from script_sources import release_roots, effective_files

KEEPER = 'yongle_is_archive_keeper_trigger'
CHAR_GATE = f'NOT = {{ {KEEPER} = yes }}'
CIVILIAN_GATE = CHAR_GATE + ' NOT = { has_trait = yongle_painted_knight_trait }'


def internal_gate(condition):
    # Trigger limits select a branch without listing their checks in tooltips.
    # For valid characters there is no branch to display.
    return 'trigger_if = { limit = { NAND = { ' + condition + ' } } always = no }'


PARTICIPANT_CHECK = 'yongle_no_archive_participants_trigger = yes'
INTERACTION_GATE = internal_gate(PARTICIPANT_CHECK)


def character_event_root(name, body, *, declaration=None):
    # _events.info: type defaults to character_event; root scope defaults to
    # character regardless of character/letter/court/activity window style.
    return declaration is None and '.' in name and top_scalar(body, 'scope') in (None, 'character')


def character_events(text, entries):
    return [
        (name, opening, end)
        for name, start, opening, end in entries
        if character_event_root(name, text[opening + 1:end - 1],
                                declaration=declaration_prefix(text, start))
    ]


def active_roots(game, mod):
    roots = [(game, [])]
    documents = Path.home() / 'Documents/Paradox Interactive/Crusader Kings III'
    load = json.loads((documents / 'dlc_load.json').read_text(encoding='utf-8-sig'))
    for name in load['enabled_mods']:
        descriptor = documents / name
        text = descriptor.read_text(encoding='utf-8-sig')
        match = re.search(r'(?m)^path\s*=\s*"([^"]+)"', text)
        if not match: continue
        root = Path(match[1])
        if not root.is_absolute(): root = documents / root
        if root.resolve() in (mod.resolve(), (documents / 'mod/yongle_dadian').resolve()): continue
        # The user may run this mod from its renamed local folder or its own
        # Workshop download. Never treat our previous output as an input mod.
        if (root / 'yongle_keeper_build.json').is_file() and (root / 'common/scripted_effects/yongle_effects.txt').is_file():
            continue
        assert root.is_dir(), root
        replace = re.findall(r'(?m)^replace_path\s*=\s*"([^"]+)"', text)
        roots.append((root, replace))
    return roots


def write_keeper_isolation(write, mod, game):
    root = mod.parent
    manifest_path = root / 'keeper-isolation-manifest.json'
    previous = json.loads(manifest_path.read_text(encoding='utf-8')) if manifest_path.exists() else {}
    own_interaction = 'common/character_interactions/zzzzzz_yongle_destroy_interaction.txt'
    # Remove only previously generated mirrors, inside this mod's build folder.
    for relative in previous.get('mirrors', []):
        if relative == own_interaction or relative.startswith('events/yongle'): continue
        target = mod / relative
        assert target.resolve().is_relative_to(mod.resolve()), target
        target.unlink(missing_ok=True)
    roots = release_roots(game, mod)
    mirrors = []
    interaction_count = 0
    files = effective_files(roots, 'common/character_interactions')
    files[Path(own_interaction).name] = mod / own_interaction
    for relative, source in files.items():
        text = source.read_text(encoding='utf-8-sig')
        for _, _, opening, end in reversed(list(blocks(text))):
            body = text[opening + 1:end - 1]
            fields = {
                'is_valid': INTERACTION_GATE,
                'can_send': INTERACTION_GATE,
            }
            # Missing is_shown keeps internal/script-only interactions hidden.
            if any(name == 'is_shown' for name, *_ in blocks(body)):
                fields['is_shown'] = INTERACTION_GATE
            # Picker roots may be wars or empty; inspect named participants only.
            # Do not invent a character picker. For typed targets this aliases
            # the artifact/title picker and causes a duplicate trigger section.
            if top_scalar(body, 'target_type') is None and any(name == 'can_be_picked' for name, *_ in blocks(body)):
                fields['can_be_picked'] = INTERACTION_GATE
            body = PatchContext(str(source), 'keeper_isolation.interactions').gate_fields(body, fields)
            text = text[:opening + 1] + body + text[end - 1:]
            interaction_count += 1
        target = 'common/character_interactions/' + relative
        write(target, text, True)
        mirrors.append(target)

    # Use native shared availability and suitability gates, not invented flags.
    selected_triggers = set('''basic_is_available_ai is_available_allow_travelling
        is_available is_available_travelling is_available_travelling_adult
        is_available_travelling_ai_adult is_physically_able is_physically_able_ai
        is_physically_able_adult is_physically_able_ai_adult is_available_ai
        is_available_child is_available_child_allow_travel is_available_ai_child
        is_available_healthy_child is_available_healthy_ai_child is_available_adult
        is_available_ai_adult is_available_healthy_adult is_available_healthy_ai_adult
        is_available_adult_or_is_commanding is_available_at_peace is_available_at_peace_adult
        is_available_at_peace_ai_adult is_available_at_peace_adult_lenient
        is_available_even_at_war_adult is_capable_adult is_capable_adult_ai
        basic_is_valid_for_yearly_events_trigger is_valid_for_narrow_yearly_events
        is_valid_for_narrow_yearly_events_adult should_in_default_location_trigger
        can_marry_common_trigger can_marry_trigger could_marry_character_trigger
        can_take_as_concubine_character_trigger can_marry_character_trigger
        can_become_concubine_of_character_trigger can_become_concubine_of_character_valid_trigger
        can_be_offered_as_concubine_to_character_trigger'''.split())
    selected_triggers.update((
        'can_be_councillor_basics_trigger',
        'court_position_employee_shown_trigger',
        'is_diarch_valid_trigger',
        'is_diarch_able_trigger',
        'can_be_employed_as_any_court_position_trigger',
        'gdp_can_be_trader_trigger',  # Shared by the engine's can_be_trader rule and yearly recruitment.
    ))
    selected_rules = set('''can_command_troops can_command_troops_now can_be_knight
        can_be_activity_guest is_diarch_valid is_diarch_able can_be_acclaimed_knight
        is_character_allowed_to_be_player
        allowed_to_be_granted_titles_by'''.split())
    counts = {}
    for category, selected, filename in (
        ('common/scripted_triggers', selected_triggers, 'zzzz_yongle_keeper_gates.txt'),
        ('common/scripted_rules', selected_rules, 'zzzz_yongle_keeper_rules.txt'),
    ):
        definitions = {}
        for _, file in sorted(effective_files(roots, category).items()):
            text = file.read_text(encoding='utf-8-sig')
            for name, start, opening, end in blocks(text):
                if name in selected:
                    # Military participation and bodily health must remain
                    # available. Ordinary social/office selection rejects avatars.
                    gate = CHAR_GATE if name == 'can_be_knight' or name.startswith('is_physically_able') else CIVILIAN_GATE
                    definitions[name] = text[start:opening + 1] + '\n    ' + internal_gate(gate) + '\n' + text[opening + 1:end]
        assert selected <= definitions.keys(), sorted(selected - definitions.keys())
        write(category + '/' + filename, '\n\n'.join(definitions.values()), True)
        counts[category] = len(definitions)

    write('common/scripted_triggers/yongle_keeper_triggers.txt', f'''
{KEEPER} = {{
    trigger_if = {{
        limit = {{ exists = this }}
        OR = {{
            has_trait = yongle_archive_keeper_trait
            has_character_flag = yongle_archive_keeper
        }}
    }}
    trigger_else = {{ always = no }}
}}
yongle_no_archive_participants_trigger = {{
    trigger_if = {{
        limit = {{ exists = scope:actor }}
        scope:actor = {{ {CIVILIAN_GATE} }}
    }}
    trigger_if = {{
        limit = {{ exists = scope:recipient }}
        scope:recipient = {{ {CIVILIAN_GATE} }}
    }}
    trigger_if = {{
        limit = {{ exists = scope:secondary_actor }}
        scope:secondary_actor = {{ {CIVILIAN_GATE} }}
    }}
    trigger_if = {{
        limit = {{ exists = scope:secondary_recipient }}
        scope:secondary_recipient = {{ {CIVILIAN_GATE} }}
    }}
}}
''', True)
    # Explicitly exclude storage even if an external script removes incapable.
    path = 'common/scripted_triggers/yongle_research_triggers.txt'
    text = PatchContext(path, 'keeper_isolation.patch').replace((mod / path).read_text(encoding='utf-8-sig'), 'yongle_scholar_qualified_trigger = {', 'yongle_scholar_qualified_trigger = {\n    ' + CHAR_GATE, expected=1)
    write(path, text, True)
    path = 'common/scripted_effects/yongle_auto_effects.txt'
    text = PatchContext(path, 'keeper_isolation.patch').replace((mod / path).read_text(encoding='utf-8-sig'), 'limit = { is_alive = yes is_adult = yes is_imprisoned = no NOT = { has_trait = incapable } }', 'limit = { ' + CHAR_GATE + ' is_alive = yes is_adult = yes is_imprisoned = no NOT = { has_trait = incapable } }', expected=1)
    write(path, text, True)
    # Only gate our own events. Original event scripts load directly from CK3.
    event_count = 0
    for file in sorted((mod / 'events').glob('yongle*.txt')):
        text = file.read_text(encoding='utf-8-sig')
        roots_to_guard = character_events(text, blocks(text))
        for _, opening, end in reversed(roots_to_guard):
            body = text[opening + 1:end - 1]
            for child, _, a, b in reversed(list(blocks(body))):
                if child == 'on_trigger_fail':
                    body = body[:a + 1] + '\n if = { limit = { ' + CHAR_GATE + ' }\n' + body[a + 1:b - 1] + '\n }\n' + body[b - 1:]
            body = PatchContext(str(file), 'keeper_isolation.events').gate_fields(body, {'trigger': CHAR_GATE})
            text = text[:opening + 1] + body + text[end - 1:]
            event_count += 1
        if roots_to_guard:
            target = 'events/' + file.name
            write(target, text, True)
            mirrors.append(target)
    from archive_privacy import write_archive_privacy
    mirrors.extend(write_archive_privacy(write, mod, roots))
    from military_studies import write_study_planning_cleanup
    mirrors.append(write_study_planning_cleanup(write, game))
    from military_study_references import REFERENCE_LINK_GUI, render_reference_link_gui
    write(REFERENCE_LINK_GUI, render_reference_link_gui(game), True)
    mirrors.append(REFERENCE_LINK_GUI)
    from military_recruitment import write_military_recruitment
    mirrors.extend(write_military_recruitment(write, game))
    result = {'mirrors': mirrors, 'interactions': interaction_count, **counts,
              'character_events': event_count,
              'source_roots': [str(p) for p, _ in roots]}
    manifest_path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    write('yongle_keeper_build.json', json.dumps(result, ensure_ascii=False, indent=2))
    return result


def check_keeper_isolation(mod):
    manifest = json.loads((mod / 'yongle_keeper_build.json').read_text(encoding='utf-8'))
    count = 0
    for relative in manifest['mirrors']:
        if not relative.startswith('common/character_interactions/'): continue
        text = (mod / relative).read_text(encoding='utf-8-sig')
        for _, _, opening, end in blocks(text):
            fields = {name: text[a + opening + 1:b + opening + 1]
                      for name, _, a, b in blocks(text[opening + 1:end - 1])}
            for key in ('is_valid', 'can_send'):
                assert INTERACTION_GATE in fields[key], (relative, key)
            if 'is_shown' in fields:
                assert INTERACTION_GATE in fields['is_shown'], relative
            if 'can_be_picked' in fields and top_scalar(text[opening + 1:end - 1], 'target_type') is None:
                assert INTERACTION_GATE in fields['can_be_picked'], relative
                assert CHAR_GATE not in fields['can_be_picked'], relative
            body = text[opening + 1:end - 1]
            assert body.count(INTERACTION_GATE) == body.count(PARTICIPANT_CHECK), relative
            count += 1
    # Missing secondary participants must pass; reject only existing keepers.
    participant_rules = (mod / 'common/scripted_triggers/yongle_keeper_triggers.txt').read_text(encoding='utf-8-sig')
    for participant in ('actor', 'recipient', 'secondary_actor', 'secondary_recipient'):
        assert f'limit = {{ exists = scope:{participant} }}' in participant_rules
        assert f'scope:{participant} ?=' not in participant_rules
    assert count == manifest['interactions'] and count > 0
    event_count = 0
    for relative in manifest['mirrors']:
        if not relative.startswith('events/'): continue
        text = (mod / relative).read_text(encoding='utf-8-sig')
        for name, start, opening, end in blocks(text):
            body = text[opening + 1:end - 1]
            if character_event_root(name, body, declaration=declaration_prefix(text, start)):
                fields = {key: body[a:b] for key, _, a, b in blocks(body)}
                assert CHAR_GATE in fields['trigger'], (relative, name)
                if 'on_trigger_fail' in fields:
                    assert 'if = { limit = { ' + CHAR_GATE in fields['on_trigger_fail']
                event_count += 1
    assert event_count == manifest['character_events']
    gates = (mod / 'common/scripted_triggers/zzzz_yongle_keeper_gates.txt').read_text(encoding='utf-8-sig')
    guards = (internal_gate(CHAR_GATE), internal_gate(CIVILIAN_GATE))
    assert all(any(guard in gates[a:b] for guard in guards) for _, _, a, b in blocks(gates))
    rules = (mod / 'common/scripted_rules/zzzz_yongle_keeper_rules.txt').read_text(encoding='utf-8-sig')
    assert all(any(guard in rules[a:b] for guard in guards) for _, _, a, b in blocks(rules))
    own = (mod / 'common/scripted_triggers/yongle_research_triggers.txt').read_text(encoding='utf-8-sig')
    assert 'yongle_scholar_qualified_trigger = {\n    ' + CHAR_GATE in own
    # Parser regression: quoted/commented braces must not create extra blocks.
    sample = 'test = { name = "{quoted}" # }\n is_shown = { always = yes } }'
    top = list(blocks(sample))
    assert len(top) == 1 and top[0][0] == 'test'
    optional = list(blocks('scope:attacker ?= { if = { limit = { is_alive = yes } } }'))
    assert len(optional) == 1 and optional[0][0] == 'scope:attacker'
    assert optional[0][3] == len('scope:attacker ?= { if = { limit = { is_alive = yes } } }')
    patched = PatchContext('sample', 'parser regression').gate_fields(sample[top[0][2] + 1:top[0][3] - 1], {'is_shown': INTERACTION_GATE})
    assert 'name = "{quoted}"' in patched and 'always = yes' in patched
    assert patched.count(INTERACTION_GATE) == 1
    assert character_event_root('sample.1', 'immediate = { send_interface_message = { type = event_generic_good_text } }')
    assert not character_event_root('sample.2', 'scope = artifact\ntype = character_event\nimmediate = { }')
