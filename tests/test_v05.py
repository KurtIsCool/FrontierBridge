import json
import os
from contextlib import nullcontext
from pathlib import Path
import unittest
from unittest.mock import patch, MagicMock
import importlib.util
from tests.fixture_workspace import public_test_directory
from frontierbridge import acquisition as ac, controls as co, attestation as at, mini_bridge as mi, official
from frontierbridge.repository import import_swebench, import_reports, sha
from frontierbridge.lab import digest
from frontierbridge.private_storage import PrivateStorageUnavailable
from examples.trusted_repository_smoke import FIXTURE

class V05(unittest.TestCase):
    def setUp(self):
        self.root = self.enterContext(public_test_directory())
        self.gold=(FIXTURE/'known_fix.diff').read_text(); self.wrong=(FIXTURE/'incomplete_fix.diff').read_text()
        self.iid='demo__repo-1'; self.raw=self.root/'private.json'
        self.raw.write_text(json.dumps([dict(instance_id=self.iid,repo='demo/repo',base_commit='a'*40,problem_statement='test-only issue',patch=self.gold,test_patch='ORACLE',FAIL_TO_PASS=['ORACLE'])]))
        self.prov=dict(dataset_id='test-fixture',dataset_revision='b'*40,dataset_license='test-only',source_url='https://example.invalid/data',evaluator_revision='c'*40)
        self.split={'demo/repo':dict(family='demo',split='development',repository_license='test-only')}
        self.m=import_swebench(self.raw,self.prov,self.split)
    def test_fetch_rights(self):
        with patch('frontierbridge.acquisition.urllib.request.urlopen') as net:
            with self.assertRaises(ValueError): ac.fetch_dev(self.root/'data')
            net.assert_not_called()
    def test_fetch_checksum_failure(self):
        with patch('frontierbridge.acquisition.urllib.request.urlopen') as net:
            net.return_value.__enter__.return_value.read.return_value=b'bad'
            with self.assertRaises(ValueError): ac.fetch_dev(self.root/'data',rights_reviewed=True)
            self.assertFalse((self.root/'data').exists())
    def test_fetch_verified_bytes(self):
        data=b'test-only'; out=self.root/'data'
        with patch.object(ac,'DEV_BYTES',len(data)),patch.object(ac,'DEV_SHA',sha(data)),patch('frontierbridge.acquisition.urllib.request.urlopen') as net:
            net.return_value.__enter__.return_value.read.return_value=data
            self.assertEqual(ac.fetch_dev(out,rights_reviewed=True)['sha256'],sha(data)); self.assertEqual(out.read_bytes(),data)
            with self.assertRaises(ValueError): ac.fetch_dev(out,rights_reviewed=True)
    def test_bad_parquet_rejected(self):
        f=self.root/'bad'; f.write_bytes(b'bad')
        with self.assertRaises(ValueError): ac.prepare_subset(f,self.root/'subset',ids=[self.iid],provenance=self.prov,splits=self.split)
    def control_suite(self): return co.prepare_controls(self.m,self.raw,{self.iid:self.wrong},self.root/'controls',prefix='smoke1')
    def test_controls(self):
        # Exercise the native private allocator on POSIX. The Windows mock covers synthetic artifacts.
        workspace = (
            patch.object(co, "create_private_directory", autospec=True, side_effect=Path.mkdir)
            if os.name == "nt" else nullcontext()
        )
        with workspace:
            plans = self.control_suite()
        self.assertEqual({v['run_id'] for v in plans.values()},{'smoke1-gold','smoke1-wrong','smoke1-empty'})
        self.assertEqual(json.loads((self.root/'controls/empty.jsonl').read_text())['model_patch'],'')
    def test_controls_stop_before_export_when_private_storage_denied(self):
        with (
            patch.object(co, "create_private_directory", side_effect=PrivateStorageUnavailable),
            patch.object(co, "export_predictions", autospec=True) as export,
            self.assertRaises(PrivateStorageUnavailable),
        ):
            self.control_suite()
        export.assert_not_called()
        self.assertFalse((self.root / "controls").exists())
    def test_wrong_gold_rejected(self):
        with self.assertRaises(ValueError): co.prepare_controls(self.m,self.raw,{self.iid:self.gold},self.root/'controls',prefix='smoke1')
    def reports(self):
        def r(status): return {'kind':'external_report_import','certified':False,'plan_digest':'a'*64,'records':[dict(instance_id=self.iid,patch_sha256='b'*64,status=status,report_sha256='c'*64,test_output_sha256='d'*64)]}
        return dict(gold=r('resolved'),wrong=r('unresolved'),empty=r('empty_patch'))
    def test_control_pass(self): self.assertTrue(co.control_verdict(self.reports())['passed'])
    def test_wrong_patch_resolves(self):
        r=self.reports(); r['wrong']['records'][0]['status']='resolved'; self.assertFalse(co.control_verdict(r)['passed'])
    def test_control_infra_failure(self):
        r=self.reports(); r['wrong']['records'][0]['status']='infrastructure_error'; self.assertFalse(co.control_verdict(r)['passed'])
    def test_control_mismatch(self):
        r=self.reports(); r['wrong']['records'][0]['instance_id']='another'
        with self.assertRaises(ValueError): co.control_verdict(r)
    @unittest.skipUnless(importlib.util.find_spec('cryptography'),'optional crypto unavailable')
    def test_sign_verify_tamper(self):
        priv,pub=self.root/'priv.pem',self.root/'pub.pem'; at.generate_keypair(priv,pub)
        envelope=at.sign(self.reports()['gold'],run_id='run1',evaluator_revision='c'*40,private_key=priv)
        kwargs=dict(public_key=pub,run_id='run1',evaluator_revision='c'*40,plan_digest='a'*64)
        result=at.verify(envelope,**kwargs); self.assertTrue(result['signature_verified']); self.assertFalse(result['certified'])
        with self.assertRaises(ValueError): at.verify(envelope,**dict(kwargs,run_id='other'))
        envelope['payload']['report']['records'][0]['status']='unresolved'
        with self.assertRaises(ValueError): at.verify(envelope,**kwargs)
    @unittest.skipUnless(importlib.util.find_spec('cryptography'),'optional crypto unavailable')
    def test_wrong_key(self):
        p,q=self.root/'p',self.root/'q'; at.generate_keypair(p,q); p2,q2=self.root/'p2',self.root/'q2'; at.generate_keypair(p2,q2)
        env=at.sign(self.reports()['gold'],run_id='run1',evaluator_revision='c'*40,private_key=p)
        with self.assertRaises(ValueError): at.verify(env,public_key=q2,run_id='run1',evaluator_revision='c'*40,plan_digest='a'*64)
    def job(self): return mi.prepare_job(self.m,self.iid,image_id='sha256:'+'a'*64,model='provider/model',mini_revision='d'*40,budget_usd_cents=10)
    def test_job_isolation(self):
        j=self.job(); self.assertNotIn('ORACLE',json.dumps(j)); self.assertIn('--network=none',j['environment']['run_args']); self.assertEqual(j['environment']['forward_env'],[])
    def test_job_vm_required(self):
        j=self.job()
        with self.assertRaisesRegex(ValueError,'VM'): mi.run_job(j,reviewed_job_digest=digest(j),trusted_agent_config={})
    def test_job_changed(self):
        j=self.job(); fingerprint=digest(j); j['environment']['run_args'].append('--privileged')
        with self.assertRaisesRegex(ValueError,'differs'): mi.run_job(j,reviewed_job_digest=fingerprint,trusted_agent_config={},dedicated_vm=True)
        with self.assertRaisesRegex(ValueError,'unexpected environment'): mi.run_job(j,reviewed_job_digest=digest(j),trusted_agent_config={},dedicated_vm=True)
    def test_job_no_docker(self):
        j=self.job()
        with patch('shutil.which',return_value=None):
            with self.assertRaisesRegex(ValueError,'Docker unavailable'): mi.run_job(j,reviewed_job_digest=digest(j),trusted_agent_config={},dedicated_vm=True)
    def test_prediction_roundtrip(self):
        rows={self.iid:dict(instance_id=self.iid,model_name_or_path='provider/model',model_patch=self.gold)}
        f=self.root/'pred.jsonl'; receipt=mi.import_mini_predictions(self.m,rows,f,expected_model='provider/model',label='model1'); self.assertEqual(json.loads(f.read_text())['model_patch'],self.gold); self.assertFalse(receipt['certified'])
    def test_model_mismatch(self):
        rows={self.iid:dict(instance_id=self.iid,model_name_or_path='wrong',model_patch='')}
        with self.assertRaises(ValueError): mi.import_mini_predictions(self.m,rows,self.root/'p',expected_model='provider/model',label='model1')
    def test_missing_instance(self):
        with self.assertRaises(ValueError): mi.import_mini_predictions(self.m,{},self.root/'p',expected_model='provider/model',label='model1')
    def test_official_no_vm(self):
        with self.assertRaisesRegex(ValueError,'VM'): official.run_official(self.m,{},'none',self.raw,'none','none',run_id='test')
    def test_official_no_docker(self):
        with patch('frontierbridge.official.shutil.which',return_value=None):
            with self.assertRaisesRegex(ValueError,'Docker unavailable'): official.run_official(self.m,{},'none',self.raw,'none','none',run_id='test',dedicated_vm=True)
