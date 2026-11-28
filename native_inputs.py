"""Record the exact bytes of native files consumed at each build stage."""
from contextlib import contextmanager
from hashlib import sha256
from io import BytesIO, TextIOWrapper
from pathlib import Path
from unittest.mock import patch


class NativeInputRecorder:
    def __init__(self, game):
        self.game = Path(game).resolve()
        self._files = {}

    @contextmanager
    def stage(self, name):
        original_open = Path.open

        def tracked_open(path, mode='r', buffering=-1, encoding=None, errors=None, newline=None):
            absolute = path.absolute()
            if not absolute.is_relative_to(self.game):
                return original_open(path, mode, buffering, encoding, errors, newline)

            relative = absolute.relative_to(self.game).as_posix()
            if not absolute.resolve().is_relative_to(self.game):
                raise ValueError(f'Native input escapes the game directory: {relative}')
            if mode not in ('r', 'rt', 'rb'):
                raise ValueError(f'Unsupported native input mode {mode!r}: {relative}')

            with original_open(path, 'rb') as stream:
                data = stream.read()
            fingerprint = (sha256(data).hexdigest(), len(data))
            previous, stages = self._files.setdefault(relative, (fingerprint, set()))
            if previous != fingerprint:
                raise ValueError(f'Native input changed during the build: {relative}')
            stages.add(name)

            buffer = BytesIO(data)
            if mode == 'rb':
                return buffer
            return TextIOWrapper(buffer, encoding=encoding, errors=errors, newline=newline)

        with patch.object(Path, 'open', tracked_open):
            yield

    def records(self):
        return [
            {'path': path, 'sha256': digest, 'size': size, 'stages': sorted(stages)}
            for path, ((digest, size), stages) in sorted(self._files.items())
        ]
