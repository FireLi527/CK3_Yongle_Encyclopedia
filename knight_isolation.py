"""Vanilla-only civil eligibility and common-list isolation for painted knights."""
from script_patch import PatchContext

import json
import re
from script_blocks import blocks, scalar_fields
from keeper_isolation import CIVILIAN_GATE, internal_gate


GUI_GUARD = "Not(Or(Character.HasTrait(GetTrait('yongle_painted_knight_trait')), Character.HasTrait(GetTrait('yongle_archive_keeper_trait'))))"
POSITION_GUARD = '''trigger_if = {
            limit = { exists = scope:employee }
            scope:employee = { ''' + CIVILIAN_GATE + ''' }
        }
        trigger_else = { ''' + CIVILIAN_GATE + ' }'


def immediate_visibility(body):
    """Use the common scalar scanner; nested overrides remain untouched."""
    return [(start,end,value) for name,start,end,value in scalar_fields(body)
            if name == 'visible' and (value in ('yes','no') or value.startswith('"'))]


def patch_local_visibility(text):
    edits = []
    for match in re.finditer(r'\bwidget_character_list_item(?:_finder)?\s*=\s*\{', text):
        entry = next(blocks(text[match.start():]), None)
        assert entry, match[0]
        _, _, opening, end = entry
        content_start = match.start() + opening + 1
        content = text[content_start:match.start() + end - 1]
        visibility = immediate_visibility(content)
        assert len(visibility) <= 1, 'Duplicate native list visibility'
        for start, stop, value in visibility:
            if value in ('no', '"no"'):
                continue
            if value in ('yes', '"yes"'):
                replacement = '"[' + GUI_GUARD + ']"'
            else:
                assert value.startswith('"[') and value.endswith(']"'), value
                replacement = '"[And(' + value[2:-2] + ', ' + GUI_GUARD + ')]"'
            edits.append((content_start + start, content_start + stop, replacement))
    for start, stop, replacement in sorted(edits, reverse=True):
        text = text[:start] + replacement + text[stop:]
    return text, len(edits)


def patch_definitions(text, fields, *, source='<definitions>'):
    count = 0
    for _, _, opening, end in reversed(list(blocks(text))):
        content = text[opening + 1:end - 1]
        text = text[:opening + 1] + PatchContext(source, 'knight_isolation.definitions').gate_fields(content, fields) + text[end - 1:]
        count += 1
    return text, count


def write_knight_isolation(write, root, mod, game, manifest, zh, en):
    mirrors = set(manifest['mirrors'])
    coverage = {}
    # These are documented candidate-character entry points. The position
    # visibility condition is distinct from availability of the position itself.
    categories = {
        'common/court_positions/types': {'valid_character': internal_gate(POSITION_GUARD), 'is_shown_character': internal_gate(POSITION_GUARD)},
        'common/council_positions': {'valid_character': internal_gate(CIVILIAN_GATE)},
        'common/pool_character_selectors': {'valid_character': internal_gate(CIVILIAN_GATE)},
        'common/schemes/agent_types': {'valid_agent_for_slot': internal_gate(CIVILIAN_GATE)},
    }
    for folder, fields in categories.items():
        count = 0
        for source in sorted((game / folder).rglob('*.txt')):
            relative = source.relative_to(game).as_posix()
            text = source.read_text(encoding='utf-8-sig')
            patched, entries = patch_definitions(text, fields, source=relative)
            if entries:
                write(relative, patched, True)
                mirrors.add(relative)
                count += entries
        coverage[folder] = count

    # The code-facing court eligibility rule is documented in the native
    # court-position info; ROOT is the potential position holder. It also guards
    # third-party positions which use the engine's ordinary appointment path.
    write('common/scripted_rules/yongle_civil_eligibility.txt', '''
is_eligible_for_court_positions = {
    ''' + internal_gate(CIVILIAN_GATE) + '\n}', True)

    # Preserve candidate/elector sets and scoring; only constrain their global
    # character limits. Never attach a character condition to a title root.
    elections = 0
    for source in sorted((game / 'common/succession_election').glob('*.txt')):
        text = source.read_text(encoding='utf-8-sig')
        changed = False
        for _, _, opening, end in reversed(list(blocks(text))):
            content = text[opening + 1:end - 1]
            for field, _, child_open, child_end in reversed(list(blocks(content))):
                if field in ('candidates', 'electors'):
                    child = content[child_open + 1:child_end - 1]
                    child = PatchContext(relative, 'knight_isolation.elections').gate_fields(child, {'limit': internal_gate(CIVILIAN_GATE)})
                    content = content[:child_open + 1] + child + content[child_end - 1:]
                    changed = True
                    elections += 1
            text = text[:opening + 1] + content + text[end - 1:]
        if changed:
            relative = source.relative_to(game).as_posix()
            write(relative, text, True)
            mirrors.add(relative)
    coverage['election_character_sets'] = elections

    # Common selection rows are used by finder, interaction target pickers,
    # guardians, agents, commanders and many succession lists. MilitaryView's
    # knight rows are separate native widgets and deliberately remain intact.
    path = 'gui/shared/lists.gui'
    text = (game / path).read_text(encoding='utf-8-sig')
    for kind in ('widget_character_list_item', 'widget_character_list_item_finder'):
        marker = 'type ' + kind + ' = widget {\n\t\tdatacontext = "[CharacterListItem.GetCharacter]"'
        assert text.count(marker) == 1, kind
        text = PatchContext(path, 'knight_isolation.patch').replace(text, marker, marker + '\n\t\tvisible = "[' + GUI_GUARD + ']"', expected=1)
    write(path, text, True)
    mirrors.add(path)
    visibility_overrides = 0
    for source in sorted((game / 'gui').rglob('*.gui')):
        relative = source.relative_to(game).as_posix()
        if relative == path:
            continue
        current = mod / relative
        text = (current if current.exists() else source).read_text(encoding='utf-8-sig')
        if 'widget_character_list_item' not in text:
            continue
        patched, count = patch_local_visibility(text)
        if count:
            write(relative, patched, True)
            mirrors.add(relative)
            visibility_overrides += count
    coverage['common_row_types'] = 2
    coverage['local_row_visibility_overrides'] = visibility_overrides

    # Preserve one public list for installer cleanup and source provenance.
    manifest['mirrors'] = sorted(mirrors)
    manifest['knight_isolation'] = coverage
    payload = json.dumps(manifest, ensure_ascii=False, indent=2)
    write('yongle_keeper_build.json', payload)
    (root / 'keeper-isolation-manifest.json').write_text(payload + '\n', encoding='utf8')
    zh['trait_yongle_painted_knight_trait_desc'] = '只作为骑士随军出画，不参与普通互动、任职或其他候选名单。归画时收回，不婚配、生育或继承头衔。'
    en['trait_yongle_painted_knight_trait_desc'] = 'A temporary knight, excluded from ordinary interactions, offices and other candidate lists. Returns with the host and cannot marry, have children or inherit titles.'


