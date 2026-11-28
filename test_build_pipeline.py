"""Regression checks for build ordering, failure boundaries and import safety."""
import ast
from pathlib import Path
from types import ModuleType, SimpleNamespace
import sys
import unittest
from unittest.mock import patch
from build_pipeline import Stage, BuildPlanError, BuildStageError, run_pipeline, validate_plan


class PipelineTests(unittest.TestCase):
    def test_runs_in_declared_order(self):
        calls=[]
        stages=(Stage('first',lambda c:calls.append('first'),(),('input',)),
                Stage('second',lambda c:calls.append('second'),('input',),('output',)))
        self.assertEqual(run_pipeline(None,stages),('first','second'))
        self.assertEqual(calls,['first','second'])
    def test_wrong_order_rejected_before_any_action(self):
        calls=[]
        stages=(Stage('wrong',lambda c:calls.append(1),('missing',),('a',)),)
        with self.assertRaises(BuildPlanError):run_pipeline(None,stages)
        self.assertEqual(calls,[])
    def test_late_plan_error_also_runs_nothing(self):
        calls=[]
        stages=(Stage('first',lambda c:calls.append(1),(),('a',)),
                Stage('second',lambda c:None,('b',),('c',)))
        with self.assertRaises(BuildPlanError):run_pipeline(None,stages)
        self.assertEqual(calls,[])
    def test_duplicate_stage_rejected(self):
        with self.assertRaises(BuildPlanError):validate_plan((Stage('same',lambda c:None,(),('a',)),Stage('same',lambda c:None,(),('b',))))
    def test_duplicate_output_rejected(self):
        with self.assertRaises(BuildPlanError):validate_plan((Stage('a',lambda c:None,(),('x',)),Stage('b',lambda c:None,(),('x',))))
    def test_repeated_output_in_stage_rejected(self):
        with self.assertRaises(BuildPlanError):validate_plan((Stage('a',lambda c:None,(),('x','x')),))
    def test_failed_stage_stops_packaging(self):
        calls=[]
        def fail(context):raise RuntimeError('broken template')
        stages=(Stage('generate',fail,(),('generated',)),Stage('package',lambda c:calls.append(1),('generated',),('zip',)))
        with self.assertRaisesRegex(BuildStageError,'generate.*broken template') as error:run_pipeline(None,stages)
        self.assertIsInstance(error.exception.__cause__,RuntimeError)
        self.assertEqual(calls,[])
    def test_missing_output_stops_later_stage(self):
        calls=[]
        fake=SimpleNamespace(mod=Path('certainly-absent-build-output'))
        stages=(Stage('generate',lambda c:None,(),('a',),('missing.txt',)),Stage('package',lambda c:calls.append(1),('a',),('zip',)))
        with self.assertRaisesRegex(BuildStageError,'Missing stage output'):run_pipeline(fake,stages)
        self.assertEqual(calls,[])
    def test_output_cannot_escape_mod_directory(self):
        for name in ('../outside','/outside','C:/outside','C:relative',r'..\outside',r'\outside',''):
            with self.subTest(name=name):
                with self.assertRaises(BuildPlanError):validate_plan((Stage('a',lambda c:None,(),('a',),(name,)),))
    def test_noncallable_stage_rejected(self):
        with self.assertRaises(BuildPlanError):validate_plan((Stage('a',None,(),('a',)),))


class ImportTests(unittest.TestCase):
    def test_import_does_not_read_metadata_or_write_outputs(self):
        filename=Path(__file__).with_name('build.py')
        source=filename.read_text(encoding='utf-8-sig')
        module=ModuleType('build_import_probe')
        module.__file__=str(filename)
        sys.modules[module.__name__]=module
        try:
            with patch.object(Path,'read_text',side_effect=AssertionError('import read')), \
                 patch.object(Path,'read_bytes',side_effect=AssertionError('import read')), \
                 patch.object(Path,'write_text',side_effect=AssertionError('import write')), \
                 patch.object(Path,'write_bytes',side_effect=AssertionError('import write')), \
                 patch.object(Path,'mkdir',side_effect=AssertionError('import mkdir')), \
                 patch('zipfile.ZipFile',side_effect=AssertionError('import package')):
                exec(compile(source,str(filename),'exec'),module.__dict__)
            self.assertTrue(callable(module.main))
            self.assertEqual(module.BuildContext(filename.parent,filename.parent).metadata,{})
        finally:
            sys.modules.pop(module.__name__,None)
    def test_verify_import_does_not_start_build_or_patch_paths(self):
        filename=Path(__file__).with_name('verify_vanilla_build.py')
        source=filename.read_text(encoding='utf-8-sig')
        module=ModuleType('verify_import_probe');module.__file__=str(filename)
        saved=Path.read_text
        with patch('runpy.run_path',side_effect=AssertionError('import started build')):
            exec(compile(source,str(filename),'exec'),module.__dict__)
        self.assertIs(Path.read_text,saved)
        self.assertTrue(callable(module.main))
    def test_verify_restores_read_guards_after_failure(self):
        filename=Path(__file__).with_name('verify_vanilla_build.py')
        module=ModuleType('verify_restore_probe');module.__file__=str(filename)
        exec(compile(filename.read_text(encoding='utf-8-sig'),str(filename),'exec'),module.__dict__)
        saved=Path.read_text
        with patch('runpy.run_path',side_effect=RuntimeError('build failed')):
            with self.assertRaisesRegex(RuntimeError,'build failed'):module.main()
        self.assertIs(Path.read_text,saved)
    def test_real_plan_declares_all_stages_and_dependencies(self):
        filename=Path(__file__).with_name('build.py')
        module=ModuleType('build_plan_probe');module.__file__=str(filename);sys.modules[module.__name__]=module
        try:
            exec(compile(filename.read_text(encoding='utf-8-sig'),str(filename),'exec'),module.__dict__)
            stages=module.build_stages();validate_plan(stages)
            self.assertEqual([s.name for s in stages],['prepare','base','features','isolation','localization','validation','mapping','release-checks','package'])
            self.assertIn('verified-release',stages[-1].requires)
            self.assertIn('feature-scripts',stages[3].requires)
        finally:sys.modules.pop(module.__name__,None)

if __name__=='__main__':unittest.main()
