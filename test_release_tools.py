from pathlib import Path
import importlib
import json
import tempfile
import unittest
import zipfile
from unittest.mock import patch
from release_manifest import package_release, project_names, verify_release, within, write_json, digest, STATE
from release_install import make_plan, install
from release_metadata import render_descriptor

class ReleaseTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.base=Path(self.temp.name);self.root=self.base/'source';self.root.mkdir()
        self.mod=self.root/'yongle_dadian';self.mod.mkdir()
        self.metadata={'schema':1,'name':'Test','version':'0.17.6','tags':['Artifacts'],'supported_version':'1.21.*','remote_file_id':'123','picture':'thumbnail.png'}
        write_json(self.root/'release-metadata.json',self.metadata)
        write_json(self.root/'retired-assets.json',{'schema':1,'files':[]})
        for name in project_names(self.root,'0.17.6'):
            path=self.root/name
            if not path.exists():
                path.parent.mkdir(parents=True,exist_ok=True);path.write_text('sample',encoding='utf8')
        (self.root/'assets').mkdir(exist_ok=True);(self.root/'assets/thumbnail.png').write_bytes(b'cover')
        (self.mod/'descriptor.mod').write_text(render_descriptor(self.metadata),encoding='utf8')
        (self.root/'yongle_dadian.mod').write_text(render_descriptor(self.metadata,'mod/yongle_dadian'),encoding='utf8')
        write_json(self.mod/'yongle_keeper_build.json',{'mirrors':[]})
        (self.mod/'thumbnail.png').write_bytes(b'cover')
        self.names={p.name for p in self.mod.iterdir()};self.package()
        self.installed=self.base/'mod/yongle_dadian';self.launcher=self.installed.with_suffix('.mod')
        self.project=self.base/'project';self.project.mkdir()
    def package(self):return package_release(self.root,self.metadata,self.names)
    def plan(self,project=False,archive=False):return make_plan(self.root,self.installed,self.launcher,self.project if project else None,archive)
    def apply(self,plan=None,**kwargs):return install(plan or self.plan(),self.base/'backups',**kwargs)
    def test_install_idempotence(self):
        self.apply(self.plan(True));self.assertEqual(self.plan(True)['operations'],[]);self.assertTrue((self.installed/STATE).exists())
    def test_runtime_tamper(self):
        (self.mod/'thumbnail.png').write_bytes(b'changed')
        with self.assertRaises(ValueError):verify_release(self.root)
    def test_project_tamper(self):
        (self.root/'README.md').write_text('changed')
        with self.assertRaises(ValueError):verify_release(self.root)
    def test_zip_extra_traversal_duplicates(self):
        for name in ('unexpected.txt','../escape.txt','C:/escape.txt','README.md'):
            with self.subTest(name=name):
                self.package()
                with zipfile.ZipFile(self.root/'yongle_encyclopedia-0.17.6.zip','a') as archive:archive.writestr(name,'x')
                with self.assertRaises(ValueError):verify_release(self.root)
    def test_paths(self):
        for name in ('../outside','/root','C:/root','x\\y','a/../b','a//b'):
            with self.assertRaises(ValueError):within(self.root,name)
    def test_unknown_output_rejected(self):
        (self.mod/'stray.txt').write_text('stray')
        with self.assertRaises(ValueError):self.package()
    def test_target_change_stops(self):
        plan=self.plan();self.installed.mkdir(parents=True);(self.installed/'thumbnail.png').write_bytes(b'local')
        with self.assertRaises(ValueError):self.apply(plan)
        self.assertFalse((self.installed/'descriptor.mod').exists())
    def test_managed_change_rejected(self):
        self.apply();(self.installed/'thumbnail.png').write_bytes(b'local')
        with self.assertRaises(ValueError):self.plan()
    def test_unmanaged_preserved(self):
        self.installed.mkdir(parents=True);(self.installed/'user.txt').write_text('keep');plan=self.plan()
        self.assertEqual(len(plan['preserved_unmanaged']),1);self.apply(plan);self.assertEqual((self.installed/'user.txt').read_text(),'keep')
    def test_retired_hash_required(self):
        self.installed.mkdir(parents=True);path=self.installed/'retired.png';path.write_bytes(b'original')
        write_json(self.root/'retired-assets.json',{'schema':1,'files':[{'path':path.name,'sha256':digest(path)}]});self.package()
        self.assertTrue(any(x['path']==path.name and x['after'] is None for x in self.plan()['operations']))
        path.write_bytes(b'edited')
        with self.assertRaises(ValueError):self.plan()
    def test_owned_stale_removed(self):
        self.apply();path=self.installed/'old.txt';path.write_text('old');state=json.loads((self.installed/STATE).read_text());state['owned'][path.name]=digest(path);write_json(self.installed/STATE,state)
        self.apply();self.assertFalse(path.exists())
    def test_mirror_stale_removed(self):
        self.installed.mkdir(parents=True);path=self.installed/'old.txt';path.write_text('old');write_json(self.installed/'yongle_keeper_build.json',{'mirrors':[path.name]})
        self.apply();self.assertFalse(path.exists())
    def test_failure_rollback(self):
        self.installed.mkdir(parents=True);(self.installed/'descriptor.mod').write_bytes(b'old');(self.installed/'old.txt').write_bytes(b'mirror');write_json(self.installed/'yongle_keeper_build.json',{'mirrors':['old.txt']})
        before={p.name:p.read_bytes() for p in self.installed.iterdir()}
        with self.assertRaises(RuntimeError):self.apply(fail_after=4)
        self.assertEqual({p.name:p.read_bytes() for p in self.installed.iterdir()},before);self.assertFalse(self.launcher.exists())
    def test_archive_preserved(self):
        path=self.project/'install_example_0_17_5.py';path.write_bytes(b'old tool\r\n');self.apply(self.plan(True,True))
        self.assertFalse(path.exists());self.assertEqual((self.project/'tools/archive'/path.name).read_bytes(),b'old tool\r\n')
    def test_plan_tamper_rejected(self):
        plan=self.plan();plan['operations'][0]['path']='arbitrary.txt'
        with self.assertRaises(ValueError):self.apply(plan)
    def test_passive_import(self):
        with patch.object(Path,'write_text',side_effect=AssertionError('write')),patch.object(Path,'read_text',side_effect=AssertionError('read')):
            import release;importlib.reload(release)
    def test_project_generated_outputs_can_be_rebuilt(self):
        self.apply(self.plan(True))
        (self.project/'yongle_dadian/descriptor.mod').write_bytes(b'rebuilt output')
        plan=self.plan(True)
        self.apply(plan)
        self.assertEqual((self.project/'yongle_dadian/descriptor.mod').read_bytes(),(self.mod/'descriptor.mod').read_bytes())
    def test_plain_version_operator_archived(self):
        from release_manifest import legacy_operator
        self.assertTrue(legacy_operator(Path('install_0_12_1.py')))
        self.assertTrue(legacy_operator(Path('audit_build_pipeline_0_17_5.py')))
        self.assertFalse(legacy_operator(Path('audit_error_log.py')))
    def test_retired_output_not_packaged(self):
        path=self.mod/'old.png';path.write_bytes(b'old')
        write_json(self.root/'retired-assets.json',{'schema':1,'files':[{'path':path.name,'sha256':digest(path)}]})
        self.package()
        with zipfile.ZipFile(self.root/'yongle_encyclopedia-0.17.6.zip') as archive:
            self.assertNotIn('yongle_dadian/old.png',archive.namelist())
    def test_source_change_stops(self):
        plan=self.plan();(self.root/'README.md').write_text('new source')
        with self.assertRaises(ValueError):self.apply(plan)
        self.assertFalse(self.installed.exists())
    def test_manifest_traversal_stops(self):
        from release_manifest import MANIFEST
        manifest=json.loads((self.root/MANIFEST).read_text());manifest['runtime'][0]['path']='../outside'
        write_json(self.root/MANIFEST,manifest)
        with self.assertRaises(ValueError):verify_release(self.root)
    def test_overlap_rejected(self):
        with self.assertRaises(ValueError):make_plan(self.root,self.root/'yongle_dadian',self.root/'yongle_dadian.mod')

if __name__=='__main__':unittest.main()
