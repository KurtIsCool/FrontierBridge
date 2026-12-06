"""Dedicated Linux Docker evaluator for operator-reviewed immutable images.
Never falls back to host execution. Docker is not a VM or a proof of isolation.
"""
from __future__ import annotations
import os
import re
import selectors
import shutil
import subprocess
import tempfile
import time
import uuid
from dataclasses import dataclass
from .repository import sha, validate_patch
from .lab import require, valid_id, digest

IMAGE = re.compile(r'sha256:[0-9a-f]{64}\Z')
PATH = re.compile(r'[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*\Z')
MAX_LOG=128*1024

def patch_paths(patch, allowed):
    """Conservative modified-existing-text-only Git diff subset.
    This prefilter is not the security boundary: Git validates again in the worker.
    """
    validate_patch(patch)
    require(isinstance(allowed,(list,tuple)) and allowed and len(set(allowed))==len(allowed),'invalid allowlist')
    for p in allowed:
        require(isinstance(p,str) and PATH.fullmatch(p) and all(s not in ('.','..','.git') for s in p.split('/')),'unsafe allowlist path')
    files=[]; active=None; stage=0; hunk=False; old_left=new_left=0
    previous_was_hunk_body = False
    for line in patch.removesuffix('\n').split('\n'):
        if line == r'\ No newline at end of file':
            require(previous_was_hunk_body, 'unexpected end-of-file marker')
            previous_was_hunk_body = False
            continue
        previous_was_hunk_body = bool(old_left or new_left)
        if previous_was_hunk_body:
            require(line and line[0] in ' +-','invalid hunk body')
            if line[0] in ' -': old_left-=1
            if line[0] in ' +': new_left-=1
            require(old_left>=0 and new_left>=0,'hunk count mismatch')
        elif line.startswith('diff --git '):
            require(active is None or hunk,'missing hunk')
            m=re.fullmatch(r'diff --git a/([^ ]+) b/([^ ]+)',line)
            require(m is not None and m[1]==m[2] and m[1] in allowed and m[1] not in files,'unexpected patch target')
            active=m[1]; files.append(active); stage=0; hunk=False
        elif active is not None and stage==0 and re.fullmatch(r'index [0-9a-f]+\.\.[0-9a-f]+ 100644',line):
            stage=1
        elif active is not None and stage in (0,1) and line=='--- a/'+active:
            stage=2
        elif active is not None and stage==2 and line=='+++ b/'+active:
            stage=3
        elif active is not None and stage==3 and line.startswith('@@ '):
            m=re.fullmatch(r'@@ -[0-9]+(?:,([0-9]+))? \+[0-9]+(?:,([0-9]+))? @@(?: .*)?',line)
            require(m is not None,'malformed hunk header')
            old_left=int(m[1]) if m[1] is not None else 1
            new_left=int(m[2]) if m[2] is not None else 1
            require(old_left+new_left>0,'empty hunk')
            hunk=True
        else: raise ValueError('unsupported patch metadata or content')
    require(files and hunk and not old_left and not new_left,'empty or truncated patch')
    return files

def docker_argv(image_id, name, *, memory_mb=512, cpus=1, pids=64):
    require(isinstance(image_id,str) and IMAGE.fullmatch(image_id),'immutable local Docker image ID required')
    require(valid_id(name),'invalid container name')
    require(type(memory_mb) is int and 128<=memory_mb<=4096 and type(cpus) is int and 1<=cpus<=4 and type(pids) is int and 16<=pids<=256,'invalid worker limits')
    return ['docker','--host','unix:///var/run/docker.sock','run','--rm','--name',name,'--pull=never','--network=none','--read-only','--cap-drop=ALL','--security-opt=no-new-privileges=true','--user=65532:65532','--memory',f'{memory_mb}m','--memory-swap',f'{memory_mb}m','--cpus',str(cpus),'--pids-limit',str(pids),'--ulimit','nofile=256:256','--ulimit','fsize=16777216:16777216','--log-driver=none','--tmpfs','/work:rw,nosuid,nodev,noexec,size=128m,mode=1777','--tmpfs','/tmp:rw,nosuid,nodev,noexec,size=32m,mode=1777','--env','HOME=/tmp','--env','PYTHONDONTWRITEBYTECODE=1','--entrypoint','/opt/frontierbridge/verify','-i',image_id]

