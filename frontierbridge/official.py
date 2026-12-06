"""Opt-in official harness runner on a dedicated evaluator VM; no host fallback."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
from .private_storage import create_private_directory
from .repository import evaluation_plan, import_reports, require


def run_official(manifest, receipt, predictions, dataset, checkout, workdir, *, run_id, dedicated_vm=False, timeout=3600):
    require(dedicated_vm is True,'dedicated evaluator VM required')
    require(shutil.which('docker') and Path('/var/run/docker.sock').exists(),'Docker unavailable; no fallback')
    require(type(timeout) is int and 60<=timeout<=7200,'invalid timeout')
    plan=evaluation_plan(manifest,receipt,predictions,dataset_path=dataset,run_id=run_id,workers=1)
    checkout=Path(checkout).resolve(); workdir=Path(workdir).resolve()
    require((checkout/'swebench/harness/run_evaluation.py').is_file(),'reviewed SWE-bench source checkout required')
    # Operator-owned checkout, reviewed dependencies and VM; never download/execute arbitrary input URL.
    env={'PATH':os.environ.get('PATH',os.defpath),'HOME':str(Path.home()),'PYTHONPATH':str(checkout),'PYTHONNOUSERSITE':'1','GIT_CONFIG_NOSYSTEM':'1','GIT_CONFIG_GLOBAL':'/dev/null','GIT_TERMINAL_PROMPT':'0'}
    def git(*args):
        return subprocess.check_output(['git','-C',str(checkout),*args],env=env,timeout=15,text=True).strip()
    require(git('rev-parse','HEAD')==plan['evaluator_revision'] and not git('status','--porcelain','--untracked-files=all'),'wrong harness revision or dirty checkout')
    create_private_directory(workdir)
    # Fresh working directory prevents upstream run cache reuse. Logs stay evaluator-side.
    cmd=[sys.executable,*plan['argv'][1:]]
    with (workdir/'harness.log').open('xb') as log:
        run=subprocess.run(cmd,cwd=workdir,env=env,stdout=log,stderr=subprocess.STDOUT,timeout=timeout)
    require(run.returncode==0,'official harness failed; inspect private harness.log and worker cleanup')
    return import_reports(manifest,receipt,predictions,dataset,workdir/'logs/evaluation',run_id=run_id)
