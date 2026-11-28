"""Explicit, hash-checked release inventories; no game or profile side effects."""
from pathlib import Path, PurePosixPath, PureWindowsPath
import hashlib
import json
import re
import zipfile
from release_metadata import load_release_metadata, render_descriptor

MANIFEST = 'release-manifest.json'
STATE = 'yongle_installation.json'


def relative(name):
    if not isinstance(name, str) or not name or '\\' in name:
        raise ValueError(f'Invalid relative path: {name!r}')
    posix, windows = PurePosixPath(name), PureWindowsPath(name)
    if posix.is_absolute() or windows.drive or windows.root or any(not x or x in ('.', '..') or ':' in x or x.endswith((' ', '.')) or re.fullmatch(r'(?i)(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\..*)?', x) for x in name.split('/')):
        raise ValueError(f'Unsafe relative path: {name!r}')
    return name


def within(root, name):
    relative(name)
    root = Path(root).absolute()
    target = root / name
    for path in (root, *root.parents, target, *target.parents):
        if path.is_symlink() or (hasattr(path, 'is_junction') and path.is_junction()):
            raise ValueError(f'Linked path is not supported: {path}')
    if not target.resolve().is_relative_to(root.resolve()):
        raise ValueError(f'Path escaped root: {target}')
    return target


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest() if Path(path).is_file() else None


def record(root, name):
    path = within(root, name)
    if not path.is_file():
        raise ValueError(f'Missing release file: {path}')
    return {'path': name, 'sha256': digest(path), 'size': path.stat().st_size}


def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf8'))


def write_json(path, value):
    Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf8')


def legacy_operator(path):
    return bool(re.fullmatch(r'(?:install|finalize|audit)_(?:.*_)?0_\d+_\d+\.py', path.name))


def project_names(root, version):
    # Active tools are discovered by name, not a per-release installer file list.
    names = {p.name for p in root.glob('*.py') if not legacy_operator(p)}
    names.update(('AGENTS.md', 'README.md', 'script-tools.md', 'release-tools.md',
                  'release-metadata.json', 'retired-assets.json', 'formatting-replacements.json',
                  'localization_key_map.json', 'localization_hash_reservations.json',
                  'localization_compatibility_audit.json', 'keeper-isolation-manifest.json',
                  'namespace-path-map-0.13.0.json',
                  'yongle_dadian.mod', 'world-rules.json', '画中世界-表格与流程.md',
                  '画中世界-全部新增文本.md', f'text-changes-{version}.md'))
    from localization_layout import LOCALIZATION_GROUPS
    names.update(('texts/README.md', 'texts/military-encounters.json'))
    names.update(f'texts/overrides/{group}.json' for group in LOCALIZATION_GROUPS)
    names.update(p.relative_to(root).as_posix() for p in (root / 'assets').rglob('*') if p.is_file())
    return sorted(names)


def native_index(manifest):
    """Validate and index a provenance section without requiring a game install."""
    rows = manifest.get('native_inputs')
    if not isinstance(rows, list) or not rows:
        raise ValueError('Manifest is missing recorded native inputs')
    indexed = {}
    normalized = set()
    for row in rows:
        if not isinstance(row, dict) or set(row) != {'path', 'sha256', 'size', 'stages'}:
            raise ValueError(f'Invalid native input record: {row!r}')
        name = relative(row['path'])
        digest_value, size, stages = row['sha256'], row['size'], row['stages']
        if (not isinstance(digest_value, str) or not re.fullmatch(r'[0-9a-f]{64}', digest_value)
                or type(size) is not int or size < 0
                or not isinstance(stages, list) or not stages
                or not all(isinstance(stage, str) and stage for stage in stages)
                or stages != sorted(set(stages))):
            raise ValueError(f'Invalid native fingerprint or stage list: {name}')
        if name.casefold() in normalized:
            raise ValueError(f'Duplicate native input path: {name}')
        normalized.add(name.casefold())
        indexed[name] = row
    return indexed


