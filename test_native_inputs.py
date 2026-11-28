"""Regression checks for byte-level build provenance."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from native_inputs import NativeInputRecorder
from release_manifest import compare_native_inputs


class NativeInputTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.game = self.root / 'game'
        self.game.mkdir()
        self.native = self.game / 'native.txt'
        self.data = b'\xef\xbb\xbfline\r\n'
        self.native.write_bytes(self.data)
        self.recorder = NativeInputRecorder(self.game)

    def test_exact_bytes_and_stage_deduplication(self):
        local = self.root / 'local.txt'
        local.write_text('project', encoding='utf8')

        with self.recorder.stage('isolation'):
            self.assertEqual(self.native.read_text(encoding='utf-8-sig'), 'line\n')
            self.assertEqual(self.native.read_bytes(), self.data)
            self.assertEqual(local.read_text(encoding='utf8'), 'project')
        with self.recorder.stage('validation'):
            with self.native.open(encoding='utf-8-sig', newline='') as stream:
                self.assertEqual(stream.read(), 'line\r\n')

        self.assertEqual(self.recorder.records(), [{
            'path': 'native.txt',
            'sha256': sha256(self.data).hexdigest(),
            'size': len(self.data),
            'stages': ['isolation', 'validation'],
        }])

    def test_mutated_source_fails_and_restores_open(self):
        original_open = Path.open
        with self.recorder.stage('base'):
            self.native.read_bytes()
        self.native.write_bytes(b'revised')
        with self.assertRaisesRegex(ValueError, 'changed during the build: native.txt'):
            with self.recorder.stage('validation'):
                self.native.read_bytes()
        self.assertIs(Path.open, original_open)

    def test_compare_reports_bytes_changed_and_paths_added_or_removed(self):
        def row(path, data):
            return {'path': path, 'sha256': sha256(data).hexdigest(),
                    'size': len(data), 'stages': ['base']}

        old = row('changed.txt', b'old')
        new = row('changed.txt', b'new')
        removed = row('removed.txt', b'bytes')
        added = row('added.txt', b'bytes')
        result = compare_native_inputs({'native_inputs': [old, removed]},
                                       {'native_inputs': [new, added]})
        self.assertEqual(result, {'added': [added], 'removed': [removed],
                                  'changed': [{'before': old, 'after': new}]})
        with self.assertRaisesRegex(ValueError, 'missing recorded native inputs'):
            compare_native_inputs({}, {'native_inputs': [new]})
