"""Load language overrides from the editor-facing text directory."""

import json

from localization_layout import LOCALIZATION_GROUPS
from localization_safety import canonical_overrides


def apply_text_overrides(root, zh, en):
    registry = json.loads((root / 'localization_key_map.json').read_text(encoding='utf-8'))
    overrides = {'zh': {}, 'en': {}}
    for group in LOCALIZATION_GROUPS:
        source = root / 'texts' / 'overrides' / f'{group}.json'
        values = json.loads(source.read_text(encoding='utf-8-sig'))
        if not isinstance(values, dict) or values.keys() != overrides.keys():
            raise ValueError(f'{source.name}: expected zh and en dictionaries')
        for language, entries in values.items():
            if not isinstance(entries, dict) or not all(isinstance(text, str) for text in entries.values()):
                raise ValueError(f'{source.name}: {language} entries must be key/text pairs')
            entries = canonical_overrides(entries, registry)
            target = overrides[language]
            if duplicate := target.keys() & entries.keys():
                raise ValueError(f'{source.name}: duplicate {language} overrides: {sorted(duplicate)}')
            target.update(entries)
    zh.update(overrides['zh'])
    en.update(overrides['en'])
