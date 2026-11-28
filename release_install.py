"""Reviewable file operations with preflight, backups and rollback."""
from pathlib import Path
from datetime import datetime
import hashlib
import os
import shutil
import uuid
from release_manifest import (MANIFEST, STATE, digest, within, read_json, write_json,
                              verify_release, legacy_operator)
from release_metadata import render_descriptor


def make_plan(root, installed, launcher, project=None, archive_legacy=False):
    root, installed, launcher = Path(root).resolve(), Path(installed).absolute(), Path(launcher).absolute()
    project = Path(project).absolute() if project else None
    manifest = verify_release(root)
    if installed.name != 'yongle_dadian' or launcher.name != 'yongle_dadian.mod':
        raise ValueError('Targets must be explicitly named yongle_dadian and yongle_dadian.mod')
    roots = {'installed': str(installed), 'launcher': str(launcher.parent)}
    if project:
        roots['project'] = str(project)
    for key, value in roots.items():
        target = Path(value).resolve()
        if target == root or root.is_relative_to(target) or target.is_relative_to(root):
            raise ValueError(f'Source and target overlap: {key}')
    if installed.parent.resolve() != launcher.parent.resolve():
        raise ValueError('Launcher must be beside the installed mod')
    if project and (project.resolve().is_relative_to(installed.resolve()) or installed.resolve().is_relative_to(project.resolve())):
        raise ValueError('Project and installed targets overlap')
    operations, preserved = [], []

    def operation(key, name, source=None, content=None, delete=False):
        target = within(roots[key], name)
        if target.exists() and not target.is_file():
            raise ValueError(f'Not a regular file: {target}')
        before = digest(target)
        after = None if delete else digest(source) if source else hashlib.sha256(content.encode('utf8')).hexdigest()
        if before == after:
            return
        row = {'root': key, 'path': name, 'before': before, 'after': after}
        if source:
            row['source'] = str(Path(source).resolve())
        if content is not None:
            row['content'] = content
        operations.append(row)

    retired = {x['path']: x['sha256'] for x in read_json(root / 'retired-assets.json')['files']}
    payload = {row['path']: row['sha256'] for row in manifest['runtime']}
    new_mirrors = set(read_json(root / 'yongle_dadian/yongle_keeper_build.json')['mirrors'])
    runtime_roots = [('installed', '')] + ([('project', 'yongle_dadian/')] if project else [])
    for key, prefix in runtime_roots:
        base = within(roots[key], prefix.rstrip('/')) if prefix else Path(roots[key])
        previous = read_json(base / STATE) if (base / STATE).is_file() else None
        owned = {}
        if previous:
            if previous.get('schema') != 1 or previous.get('workshop_id') != manifest['metadata']['remote_file_id']:
                raise ValueError('Unknown installation ownership state')
            owned = previous['owned']
        old_manifest = base / 'yongle_keeper_build.json'
        stale_mirrors = set(read_json(old_manifest)['mirrors']) - new_mirrors if old_manifest.is_file() else set()
        existing = {p.relative_to(base).as_posix() for p in base.rglob('*') if p.is_file()} if base.exists() else set()
        stale = (set(owned) - set(payload)) | stale_mirrors | (set(retired) & existing)
        for name in sorted(stale):
            target = within(base, name)
            if not target.exists():
                continue
            expected = owned.get(name, retired.get(name))
            # Bootstrap mirror deletions are authorized by the old/new native mirror inventories.
            if expected is not None and digest(target) != expected:
                raise ValueError(f'Modified retired file needs review: {target}')
            operation(key, prefix + name, delete=True)
        for name in sorted(payload):
            if key == 'installed' and name in owned and (base / name).exists() and digest(within(base, name)) != owned[name]:
                raise ValueError(f'Locally modified installed file: {base / name}')
            operation(key, prefix + name, source=within(root / 'yongle_dadian', name))
        preserved.extend(str(base / n) for n in sorted(existing - set(payload) - stale - {STATE}))
        state = {'schema': 1, 'workshop_id': manifest['metadata']['remote_file_id'],
                 'version': manifest['metadata']['version'], 'owned': payload}
        import json
        operation(key, prefix + STATE, content=json.dumps(state, ensure_ascii=False, indent=2) + '\n')
    operation('launcher', launcher.name, content=render_descriptor(manifest['metadata'], installed.as_posix()))
    bundle = f'yongle_encyclopedia-{manifest["metadata"]["version"]}.zip'
    if project:
        for name in sorted({r['path'] for r in manifest['project']} | {MANIFEST, bundle}):
            operation('project', name, source=within(root, name))
        if archive_legacy:
            for path in sorted(project.glob('*.py')):
                if legacy_operator(path):
                    destination = 'tools/archive/' + path.name
                    archived = within(project, destination)
                    if archived.exists() and digest(archived) != digest(path):
                        raise ValueError(f'Archive collision: {archived}')
                    operation('project', destination, source=path)
                    operation('project', path.name, delete=True)
    destinations = [(row['root'], row['path'].casefold()) for row in operations]
    if len(destinations) != len(set(destinations)):
        raise ValueError('Duplicate install destinations')
    return {'schema': 1, 'version': manifest['metadata']['version'], 'source': str(root),
            'manifest_hash': digest(root / MANIFEST), 'bundle_hash': digest(root / bundle),
            'roots': roots, 'archive_legacy': archive_legacy, 'operations': operations, 'preserved_unmanaged': preserved}


