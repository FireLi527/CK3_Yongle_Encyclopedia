"""Run the public build with scoped profile/Workshop read guards."""
from pathlib import Path
import runpy
from unittest.mock import patch


def main():
    import keeper_isolation

    def forbidden_profile(*args, **kwargs):
        raise AssertionError('Public build attempted to read the enabled-mod profile')

    original_read_text = Path.read_text
    original_read_bytes = Path.read_bytes

    def guard(path):
        normalized = path.as_posix().lower()
        assert '/workshop/' not in normalized and not normalized.endswith('/dlc_load.json'), path

    def read_text(path, *args, **kwargs):
        guard(path)
        return original_read_text(path, *args, **kwargs)

    def read_bytes(path, *args, **kwargs):
        guard(path)
        return original_read_bytes(path, *args, **kwargs)

    with patch.object(keeper_isolation, 'active_roots', forbidden_profile), \
         patch.object(Path, 'read_text', read_text), \
         patch.object(Path, 'read_bytes', read_bytes):
        result = runpy.run_path(str(Path(__file__).with_name('build.py')), run_name='__main__')
    print('Isolated vanilla build passed: no enabled-mod profile or Workshop reads.')
    return result


if __name__ == '__main__':
    main()
