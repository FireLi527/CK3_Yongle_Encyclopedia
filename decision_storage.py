"""Group regular encyclopedia decisions and hide debug decisions."""
from script_blocks import blocks, scalar_fields
from script_patch import PatchContext

GROUP = 'yongle_encyclopedia'
GROUP_FIELD = f'\n    decision_group_type = {GROUP}'
GROUP_PATH = 'common/decision_group_types/yongle_decision_groups.txt'
DEBUG = {'yongle_debug_erase_artifact_decision', 'yongle_world_debug_cleanup_decision',
         'yongle_reset_world_decision', 'yongle_reset_artifacts_decision'}
DEBUG_GATE = '\n        always = no\n'


def write_decision_storage(write, mod, zh, en):
    from localization_layout import LAYOUT
    originals, decisions = {}, {}
    for path in sorted((mod / 'common/decisions').glob('*.txt')):
        if path.name == 'yongle_decision_storage.txt':
            continue  # A previous build may still have the retired toggle file.
        relative = path.relative_to(mod).as_posix()
        text = path.read_text(encoding='utf-8-sig')
        edits = []
        for name, _, opening, end in blocks(text):
            if not name.startswith('yongle_'):
                continue
            body = text[opening + 1:end - 1]
            fields = [(child_open, child_end) for field, _, child_open, child_end in blocks(body)
                      if field == 'is_shown']
            assert len(fields) == 1, name
            label = zh.get(name, '')
            debug = name in DEBUG or '【DEBUG】' in label or '[DEBUG]' in label
            if debug:
                edits.append((opening + 1 + fields[0][0] + 1, DEBUG_GATE))
            else:
                assert all(field != 'decision_group_type' for field, *_ in scalar_fields(body)), (relative, name)
                edits.append((opening + 1, GROUP_FIELD))
            decisions[name] = debug
        if edits:
            originals[relative] = text
            for offset, gate in reversed(edits):
                text = text[:offset] + gate + text[offset:]
            write(relative, text, True)

    # Below the base game's standard Decisions group (10), above Courtier (1).
    write(GROUP_PATH, f'{GROUP} = {{\n    sort_order = 9\n}}\n', True)
    key = 'decision_group_type_' + GROUP
    zh[key], en[key] = '永乐大典', 'Yongle Encyclopedia'
    LAYOUT.insert(0, ('00｜决议分组', [('常规决议组标题', key)]))
    return originals, decisions


def check_decision_storage(mod, metadata):
    originals, decisions = metadata
    assert DEBUG <= decisions.keys()
    group_file = (mod / GROUP_PATH).read_text(encoding='utf-8-sig')
    [(name, _, opening, end)] = blocks(group_file)
    assert name == GROUP
    assert [(field, value) for field, _, _, value in scalar_fields(group_file[opening + 1:end - 1])] == [('sort_order', '9')]
    for relative, original in originals.items():
        changed = (mod / relative).read_text(encoding='utf-8-sig')
        # Existing decisions may change only in visibility and group membership.
        for name, *_ in blocks(original):
            if name in decisions:
                added = DEBUG_GATE if decisions[name] else GROUP_FIELD
                changed = PatchContext(relative, 'decision_storage.check_group').replace_in_block(
                    changed, name, added, '', expected=1)
        assert changed.strip() == original.strip(), relative
    seen = set()
    for path in (mod / 'common/decisions').glob('*.txt'):
        text = path.read_text(encoding='utf-8-sig')
        for name, _, opening, end in blocks(text):
            if name not in decisions:
                continue
            body = text[opening + 1:end - 1]
            shown = next(body[a + 1:b - 1] for field, _, a, b in blocks(body) if field == 'is_shown')
            fields = list(scalar_fields(body))
            groups = [value for field, _, _, value in fields if field == 'decision_group_type']
            assert 'yongle_decisions_collapsed' not in shown
            if decisions[name]:
                assert GROUP not in groups
                assert 'always = no' in shown
            else:
                assert groups == [GROUP], name
            seen.add(name)
    assert seen == set(decisions)
