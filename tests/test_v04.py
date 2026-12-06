import json
import os
from pathlib import Path
import shutil
import unittest
from unittest.mock import patch
from tests.fixture_workspace import public_test_directory
from frontierbridge.repository import import_swebench, agent_task, export_predictions, evaluation_plan, validate_public_manifest, import_reports
from frontierbridge.worker import patch_paths, docker_argv, evaluate_patch, _limited_run
from frontierbridge.ledger import Ledger
from examples.trusted_repository_smoke import smoke, FIXTURE

class RepositoryTests(unittest.TestCase):
    def setUp(self):
        self.root = self.enterContext(public_test_directory())
        self.source=self.root/'dataset.json'; self.pred=self.root/'predictions.jsonl'
        self.rows=[dict(instance_id='demo__repo-1',repo='demo/repo',base_commit='a'*40,problem_statement='Synthetic importer test only',patch='PRIVATE_ORACLE',test_patch='PRIVATE_TEST',FAIL_TO_PASS=['PRIVATE'])]
        self.source.write_text(json.dumps(self.rows)); self.prov=dict(dataset_id='synthetic-fixture',dataset_revision='b'*40,dataset_license='test-only',source_url='https://example.invalid/data',evaluator_revision='c'*40)
        self.splits={'demo/repo':dict(family='demo',split='development',repository_license='test-only')}
    def manifest(self): return import_swebench(self.source,self.prov,self.splits)
    def export(self): return export_predictions(self.manifest(),{'demo__repo-1':''},self.pred,split='development',model='fixture')
    def test_oracle_removed(self):
        m=self.manifest(); self.assertNotIn('PRIVATE',json.dumps(m)); self.assertEqual(set(agent_task(m,'demo__repo-1')),{'instance_id','repo','base_commit','problem_statement'})
    def test_sealed_denied(self):
        self.splits['demo/repo']['split']='sealed'
        with self.assertRaises(ValueError): agent_task(self.manifest(),'demo__repo-1')
    def test_unpinned(self):
        self.prov['dataset_revision']='main'
        with self.assertRaises(ValueError): self.manifest()
    def test_duplicate(self):
        self.source.write_text(json.dumps(self.rows*2))
        with self.assertRaises(ValueError): self.manifest()
    def test_family_leak(self):
        row=dict(self.rows[0],repo='demo/fork',instance_id='demo__fork-1'); self.source.write_text(json.dumps(self.rows+[row])); self.splits['demo/fork']=dict(family='DEMO',split='validation',repository_license='test-only')
        with self.assertRaises(ValueError): self.manifest()
    def test_missing_license(self):
        self.splits['demo/repo']['repository_license']=''
        with self.assertRaises(ValueError): self.manifest()
    def test_export_format(self):
        rec=self.export(); self.assertEqual(json.loads(self.pred.read_text()),dict(instance_id='demo__repo-1',model_name_or_path='fixture',model_patch='')); self.assertFalse(rec['certified'])
    def test_no_omissions(self):
        with self.assertRaises(ValueError): export_predictions(self.manifest(),{},self.pred,split='development',model='fixture')
    def test_no_overwrite(self):
        self.export()
        with self.assertRaises(FileExistsError): self.export()
    def test_plan(self):
        receipt=self.export(); plan=evaluation_plan(self.manifest(),receipt,self.pred,dataset_path=self.source,run_id='fresh-1'); self.assertIn('swebench.harness.run_evaluation',plan['argv']); self.assertFalse(plan['certified'])
    def test_tampered_prediction(self):
        rec=self.export(); self.pred.write_text('changed')
        with self.assertRaises(ValueError): evaluation_plan(self.manifest(),rec,self.pred,dataset_path=self.source,run_id='fresh')
    def test_tampered_dataset(self):
        m=self.manifest(); rec=self.export(); self.source.write_text('[]')
        with self.assertRaises(ValueError): evaluation_plan(m,rec,self.pred,dataset_path=self.source,run_id='fresh')
    def test_sealed_statement_redacted(self):
        self.splits['demo/repo']['split']='sealed'
        self.assertIsNone(self.manifest()['tasks'][0]['problem_statement'])
    def test_empty_report_import(self):
        rec=self.export(); result=import_reports(self.manifest(),rec,self.pred,self.source,self.root,run_id='fresh')
        self.assertEqual(result['records'][0]['status'],'empty_patch'); self.assertFalse(result['certified'])
    def test_positive_report_import_and_tampering(self):
        m=self.manifest(); diff=(FIXTURE/'known_fix.diff').read_text(); rec=export_predictions(m,{'demo__repo-1':diff},self.pred,split='development',model='fixture'); d=self.root/'fresh'/'fixture'/'demo__repo-1'; d.mkdir(parents=True)
        (d/'report.json').write_text(json.dumps({'demo__repo-1':{'resolved':True,'patch_successfully_applied':True}})); (d/'patch.diff').write_bytes(diff.encode('utf-8')); (d/'test_output.txt').write_text('synthetic test log')
        result=import_reports(m,rec,self.pred,self.source,self.root,run_id='fresh'); self.assertEqual(result['records'][0]['status'],'resolved'); self.assertFalse(result['certified'])
        (d/'patch.diff').write_text('changed')
        with self.assertRaises(ValueError): import_reports(m,rec,self.pred,self.source,self.root,run_id='fresh')
    def test_manifest_oracle_rejected(self):
        m=self.manifest(); m['tasks'][0]['patch']='oracle'
        with self.assertRaises(ValueError): validate_public_manifest(m)

