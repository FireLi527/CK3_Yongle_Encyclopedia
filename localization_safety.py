"""Stable localization-only collision repair. Never rename gameplay identifiers."""
from pathlib import Path
import json
import re
from script_blocks import blocks, top_scalar

MASK = 0xffffffff
KEY_LINE = re.compile(r'^\s*([A-Za-z0-9_.-]+):[0-9]*\s+"', re.M)
PAIR = re.compile(r"Localization key hash collision\. Key '([^']+)' and '([^']+)' have the same hash: (-?\d+)")


def rot32(value, bits):
    return ((value << bits) | (value >> (32 - bits))) & MASK


def localization_hash(key):
    """MurmurHash3 x86-32, seed 0; checked against both engine log vectors."""
    data = key.encode('utf8')
    value = 0
    stop = len(data) // 4 * 4
    for offset in range(0, stop, 4):
        chunk = int.from_bytes(data[offset:offset + 4], 'little')
        chunk = rot32(chunk * 0xcc9e2d51 & MASK, 15) * 0x1b873593 & MASK
        value = rot32(value ^ chunk, 13)
        value = (value * 5 + 0xe6546b64) & MASK
    if stop < len(data):
        chunk = int.from_bytes(data[stop:], 'little')
        value ^= rot32(chunk * 0xcc9e2d51 & MASK, 15) * 0x1b873593 & MASK
    value ^= len(data)
    value ^= value >> 16
    value = value * 0x85ebca6b & MASK
    value ^= value >> 13
    value = value * 0xc2b2ae35 & MASK
    return (value ^ (value >> 16)) & MASK


def load_user_overrides(path, registry_path):
    values = json.loads(path.read_text(encoding='utf8'))
    registry = json.loads(registry_path.read_text(encoding='utf8')) if registry_path.exists() else {}
    return canonical_overrides(values, registry)


def canonical_overrides(values, registry):
    reverse = {physical: logical for logical, physical in registry.items()}
    assert len(reverse) == len(registry), 'Non-bijective key registry'
    pattern = re.compile(r'(?<![\w.])(' + '|'.join(re.escape(k) for k in sorted(reverse, key=len, reverse=True)) + r')(?![\w.])') if reverse else None
    result = {}
    for key, value in values.items():
        canonical = reverse.get(key, key)
        assert canonical not in result, ('Duplicate logical/physical override aliases', canonical)
        result[canonical] = pattern.sub(lambda match: reverse[match[0]], value) if pattern else value
    return result


def catalog_keys(root):
    """Only localization identifiers are read; no scripts, text bodies or assets copied."""
    keys = set()
    for file in sorted((root / 'localization').rglob('*.yml')):
        if not any(code in file.name for code in ('_l_english', '_l_simp_chinese')):
            continue
        keys.update(KEY_LINE.findall(file.read_text(encoding='utf-8-sig')))
    return keys


def parse_language(file):
    pairs = re.findall(r'^\s+([\w.-]+):\d+ "(.*)"$', file.read_text(encoding='utf-8-sig'), re.M)
    result = dict(pairs)
    assert len(result) == len(pairs), ('Duplicate localization definition', file)
    return result


def parse_mod_language(mod, language):
    directory = mod / 'localization' / language
    files = sorted(directory.glob(f'yongle_*_l_{language}.yml'))
    legacy = directory / f'yongle_l_{language}.yml'
    if legacy.is_file():
        files.append(legacy)
    if not files:
        raise FileNotFoundError(f'No Yongle localization files for {language}: {directory}')
    result = {}
    for file in files:
        entries = parse_language(file)
        if duplicate := result.keys() & entries.keys():
            raise ValueError(f'{file}: duplicate localization across files: {sorted(duplicate)}')
        result.update(entries)
    return result


ACTIVITY_UI_SUFFIXES = (
    '', '_desc', '_selection_tooltip', '_host_desc', '_guest_desc', '_province_desc',
    '_conclusion_desc', '_host_an_a', '_destination_selection', '_predicted_cost', '_guest_help_text',
)