def compare_native_inputs(before, after):
    old, new = native_index(before), native_index(after)
    return {
        'added': [new[path] for path in sorted(new.keys() - old.keys())],
        'removed': [old[path] for path in sorted(old.keys() - new.keys())],
        'changed': [
            {'before': old[path], 'after': new[path]}
            for path in sorted(old.keys() & new.keys())
            if old[path]['sha256'] != new[path]['sha256']
        ],
    }


def package_release(root, metadata, produced, *, native_inputs=None):
    root = Path(root)
    mod = root / 'yongle_dadian'
    produced = set(produced)
    retired = {x['path']: x for x in read_json(root / 'retired-assets.json')['files']}
    actual = {p.relative_to(mod).as_posix() for p in mod.rglob('*') if p.is_file()}
    extras = actual - produced - {STATE}
    for name in extras:
        if name not in retired or digest(within(mod, name)) != retired[name]['sha256']:
            raise ValueError(f'Unowned build output: {name}')
    runtime = [record(mod, n) for n in sorted(produced)]
    documents = ['yongle_dadian.mod', 'README.md', 'release-tools.md', '画中世界-表格与流程.md',
                 '画中世界-全部新增文本.md', 'world-rules.json', f'text-changes-{metadata["version"]}.md']
    manifest = {'schema': 1, 'metadata': metadata, 'runtime': runtime,
                'documents': [record(root, n) for n in documents],
                'project': [record(root, n) for n in project_names(root, metadata['version'])]}
    if native_inputs is not None:
        manifest['native_inputs'] = native_inputs
        native_index(manifest)
    write_json(root / MANIFEST, manifest)
    bundle = root / f'yongle_encyclopedia-{metadata["version"]}.zip'
    with zipfile.ZipFile(bundle, 'w', zipfile.ZIP_DEFLATED) as archive:
        for row in runtime:
            archive.write(within(mod, row['path']), 'yongle_dadian/' + row['path'])
        for row in manifest['documents']:
            archive.write(within(root, row['path']), row['path'])
        archive.write(root / MANIFEST, MANIFEST)
    verify_release(root)
    return manifest


def verify_release(root):
    root = Path(root)
    manifest = read_json(root / MANIFEST)
    if manifest['schema'] != 1 or manifest['metadata'] != load_release_metadata(root):
        raise ValueError('Release metadata differs from manifest')
    metadata = manifest['metadata']
    if 'native_inputs' in manifest:
        native_index(manifest)
    if set(project_names(root, metadata['version'])) != {row['path'] for row in manifest['project']}:
        raise ValueError('Active source inventory changed; rebuild release manifest')
    expected = {MANIFEST: (root / MANIFEST).read_bytes()}
    for group, base, prefix in (('runtime', root / 'yongle_dadian', 'yongle_dadian/'),
                                ('documents', root, ''), ('project', root, None)):
        seen = set()
        for row in manifest[group]:
            name = relative(row['path'])
            if name.casefold() in seen:
                raise ValueError(f'Duplicate manifest path: {name}')
            seen.add(name.casefold())
            if record(base, name) != row:
                raise ValueError(f'Release file changed: {name}')
            if prefix is not None:
                expected[prefix + name] = within(base, name).read_bytes()
    if expected['yongle_dadian/descriptor.mod'].decode('utf-8-sig').splitlines() != render_descriptor(metadata).splitlines():
        raise ValueError('Runtime descriptor differs')
    if expected['yongle_dadian.mod'].decode('utf-8-sig').splitlines() != render_descriptor(metadata, 'mod/yongle_dadian').splitlines():
        raise ValueError('Launcher descriptor differs')
    bundle = root / f'yongle_encyclopedia-{metadata["version"]}.zip'
    with zipfile.ZipFile(bundle) as archive:
        names = archive.namelist()
        for name in names:
            relative(name)
        if len(names) != len(set(n.casefold() for n in names)) or set(names) != set(expected):
            raise ValueError('ZIP contains duplicate, missing or undeclared files')
        for name, content in expected.items():
            if archive.read(name) != content:
                raise ValueError(f'ZIP content differs: {name}')
    return manifest
