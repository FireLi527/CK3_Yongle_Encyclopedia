"""Fail a public build if a subscription-specific script leaks into the core."""
import json
import re
from pathlib import Path


def check_portable_release(mod, game):
    manifest = json.loads((mod / 'yongle_keeper_build.json').read_text(encoding='utf-8'))
    assert [Path(root).resolve() for root in manifest['source_roots']] == [game.resolve()]
    native = own = 0
    for relative in manifest['mirrors']:
        if 'yongle' in Path(relative).name:
            own += 1
        else:
            assert (game / relative).is_file(), ('Non-vanilla mirror in published core', relative)
            native += 1
    # Catch stale unlisted files too, rather than trusting only the manifest.
    for file in mod.rglob('*'):
        if not file.is_file() or file.suffix not in ('.txt', '.gui'):
            continue
        relative = file.relative_to(mod)
        assert 'yongle' in file.name or (game / relative).is_file(), ('Unexpected external script or GUI', relative)
    decisions = '\n'.join(p.read_text(encoding='utf-8-sig') for p in (mod / 'common/decisions').glob('*.txt'))
    assert len(re.findall(r'(?m)^yongle_auto_decision\s*=', decisions)) == 1
    assert not re.search(r'(?m)^yongle_prison\w*decision\s*=', decisions), 'Prisoner automation must use the shared decision'
    forbidden = re.compile(r'\b((?:mlci_|tcf_|dg_|bce_|tzm_)\w+(?:_trigger|_effect))\s*=')
    for file in mod.rglob('*.txt'):
        text = file.read_text(encoding='utf-8-sig')
        assert not forbidden.search(text), (file.relative_to(mod), forbidden.findall(text))
    # These were previously copied with their dependencies and localization
    # missing. They must be absent, not just hidden behind a failing trigger.
    for filename in ('mlci_new_interactions.txt', 'mlci_request_regiment_interaction.txt',
                     'dg_compact_interactions.txt', 'dg_interactions.txt', 'tcf_interactions.txt',
                     'zz_bce_interactions.txt', 'zzz_tianzi_artifact_interactions.txt'):
        assert not (mod / 'common/character_interactions' / filename).exists(), filename
    return {'source_roots': 1, 'external_mirrors': 0, 'native_mirrors': native, 'own_mirrors': own}
