"""Mini-SWE-Agent v2 interoperability. The executor belongs on a disposable VM.
Never gives the agent access to evaluator rows, credentials, or oracle patches.
"""
import json
from pathlib import Path
from .repository import agent_task, export_predictions, validate_patch, require, COMMIT, sha
from .worker import IMAGE
from .lab import valid_id, fields, digest


def prepare_job(manifest, instance_id, *, image_id, model, mini_revision, budget_usd_cents, steps=30):
    task=agent_task(manifest,instance_id)
    require(IMAGE.fullmatch(image_id),'pin reviewed agent-only image by immutable ID')
    require(isinstance(mini_revision,str) and COMMIT.fullmatch(mini_revision),'pin Mini-SWE-Agent source revision')
    require(isinstance(model,str) and 0<len(model)<=150 and model.strip()==model and not any(x in model for x in '\r\n\x00'),'invalid model')
    require(type(budget_usd_cents) is int and 1<=budget_usd_cents<=1000,'positive bounded budget required')
    require(type(steps) is int and 1<=steps<=100,'invalid step limit')
    # Image must contain the exact pre-fix checkout and no oracle or secrets.
    env=dict(image=image_id,cwd='/testbed',env={'HOME':'/tmp'},forward_env=[],timeout=30,container_timeout='20m',run_args=['--rm','--pull=never','--network=none','--cap-drop=ALL','--security-opt=no-new-privileges=true','--user=65532:65532','--memory=2g','--memory-swap=2g','--cpus=2','--pids-limit=128','--tmpfs=/tmp:rw,nosuid,nodev,size=128m','--log-driver=none'])
    return dict(kind='mini_swe_agent_job_v1',task=task,environment=env,model=model,mini_revision=mini_revision,step_limit=steps,cost_limit_cents=budget_usd_cents,certified=False)


def run_job(job, *, reviewed_job_digest, trusted_agent_config, dedicated_vm=False):
    """Optional upstream API integration. No fallbacks or automatic install.
    Caller must verify pinned installation, image contents, VM/network separation,
    provider authorization and budget. Upstream agent cost cap is not a hard billing cap.
    """
    import shutil, os, subprocess
    require(dedicated_vm is True,'requires dedicated disposable VM')
    require(digest(job)==reviewed_job_digest,'job differs from operator-reviewed digest')
    fields(job,'kind task environment model mini_revision step_limit cost_limit_cents certified')
    require(job['kind']=='mini_swe_agent_job_v1' and job['certified'] is False,'invalid job')
    fields(job['task'],'instance_id repo base_commit problem_statement')
    # Reconstruct fixed config to reject unexpected mounts, forwards or execution flags.
    t=job['task']
    require(valid_id(t['instance_id']) and COMMIT.fullmatch(t['base_commit']),'invalid task identity')
    env=job['environment']; require(IMAGE.fullmatch(env['image']),'invalid image')
    # Check job environment against exact allowlisted settings, independently of operator digest.
    expected={'image':env['image'],'cwd':'/testbed','env':{'HOME':'/tmp'},'forward_env':[],'timeout':30,'container_timeout':'20m','run_args':['--rm','--pull=never','--network=none','--cap-drop=ALL','--security-opt=no-new-privileges=true','--user=65532:65532','--memory=2g','--memory-swap=2g','--cpus=2','--pids-limit=128','--tmpfs=/tmp:rw,nosuid,nodev,size=128m','--log-driver=none']}
    require(env==expected,'unexpected environment configuration')
    require(type(job['step_limit']) is int and 1<=job['step_limit']<=100 and type(job['cost_limit_cents']) is int and 1<=job['cost_limit_cents']<=1000,'invalid budget')
    require(shutil.which('docker') and os.path.exists('/var/run/docker.sock'),'Docker unavailable; no host fallback')
    # No local execution and no arbitrary plugin class selection.
    from minisweagent.environments.docker import DockerEnvironment
    from minisweagent.models import get_model
    from minisweagent.agents.default import DefaultAgent
    # Only explicitly reviewed templates, never configuration supplied by task/model.
    fields(trusted_agent_config,'system_template instance_template')
    require(all(isinstance(v,str) and v.strip() for v in trusted_agent_config.values()),'reviewed templates required')
    sandbox=None
    try:
        sandbox=DockerEnvironment(**expected,executable='docker')
        check=sandbox.execute({'command':'git rev-parse HEAD && git status --porcelain --untracked-files=all'})
        require(check['returncode']==0 and check['output'].strip()==t['base_commit'],'wrong revision or dirty checkout')
        model=get_model({'model_name':job['model']})
        agent=DefaultAgent(model,sandbox,**trusted_agent_config,step_limit=job['step_limit'],cost_limit=job['cost_limit_cents']/100,wall_time_limit_seconds=900)
        info=agent.run(t['problem_statement'])
        # Non-submitted exits remain non-successful. Do not evaluate a partial action.
        patch=info.get('submission','') if info.get('exit_status')=='Submitted' else ''
        patch=validate_patch(patch or '',allow_empty=True)
        return {t['instance_id']:{'instance_id':t['instance_id'],'model_name_or_path':job['model'],'model_patch':patch}}
    finally:
        if sandbox is not None and getattr(sandbox,'container_id',None):
            # Explicit cleanup; no background-only destructor relied on.
            cid=sandbox.container_id
            require(isinstance(cid,str) and len(cid)==64 and all(c in '0123456789abcdef' for c in cid),'invalid container ID')
            subprocess.run(['docker','rm','-f',cid],capture_output=True,timeout=30)
            check=subprocess.run(['docker','ps','-aq','--no-trunc','--filter','id='+cid],capture_output=True,timeout=10)
            require(check.returncode==0 and not check.stdout.strip(),'container cleanup not confirmed')
            sandbox.container_id=None


def import_mini_predictions(manifest, data, output, *, expected_model, label, split='development'):
    require(isinstance(data,dict) and data,'invalid Mini-SWE-Agent preds.json')
    patches={}
    for iid,row in data.items():
        fields(row,'instance_id model_name_or_path model_patch')
        require(iid==row['instance_id'] and row['model_name_or_path']==expected_model,'prediction identity/model mismatch')
        patches[iid]=validate_patch(row['model_patch'] or '',allow_empty=True) if row['model_patch'] is None else validate_patch(row['model_patch'],allow_empty=True)
    return export_predictions(manifest,patches,output,split=split,model=label)
