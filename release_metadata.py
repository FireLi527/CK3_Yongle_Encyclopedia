"""One project-owned descriptor definition for build, launcher and package."""
import json
import re


def load_release_metadata(root):
    metadata = json.loads((root / 'release-metadata.json').read_text(encoding='utf8'))
    assert metadata['schema'] == 1
    assert set(metadata) == {'schema', 'version', 'name', 'tags', 'supported_version', 'remote_file_id', 'picture'}
    assert re.fullmatch(r'\d+\.\d+\.\d+', metadata['version'])
    for key in ('name', 'supported_version', 'picture', 'remote_file_id'):
        assert isinstance(metadata[key], str) and metadata[key] and '\n' not in metadata[key], key
    assert metadata['remote_file_id'].isdigit()
    assert metadata['tags'] and all(isinstance(tag, str) and tag for tag in metadata['tags'])
    # A cover must be available from project assets before a release can build.
    asset = (root / 'assets' / metadata['picture']).resolve()
    assert asset.is_relative_to((root / 'assets').resolve()) and asset.is_file()
    return metadata


def render_descriptor(metadata, path=None):
    quote = lambda value: json.dumps(value, ensure_ascii=False)
    lines = [f'version={quote(metadata["version"])}', f'name={quote(metadata["name"])}', 'tags={']
    lines.extend('    ' + quote(tag) for tag in metadata['tags'])
    lines.append('}')
    for key in ('picture', 'supported_version', 'remote_file_id'):
        lines.append(key + '=' + quote(metadata[key]))
    if path is not None:
        lines.append('path=' + quote(path))
    return '\n'.join(lines) + '\n'


def check_release_metadata(root, mod, metadata):
    assert (mod / 'descriptor.mod').read_text(encoding='utf-8-sig') == render_descriptor(metadata)
    assert (root / 'yongle_dadian.mod').read_text(encoding='utf-8-sig') == render_descriptor(metadata, 'mod/yongle_dadian')
    assert (mod / metadata['picture']).read_bytes() == (root / 'assets' / metadata['picture']).read_bytes()
    return {'version': metadata['version'], 'workshop_id': metadata['remote_file_id'], 'cover': metadata['picture'], 'metadata_source': 'release-metadata.json'}