def _limited_run(argv, payload, timeout):
    """Bound stdout/stderr; feed input from a private temporary file, no host shell."""
    with tempfile.TemporaryFile() as stdin:
        stdin.write(payload); stdin.seek(0)
        env={'PATH':os.defpath,'HOME':'/nonexistent','DOCKER_CONFIG':'/nonexistent'}
        start=time.monotonic(); buf=bytearray()
        proc=subprocess.Popen(argv,stdin=stdin,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,env=env)
        try:
            with selectors.DefaultSelector() as sel:
                sel.register(proc.stdout,selectors.EVENT_READ)
                while sel.get_map():
                    remaining=timeout-(time.monotonic()-start)
                    if remaining<=0: return 'timeout',None,bytes(buf)
                    for key,_ in sel.select(min(remaining,.25)):
                        chunk=os.read(key.fd,8192)
                        if not chunk: sel.unregister(key.fileobj); continue
                        buf.extend(chunk[:MAX_LOG-len(buf)])
                        if len(buf)>=MAX_LOG: return 'output_limit',None,bytes(buf)
                remaining=timeout-(time.monotonic()-start)
                if remaining<=0: return 'timeout',None,bytes(buf)
                try: return 'completed',proc.wait(timeout=remaining),bytes(buf)
                except subprocess.TimeoutExpired: return 'timeout',None,bytes(buf)
        finally:
            if proc.poll() is None: proc.kill(); proc.wait()
            proc.stdout.close()

@dataclass(frozen=True, slots=True)
class WorkResult:
    kind: str
    exit_code: int | None
    log: bytes
    cleanup_confirmed: bool
    elapsed_seconds: float


def run_reviewed_container(image_id: str, payload: bytes, timeout: int) -> WorkResult:
    """Send an opaque payload to the fixed entrypoint in a disposable container."""
    require(type(timeout) is int and 1<=timeout<=600,'invalid timeout')
    require(isinstance(image_id,str) and IMAGE.fullmatch(image_id),'immutable image ID required')
    if not shutil.which('docker') or not os.path.exists('/var/run/docker.sock'):
        raise ValueError('local Docker worker unavailable; no host fallback')
    name='frontierbridge-'+uuid.uuid4().hex
    argv=docker_argv(image_id,name)
    start=time.monotonic()
    try:
        kind,code,log=_limited_run(argv,payload,timeout)
    finally:
        # A killed Docker CLI can leave a running container behind.
        try:
            cleanup=subprocess.run(['docker','--host','unix:///var/run/docker.sock','rm','-f',name],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=10,env={'PATH':os.defpath,'HOME':'/nonexistent','DOCKER_CONFIG':'/nonexistent'})
            # --rm commonly removes the container first, so nonzero alone is not proof of leakage.
            remaining=subprocess.run(['docker','--host','unix:///var/run/docker.sock','ps','-a','--filter','name=^/'+name+'$','--format','{{.Names}}'],capture_output=True,timeout=10,env={'PATH':os.defpath,'HOME':'/nonexistent','DOCKER_CONFIG':'/nonexistent'})
            cleanup_confirmed=remaining.returncode==0 and not remaining.stdout.strip()
        except (OSError,subprocess.TimeoutExpired): cleanup_confirmed=False
    return WorkResult(kind, code, log, cleanup_confirmed, round(time.monotonic()-start,6))


def evaluate_patch(*, image_id, patch, allowed, timeout=60):
    paths=patch_paths(patch,allowed)
    payload=patch.encode('utf-8')
    run=run_reviewed_container(image_id,payload,timeout)
    kind,code,log,cleanup_confirmed=run.kind,run.exit_code,run.log,run.cleanup_confirmed
    status='infrastructure_error'
    if cleanup_confirmed:
        if kind!='completed': status=kind
        elif code==0: status='pass'
        elif code==10: status='test_failure'
        elif code==11: status='patch_rejected'
    result=dict(kind='local_container_development',status=status,exit_code=code,image_id=image_id,patch_sha256=sha(payload),modified_paths=paths,elapsed_seconds=run.elapsed_seconds,log_sha256=sha(log),log=log.decode('utf-8',errors='replace'),cleanup_confirmed=cleanup_confirmed,certified=False)
    result['record_digest']=digest(result)
    return result
