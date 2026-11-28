"""Read-only compatibility audit. Stores hashes, never copies third-party mod content."""
from pathlib import Path
import json
from localization_safety import catalog_keys, localization_hash, PAIR, parse_mod_language
from keeper_isolation import active_roots


def collect(root, game, documents):
    mod = root / 'yongle_dadian'
    hashes = set()
    sources = 0
    logical = set(parse_mod_language(mod, 'english'))
    own_hashes = {localization_hash(key): key for key in logical}
    examples = []
    for source, _ in active_roots(game, mod)[1:]:
        sources += 1
        for key in catalog_keys(source):
            value = localization_hash(key)
            hashes.add(value)
            if value in own_hashes:
                examples.append({'own': own_hashes[value], 'other': key, 'hash': value})
    log = documents / 'logs/error.log'
    verified = 0
    if log.exists():
        with log.open(encoding='utf8', errors='replace') as stream:
            for line in stream:
                for left, right, signed in PAIR.findall(line):
                    if left not in logical and right not in logical:
                        continue
                    value = int(signed) & 0xffffffff
                    assert localization_hash(left) == localization_hash(right) == value, ('Engine hash algorithm changed', left, right, signed)
                    hashes.add(value)
                    verified += 1
    path = root / 'localization_hash_reservations.json'
    old = json.loads(path.read_text(encoding='utf8')) if path.exists() else {'hashes': []}
    hashes.update(old['hashes'])
    output = {'schema': 1, 'algorithm': 'murmur3_x86_32_seed0',
              'description': 'Read-only compatibility hash reservations; no third-party scripts or text included.',
              'hashes': sorted(hashes)}
    path.write_text(json.dumps(output, separators=(',', ':')) + '\n', encoding='utf8')
    report = {'read_only_mod_sources': sources, 'reserved_hashes': len(hashes),
              'engine_vectors_verified': verified, 'current_conflicts': examples}
    (root / 'localization_compatibility_audit.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
    print(report)


if __name__ == '__main__':
    collect(Path(__file__).resolve().parent,
            Path('E:/Steam/steamapps/common/Crusader Kings III/game'),
            (Path.home() / 'Documents/Paradox Interactive/Crusader Kings III'))