def check_knight_isolation(mod, game):
    from keeper_isolation import CHAR_GATE
    read = lambda path: (mod / path).read_text(encoding='utf-8-sig')
    body = lambda text, name: next(text[a + 1:e - 1] for key, _, a, e in blocks(text) if key == name)
    manifest = json.loads(read('yongle_keeper_build.json'))
    coverage = manifest['knight_isolation']
    participants = read('common/scripted_triggers/yongle_keeper_triggers.txt')
    for candidate in ('actor', 'recipient', 'secondary_actor', 'secondary_recipient'):
        assert f'limit = {{ exists = scope:{candidate} }}' in participants
        assert f'scope:{candidate} = {{ {CIVILIAN_GATE} }}' in participants
    rules = read('common/scripted_rules/zzzz_yongle_keeper_rules.txt')
    assert 'has_trait = yongle_painted_knight_trait' not in body(rules, 'can_be_knight')
    for rule in ('can_be_activity_guest', 'can_be_acclaimed_knight', 'is_diarch_valid', 'can_command_troops', 'allowed_to_be_granted_titles_by'):
        assert CIVILIAN_GATE in body(rules, rule)
    gates = read('common/scripted_triggers/zzzz_yongle_keeper_gates.txt')
    for rule in ('can_be_councillor_basics_trigger', 'court_position_employee_shown_trigger',
                 'can_be_employed_as_any_court_position_trigger', 'can_marry_trigger'):
        assert CIVILIAN_GATE in body(gates, rule)
    trader_trigger = 'gdp_can_be_trader_trigger'
    native_triggers = (game / 'common/scripted_triggers/gdp_merchant_triggers.txt').read_text(encoding='utf-8-sig')
    assert body(gates, trader_trigger) == '\n    ' + internal_gate(CIVILIAN_GATE) + '\n' + body(native_triggers, trader_trigger)
    native_rules = (game / 'common/scripted_rules/00_rules.txt').read_text(encoding='utf-8-sig')
    assert body(native_rules, 'can_be_trader').strip() == trader_trigger + ' = yes'
    # Health/combat assessment stays intact even though civil roles are blocked.
    assert CIVILIAN_GATE not in body(gates, 'is_physically_able')
    assert CHAR_GATE in body(gates, 'is_physically_able')
    shared = read('gui/shared/lists.gui')
    assert shared.count('visible = "[' + GUI_GUARD + ']"') == 2
    assert 'widget_character_list_item' not in (game / 'gui/window_knights.gui').read_text(encoding='utf-8-sig')
    assert not (mod / 'gui/window_knights.gui').exists()
    assert 'has_trait = yongle_painted_knight_trait' in read('common/scripted_rules/yongle_civil_eligibility.txt')
    # Reverse each inserted guard to verify all native position bodies,
    # effects, scores, traits and scopes were preserved byte for byte.
    for relative in manifest['mirrors']:
        if not relative.startswith(('common/court_positions/types/', 'common/council_positions/', 'common/pool_character_selectors/', 'common/schemes/agent_types/')):
            continue
        original = (game / relative).read_text(encoding='utf-8-sig')
        generated = read(relative)
        before = {key: original[a + 1:e - 1] for key, _, a, e in blocks(original)}
        after = {key: generated[a + 1:e - 1] for key, _, a, e in blocks(generated)}
        assert before.keys() == after.keys(), relative
        for name in before:
            old_fields = {key: before[name][a + 1:e - 1] for key, _, a, e in blocks(before[name])}
            new_fields = {key: after[name][a + 1:e - 1] for key, _, a, e in blocks(after[name])}
            if relative.startswith('common/court_positions/types/'):
                for field in ('valid_character', 'is_shown_character'):
                    assert internal_gate(POSITION_GUARD) in new_fields[field], (relative, name, field)
            elif relative.startswith('common/council_positions/'):
                assert internal_gate(CIVILIAN_GATE) in new_fields['valid_character'], (relative, name)
            guarded = {'valid_character', 'is_shown_character', 'valid_agent_for_slot'}
            for field, content in old_fields.items():
                if field in guarded:
                    assert content in new_fields[field], (relative, name, field)
                else:
                    assert content == new_fields[field], (relative, name, field)
    assert all(value > 0 for key, value in coverage.items() if key != 'local_row_visibility_overrides')
    return coverage
