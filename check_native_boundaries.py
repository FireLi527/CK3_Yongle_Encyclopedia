"""Check that the public release only crosses documented vanilla boundaries."""
import json
from keeper_isolation import (
    CHAR_GATE, CIVILIAN_GATE, INTERACTION_GATE, character_event_root, internal_gate,
)
from script_blocks import blocks, declaration_prefix, top_scalar
from script_sources import effective_files, release_roots


NATIVE_ACTION_HOOKS = {
    'on_death',
    'on_artifact_changed_owner',
    'on_war_won_attacker',
    'on_war_won_defender',
    'on_war_white_peace',
}
NATIVE_MIRROR_DIRECTORIES = (
    'common/men_at_arms_types/',
    'common/culture/innovations/',
    'common/character_interactions/',
    'common/council_positions/',
    'common/court_positions/',
    'common/pool_character_selectors/',
    'common/schemes/agent_types/',
    'common/succession_election/',
)
NATIVE_MIRROR_FILES = {
    'common/on_action/inventory_on_actions.txt',
    'gui/hud.gui',
    'gui/shared/lists.gui',
    'gui/shared/event_windows.gui',
    'gui/window_army_select_commander.gui',
    'gui/window_military.gui',
}


def read(path):
    return path.read_text(encoding='utf-8-sig')


def remove_root_guards(original, generated, fields, file, name, wrap_failure=False):
    """Undo only the allowed guards, then compare the full original body."""
    existing = {key for key, *_ in blocks(original)}
    edits = []
    for key, start, opening, end in blocks(generated):
        inner = generated[opening + 1:end - 1]
        if key in fields and key not in existing:
            assert inner == f' {fields[key]} ', (file, name, key)
            assert generated[end:end + 1] == '\n', (file, name, key)
            edits.append((start - 1, end + 1, ''))
        elif key in fields:
            prefix = '\n        ' + fields[key] + '\n'
            assert inner.startswith(prefix), (file, name, key)
            edits.append((opening + 1, opening + 1 + len(prefix), ''))
        elif key == 'on_trigger_fail' and wrap_failure:
            prefix = '\n if = { limit = { ' + CHAR_GATE + ' }\n'
            suffix = '\n }\n'
            assert inner.startswith(prefix) and inner.endswith(suffix), (file, name, key)
            edits.append((opening + 1, end - 1, inner[len(prefix):-len(suffix)]))
    for start, end, replacement in reversed(edits):
        generated = generated[:start] + replacement + generated[end:]
    assert generated == original, (file, name, 'Vanilla body changed outside approved guards')


def check_event_or_interaction(source, output, relative):
    original, generated = read(source).strip(), read(output).strip()
    before = list(blocks(original))
    after = list(blocks(generated))
    assert [row[0] for row in before] == [row[0] for row in after], (relative, 'Definitions changed')
    original_end = generated_end = 0
    is_event = relative.startswith('events/')
    for (name, start, opening, end), (_, _, opening_new, end_new) in zip(before, after):
        assert original[original_end:opening + 1] == generated[generated_end:opening_new + 1], (relative, name)
        old = original[opening + 1:end - 1]
        new = generated[opening_new + 1:end_new - 1]
        if is_event:
            guarded = character_event_root(name, old, declaration=declaration_prefix(original, start))
            fields = {'trigger': CHAR_GATE} if guarded else {}
        else:
            fields = dict.fromkeys(('is_valid', 'can_send'), INTERACTION_GATE)
            for key, *_ in blocks(old):
                if key == 'is_shown' or (key == 'can_be_picked' and top_scalar(old, 'target_type') is None):
                    fields[key] = INTERACTION_GATE
        remove_root_guards(old, new, fields, relative, name, wrap_failure=is_event and guarded)
        original_end, generated_end = end, end_new
    assert original[original_end:] == generated[generated_end:], (relative, 'File tail changed')
    return len(before)


def check_shared_rules(mod, game):
    folders = {
        'common/scripted_triggers': 'zzzz_yongle_keeper_gates.txt',
        'common/scripted_rules': 'zzzz_yongle_keeper_rules.txt',
    }
    total = 0
    for folder, filename in folders.items():
        generated = read(mod / folder / filename)
        definitions = list(blocks(generated))
        names = {name for name, *_ in definitions}
        assert len(names) == len(definitions), filename
        original = {}
        for source in sorted(effective_files(release_roots(game, mod), folder).values()):
            text = read(source)
            original.update((name, text[opening + 1:end - 1])
                            for name, _, opening, end in blocks(text) if name in names)
        for name, _, opening, end in definitions:
            gate = CHAR_GATE if name == 'can_be_knight' or name.startswith('is_physically_able') else CIVILIAN_GATE
            assert generated[opening + 1:end - 1] == '\n    ' + internal_gate(gate) + '\n' + original[name], name
        total += len(names)
    return total


def check_native_boundaries(mod, game):
    assert 'replace_path' not in read(mod / 'descriptor.mod'), 'The release must not replace any vanilla directory'
    manifest = json.loads(read(mod / 'yongle_keeper_build.json'))
    from military_recruitment import check_military_recruitment
    check_military_recruitment(mod, game, manifest['mirrors'])
    paths = set(manifest['mirrors']) | {'gui/window_military.gui'}
    native = {path for path in paths if (game / path).is_file()}
    for path in native:
        assert path in NATIVE_MIRROR_FILES or path.startswith(NATIVE_MIRROR_DIRECTORIES), path

    # A same-path override must be registered even if its filename uses our namespace.
    for output in mod.rglob('*'):
        if output.is_file():
            relative = output.relative_to(mod).as_posix()
            assert not (game / relative).is_file() or relative in native, relative

    interactions = 0
    for relative in sorted(native):
        if relative.startswith('common/character_interactions/'):
            interactions += check_event_or_interaction(game / relative, mod / relative, relative)

    hooks = 0
    for path in (mod / 'common/on_action').rglob('*.txt'):
        if path.relative_to(mod).as_posix() in native:
            continue
        script = read(path)
        for name, _, opening, end in blocks(script):
            if name.startswith('yongle_'):
                continue
            body = script[opening + 1:end - 1].strip()
            fields = list(blocks(body))
            assert name in NATIVE_ACTION_HOOKS and len(fields) == 1, (path, name)
            field, start, child_opening, child_end = fields[0]
            assert field == 'on_actions' and start == 0 and child_end == len(body), (path, name)
            targets = body[child_opening + 1:child_end - 1].split()
            assert targets and all(target.startswith('yongle_') for target in targets), (path, name)
            hooks += 1
    return {'vanilla_mirrors': len(native),
            'interaction_definitions': interactions,
            'shared_rules': check_shared_rules(mod, game), 'additive_hooks': hooks}