def atomic_write(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + '.yongle-tmp-' + uuid.uuid4().hex)
    try:
        temporary.write_bytes(content)
        os.replace(temporary, path)
    finally:
        if temporary.exists():
            temporary.unlink()


def install(plan, backup_parent, *, fail_after=None):
    if plan.get('schema') != 1:
        raise ValueError('Unsupported install plan')
    root = Path(plan['source'])
    rebuilt = make_plan(root, plan['roots']['installed'],
                        Path(plan['roots']['launcher']) / 'yongle_dadian.mod',
                        plan['roots'].get('project'), plan['archive_legacy'])
    if rebuilt != plan:
        raise ValueError('Install plan no longer matches source and targets')
    manifest = verify_release(root)
    bundle = root / f'yongle_encyclopedia-{manifest["metadata"]["version"]}.zip'
    if digest(root / MANIFEST) != plan['manifest_hash'] or digest(bundle) != plan['bundle_hash']:
        raise ValueError('Release changed after planning')
    # Validate the full operation set, including all source bytes, before any writes.
    seen = set()
    for row in plan['operations']:
        target = within(plan['roots'][row['root']], row['path'])
        normalized = str(target.resolve()).casefold()
        if normalized in seen:
            raise ValueError('Duplicate target')
        seen.add(normalized)
        if target.exists() and not target.is_file():
            raise ValueError(f'Target is not a file: {target}')
        if digest(target) != row['before']:
            raise ValueError(f'Target changed after planning: {target}')
        if 'source' in row and digest(row['source']) != row['after']:
            raise ValueError(f'Source changed after planning: {row["source"]}')
        if 'content' in row and hashlib.sha256(row['content'].encode('utf8')).hexdigest() != row['after']:
            raise ValueError('Planned content hash differs')
    backup = Path(backup_parent) / ('release-' + plan['version'] + '-' + datetime.now().strftime('%Y%m%d-%H%M%S') + '-' + uuid.uuid4().hex[:8])
    backup.mkdir(parents=True, exist_ok=False)
    write_json(backup / 'plan.json', plan)
    for index, row in enumerate(plan['operations']):
        if row['before'] is not None:
            shutil.copy2(within(plan['roots'][row['root']], row['path']), backup / str(index))
    # Recheck after taking backups, before beginning the transaction.
    for row in plan['operations']:
        if digest(within(plan['roots'][row['root']], row['path'])) != row['before']:
            raise ValueError('Target changed while making backups')
    touched = []
    try:
        for index, row in enumerate(plan['operations']):
            target = within(plan['roots'][row['root']], row['path'])
            touched.append(index)
            if row['after'] is None:
                target.unlink()
            else:
                content = Path(row['source']).read_bytes() if 'source' in row else row['content'].encode('utf8')
                if hashlib.sha256(content).hexdigest() != row['after']:
                    raise ValueError('Source changed during installation')
                atomic_write(target, content)
            if fail_after is not None and len(touched) == fail_after:
                raise RuntimeError('Injected transaction failure')
        for row in plan['operations']:
            if digest(within(plan['roots'][row['root']], row['path'])) != row['after']:
                raise ValueError('Installed output differs')
    except Exception:
        failures = []
        for index in reversed(touched):
            row = plan['operations'][index]
            try:
                target = within(plan['roots'][row['root']], row['path'])
                if row['before'] is None:
                    if target.exists():
                        target.unlink()
                else:
                    atomic_write(target, (backup / str(index)).read_bytes())
            except Exception as exc:
                failures.append(str(exc))
        write_json(backup / 'result.json', {'status': 'rollback_failed' if failures else 'rolled_back', 'errors': failures})
        if failures:
            raise RuntimeError(f'Rollback needs manual recovery from {backup}: {failures}')
        raise
    write_json(backup / 'result.json', {'status': 'installed', 'operations': len(touched)})
    return backup