class WorkerTests(unittest.TestCase):
    def setUp(self): self.patch=(FIXTURE/'known_fix.diff').read_text(); self.allowed=['frontierbridge/ledger.py']; self.image='sha256:'+'a'*64
    def test_valid_patch(self): self.assertEqual(patch_paths(self.patch,self.allowed),self.allowed)
    def test_wrong_path(self):
        with self.assertRaises(ValueError): patch_paths(self.patch,['other.py'])
    def test_traversal(self):
        with self.assertRaises(ValueError): patch_paths(self.patch.replace('frontierbridge/ledger.py','../ledger.py'),['../ledger.py'])
    def test_mode_change(self):
        v=self.patch.replace('--- a/','old mode 100644\nnew mode 100755\n--- a/',1)
        with self.assertRaises(ValueError): patch_paths(v,self.allowed)
    def test_extra_unified_diff_rejected(self):
        with self.assertRaises(ValueError): patch_paths(self.patch+'--- a/other.py\n+++ b/other.py\n@@ -1 +1 @@\n-a\n+b\n',self.allowed)
    def test_truncated_hunk(self):
        with self.assertRaises(ValueError): patch_paths(self.patch.rsplit('\n',2)[0]+'\n',self.allowed)
    def test_binary(self):
        with self.assertRaises(ValueError): patch_paths('diff --git a/frontierbridge/ledger.py b/frontierbridge/ledger.py\nGIT binary patch\n',self.allowed)
    def test_worker_command(self):
        args=docker_argv(self.image,'fixture'); self.assertIn('--network=none',args); self.assertIn('--read-only',args); self.assertIn('--cap-drop=ALL',args); self.assertIn('--user=65532:65532',args); self.assertNotIn('-v',args); self.assertNotIn('--privileged',args); self.assertEqual(args[-1],self.image)
    def test_mutable_image_rejected(self):
        with self.assertRaises(ValueError): docker_argv('python:latest','fixture')
    def test_missing_docker_no_fallback(self):
        with patch('frontierbridge.worker.shutil.which',return_value=None),patch('frontierbridge.worker._limited_run') as run:
            with self.assertRaisesRegex(ValueError,'no host fallback'): evaluate_patch(image_id=self.image,patch=self.patch,allowed=self.allowed)
            run.assert_not_called()
    @unittest.skipUnless(os.name=='posix','POSIX pipe test')
    def test_bounded_process(self):
        import sys
        kind,code,log=_limited_run([sys.executable,'-c','print("ok")'],b'',5); self.assertEqual((kind,code,log),('completed',0,b'ok\n'))
    @unittest.skipUnless(os.name=='posix','POSIX pipe test')
    def test_timeout(self):
        import sys
        kind,code,log=_limited_run([sys.executable,'-c','import time; time.sleep(10)'],b'',1); self.assertEqual(kind,'timeout')
    @unittest.skipUnless(os.name=='posix','POSIX pipe test')
    def test_output_limit(self):
        import sys
        kind,code,log=_limited_run([sys.executable,'-c','print("x"*200000)'],b'',5); self.assertEqual(kind,'output_limit'); self.assertEqual(len(log),128*1024)
    @unittest.skipUnless(shutil.which('git'), 'trusted local Git smoke requires Git')
    def test_actual_repository_regression(self):
        root = self.enterContext(public_test_directory())
        self.assertEqual([r["passed"] for r in smoke(workdir=root / "fixture")["records"]], [False, False, True])
    def test_production_fix(self):
        with public_test_directory() as d:
            ledger=Ledger(Path(d)/'db',100); ledger.reserve('7',20)
            with self.assertRaises(ValueError): ledger.settle(7,10)
            self.assertEqual(ledger.snapshot()['pending'],20); ledger.settle('7',10); self.assertEqual(ledger.snapshot()['spent'],10)