def implicit_activity_keys(mod):
    keys = set()
    for source in (mod / 'common/activities/activity_types').glob('yongle_*.txt'):
        for activity, *_ in blocks(source.read_text(encoding='utf-8-sig')):
            keys.add(f'TRAVEL_NAME_FOR_{activity}')
            keys.update(activity + suffix for suffix in ACTIVITY_UI_SUFFIXES)
    return keys


def protected_identifiers(mod):
    """Fail, rather than rename, when a key is also a gameplay/implicit identifier."""
    protected = implicit_activity_keys(mod)
    for file in mod.rglob('*.txt'):
        text = file.read_text(encoding='utf-8-sig')
        for key, *_ in blocks(text):
            protected.update((key, key + '_desc', key + '_name', 'trait_' + key, 'trait_' + key + '_desc'))
        protected.update(re.findall(r'\b(?:var|dead_var|scope):([\w.]+)', text))
        protected.update(re.findall(r'\b(?:has_variable|remove_variable|clear_saved_scope|save_scope_as|add_character_flag|has_character_flag|remove_character_flag|modifier|trait|template|visuals)\s*=\s*([\w.]+)', text))
        for body in re.findall(r'\b(?:set_variable|change_variable|set_dead_character_variable|save_scope_value_as|add_to_variable_list)\s*=\s*\{([^{}]*)\}', text):
            protected.update(re.findall(r'\bname\s*=\s*([\w.]+)', body))
        protected.update(re.findall(r"(?:GetModifier|GetTrait|ScriptValue|Custom)\(\s*'([^']+)'", text))
        def collect_variable_names(body):
            for command, _, opening, end in blocks(body):
                nested = body[opening + 1:end - 1]
                if command in ('set_variable', 'change_variable', 'set_dead_character_variable', 'save_scope_value_as', 'add_to_variable_list'):
                    name = top_scalar(nested, 'name')
                    if name:
                        protected.add(name)
                collect_variable_names(nested)
        collect_variable_names(text)
    return protected


def display_template_identifiers(mod):
    # These templates are static renderers, not modifiers ever applied to a save.
    path = mod / 'common/modifiers/yongle_world_notification_modifiers.txt'
    names = {key for key, *_ in blocks(path.read_text(encoding='utf-8-sig'))}
    for file in mod.rglob('*'):
        if file == path or file.suffix not in ('.txt', '.gui', '.yml'):
            continue
        text = file.read_text(encoding='utf-8-sig')
        # The only permitted use outside the template definition is rendering.
        text = re.sub(r"GetModifier\(\s*'[^']+'\s*\)", '', text)
        if file.suffix == '.yml':
            text = re.sub(r'^\s*[\w.-]+:\d+ ', '', text, flags=re.M)
        tokens = set(re.findall(r'[A-Za-z_][\w.]*', text))
        assert not names & tokens, ('Display template used as gameplay state', file, sorted(names & tokens))
    return names


def check_explicit_references(mod, keys):
    refs = set()
    for file in mod.rglob('*'):
        if file.suffix not in ('.txt', '.gui', '.yml'):
            continue
        text = file.read_text(encoding='utf-8-sig')
        refs.update(re.findall(r'\$(yongle[\w.-]+)(?:\|[^$]*)?\$', text))
        refs.update(re.findall(r'\b(?:localization_key|title|desc|selection_tooltip|confirm_text|custom_tooltip|text)\s*=\s*(yongle[\w.-]+)', text))
        refs.update(re.findall(r"Localize\(\s*'(yongle[\w.-]+)'", text))
    assert not refs - keys, ('Missing explicit localization references', sorted(refs - keys))


def has_explicit_reference(mod, key):
    escaped = re.escape(key)
    patterns = (
        r"\$(?:" + escaped + r")(?:\|[^$]*)?\$",
        r"\b(?:localization_key|title|desc|description|selection_tooltip|confirm_text|custom_tooltip|text|name)\s*=\s*" + escaped + r"(?![\w.])",
        r"Localize\(\s*'" + escaped + "'",
    )
    for file in mod.rglob('*'):
        if file.suffix in ('.txt', '.gui', '.yml'):
            text = file.read_text(encoding='utf-8-sig')
            if any(re.search(pattern, text) for pattern in patterns):
                return True
    return False


