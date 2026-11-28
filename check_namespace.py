"""Audit namespace references and the explicit pre-0.13 file mapping."""
from pathlib import Path
import json
import re

from release_manifest import digest, read_json


def rename(value):
    return (value.replace('ttidol', 'yongle').replace('ttworld', 'yongle_world')
            .replace('ttw_', 'yongle_world_').replace('TTIDOL', 'YONGLE')
            .replace('TTWORLD', 'YONGLE_WORLD').replace('Taotie', 'Yongle')
            .replace('yongle_is_idol', 'yongle_is_encyclopedia')
            .replace('yongle_display_idol', 'yongle_display_book'))


def check_namespace(root):
    from localization_safety import parse_mod_language
    from script_blocks import blocks
    mod = root / 'yongle_dadian'
    read = lambda p: p.read_text(encoding='utf-8-sig')
    retired = {row['path']: row['sha256'] for row in read_json(root / 'retired-assets.json')['files']}
    files = [p for p in mod.rglob('*') if p.is_file()]
    texts = {}
    for path in files:
        if path.suffix not in ('.txt', '.gui', '.yml', '.json', '.mod'):
            continue
        name = path.relative_to(mod).as_posix()
        if name in retired and digest(path) == retired[name]:
            continue  # The package excludes these verified leftovers.
        texts[name] = read(path)
    old_pattern = r'(?i)\b(?:ttidol\w*|ttworld\w*|ttw_\w*)'
    for name, text in texts.items():
        assert not re.search(old_pattern, name), name
        assert not re.search(old_pattern, text), name
    mapping = json.loads((root / 'namespace-path-map-0.13.0.json').read_text(encoding='utf8'))
    assert len(mapping.values()) == len(set(mapping.values()))
    for old, new in mapping.items():
        assert old not in texts, old
        if new in ('localization/english/yongle_l_english.yml',
                   'localization/simp_chinese/yongle_l_simp_chinese.yml'):
            assert new not in texts, new
        else:
            assert (new in texts) != (new in retired), (old, new)

    def definitions(folder):
        result = set()
        for name, text in texts.items():
            if not name.startswith(folder + '/') or not name.endswith('.txt'):
                continue
            for key, _, _, _ in blocks(text):
                if key.startswith('yongle'):
                    assert key not in result, (folder, key)
                    result.add(key)
        return result

    categories = {kind: definitions('common/' + folder) for kind, folder in {
        'effects': 'scripted_effects', 'triggers': 'scripted_triggers',
        'values': 'script_values', 'modifiers': 'modifiers',
        'traits': 'traits', 'custom': 'customizable_localization',
        'gui': 'scripted_guis', 'visuals': 'artifacts/visuals',
        'templates': 'artifacts/templates', 'troops': 'men_at_arms_types',
    }.items()}
    all_text = '\n'.join(texts.values())
    patterns = {
        'effects': r'\b(yongle\w+_effect)\s*=',
        'triggers': r'\b(yongle\w+_trigger)\s*=',
        'values': r"ScriptValue\(\s*'(yongle\w+)'",
        'modifiers': r"GetModifier\(\s*'(yongle\w+)'",
        'traits': r"GetTrait\(\s*'(yongle\w+)'",
        'custom': r"\.Custom\(\s*'(yongle\w+)'",
        'gui': r"GetScriptedGui\(\s*'(yongle\w+)'",
        'visuals': r'\bvisuals\s*=\s*(yongle\w+)',
        'templates': r'\btemplate\s*=\s*(yongle\w+)',
    }
    for kind, pattern in patterns.items():
        refs = set(re.findall(pattern, all_text))
        assert not refs - categories[kind], (kind, sorted(refs - categories[kind]))
    events = set()
    for name, text in texts.items():
        if name.startswith('events/'):
            for key, _, _, _ in blocks(text):
                if key.startswith('yongle'):
                    assert key not in events, key
                    events.add(key)
    event_refs = set(re.findall(r'\b(yongle\w*\.\d+)(?![\w.])', all_text))
    assert not event_refs - events, sorted(event_refs - events)
    for lang in ('simp_chinese', 'english'):
        loc = parse_mod_language(mod, lang)
        dollar_refs = set(re.findall(r'\$(yongle[\w.]+)\$', all_text))
        assert not dollar_refs - loc.keys(), (lang, sorted(dollar_refs - loc.keys()))
        for name, body in texts.items():
            if name.startswith('common/decisions/'):
                for key in re.findall(r'\b(?:desc|selection_tooltip|confirm_text|custom_tooltip)\s*=\s*(yongle[\w.]+)', body):
                    assert key in loc and loc[key], (lang, name, key)
    result = {k: len(v) for k, v in categories.items()}
    result.update(events=len(events), renamed_files=len(mapping), stale_identifiers=0)
    return result


if __name__ == '__main__':
    print(check_namespace(Path(__file__).resolve().parent))