def apply_localization_safety(root, mod, game):
    languages = {lang: parse_mod_language(mod, lang)
                 for lang in ('english', 'simp_chinese')}
    logical = set(languages['english'])
    assert logical == set(languages['simp_chinese']), 'Language key sets differ'
    for lang, entries in languages.items():
        missing = {key for key in implicit_activity_keys(mod) if not entries.get(key)}
        assert not missing, ('Missing activity UI localization', lang, sorted(missing))
    check_explicit_references(mod, logical)
    registry_path = root / 'localization_key_map.json'
    registry = json.loads(registry_path.read_text(encoding='utf8')) if registry_path.exists() else {}
    assert set(registry) <= logical, ('Retired mapping needs explicit review', sorted(set(registry) - logical))
    assert len(set(registry.values())) == len(registry), 'Non-bijective key registry'
    reserved_path = root / 'localization_hash_reservations.json'
    reservations = json.loads(reserved_path.read_text(encoding='utf8')) if reserved_path.exists() else {'hashes': []}
    reserved = set(reservations['hashes'])
    native = catalog_keys(game)
    reserved.update(localization_hash(key) for key in native)
    display_only = display_template_identifiers(mod)
    protected = protected_identifiers(mod) - display_only
    used = {}
    # Published assignments are immutable. New conflicts must not silently remap them.
    for key, physical in sorted(registry.items()):
        assert key not in protected, ('Gameplay identifier cannot be localized-remapped', key)
        value = localization_hash(physical)
        assert value not in reserved and value not in used, ('Published mapping now conflicts; review required', key, physical)
        used[value] = key
    # Reserve implicit/gameplay names first. Renaming these could affect saves.
    for key in sorted(logical - registry.keys(), key=lambda k: (k not in protected, k)):
        physical = key
        value = localization_hash(physical)
        if value in reserved or value in used:
            assert key not in protected, ('Implicit localization collision; cannot rename a gameplay identifier', key)
            assert key in display_only or has_explicit_reference(mod, key), ('Collision has no explicit reference; implicit or dynamic use needs review', key)
            sequence = 1
            while value in reserved or value in used or physical in logical:
                physical = key + '_loc' + str(sequence)
                sequence += 1
                value = localization_hash(physical)
            registry[key] = physical
        used[value] = key
    if registry:
        pattern = re.compile(r'(?<![\w.])(' + '|'.join(re.escape(k) for k in sorted(registry, key=len, reverse=True)) + r')(?![\w.])')
        for file in sorted(mod.rglob('*')):
            if file.suffix not in ('.txt', '.gui', '.yml'):
                continue
            text = file.read_text(encoding='utf-8-sig')
            updated = pattern.sub(lambda match: registry[match[0]], text)
            if updated != text:
                file.write_text(updated, encoding='utf-8-sig' if file.read_bytes().startswith(b'\xef\xbb\xbf') else 'utf8')
    for lang, before in languages.items():
        after = parse_mod_language(mod, lang)
        expected = {registry.get(key, key): value for key, value in before.items()}
        # Substitutions inside localization values must use the same mapping.
        if registry:
            expected = {k: pattern.sub(lambda match: registry[match[0]], value) for k, value in expected.items()}
        assert after == expected, ('Localization mapping lost text', lang)
    final_keys = {registry.get(key, key) for key in logical}
    check_explicit_references(mod, final_keys)
    registry_path.write_text(json.dumps(registry, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
    report = {'schema': 1, 'algorithm': 'murmur3_x86_32_seed0', 'key_map': registry,
              'checked_keys': len(logical), 'native_keys': len(native),
              'reserved_compatibility_hashes': len(reservations['hashes']),
              'persistent_identifier_renames': 0,
              'display_template_renames': len(display_only & registry.keys())}
    (mod / 'yongle_localization_build.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
    return report
