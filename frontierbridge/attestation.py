"""Ed25519 evaluator attestations. Signature proves key provenance, not truth."""
import base64
import json
from pathlib import Path
from typing import TypedDict
from .lab import require, valid_hash, valid_id, fields
from .repository import COMMIT, EvaluationReport

DOMAIN=b'frontierbridge/evaluation-attestation/v1\0'


class AttestationPayload(TypedDict):
    kind: str
    run_id: str
    evaluator_revision: str
    plan_digest: str
    report: EvaluationReport


class SignedAttestation(TypedDict):
    payload: AttestationPayload
    signature: str


class VerifiedAttestation(TypedDict):
    signature_verified: bool
    run_id: str
    plan_digest: str
    certified: bool
    report: EvaluationReport

def canonical(payload):
    return json.dumps(payload,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode('utf-8')

def generate_keypair(private_path, public_path):
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    from cryptography.hazmat.primitives import serialization as s
    import os
    key=Ed25519PrivateKey.generate()
    require(not Path(private_path).exists() and not Path(public_path).exists(),'key path already exists')
    fd=os.open(private_path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,'wb') as f: f.write(key.private_bytes(s.Encoding.PEM,s.PrivateFormat.PKCS8,s.NoEncryption()))
    with Path(public_path).open('xb') as f: f.write(key.public_key().public_bytes(s.Encoding.PEM,s.PublicFormat.SubjectPublicKeyInfo))

def validate_payload(payload: AttestationPayload) -> AttestationPayload:
    fields(payload,'kind run_id evaluator_revision plan_digest report')
    require(payload['kind']=='evaluation_attestation_v1' and valid_id(payload['run_id']),'invalid attestation identity')
    require(isinstance(payload['evaluator_revision'],str) and COMMIT.fullmatch(payload['evaluator_revision']) and valid_hash(payload['plan_digest']),'invalid evaluator/plan binding')
    r=payload['report']; require(isinstance(r,dict) and r.get('kind')=='external_report_import' and r.get('certified') is False and r.get('plan_digest')==payload['plan_digest'],'invalid report binding')
    require(isinstance(r.get('records'),list) and r['records'],'empty evaluation record')
    ids=set()
    for record in r['records']:
        fields(record,'instance_id patch_sha256 status report_sha256 test_output_sha256')
        require(valid_id(record['instance_id']) and record['instance_id'] not in ids,'invalid/duplicate instance')
        ids.add(record['instance_id'])
        require(valid_hash(record['patch_sha256']) and record['status'] in ('resolved','unresolved','empty_patch','patch_not_applied','missing_report','infrastructure_error'),'invalid verdict')
        for k in ('report_sha256','test_output_sha256'):
            require(record[k] is None or valid_hash(record[k]),'invalid artifact digest')
        if record['status']=='resolved': require(valid_hash(record['report_sha256']) and valid_hash(record['test_output_sha256']),'positive verdict lacks evidence')
    return payload

def sign(
    report: EvaluationReport, *, run_id: str, evaluator_revision: str, private_key: str | Path,
) -> SignedAttestation:
    from cryptography.hazmat.primitives.serialization import load_pem_private_key
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    p = validate_payload({
        "kind": "evaluation_attestation_v1", "run_id": run_id,
        "evaluator_revision": evaluator_revision, "plan_digest": report["plan_digest"],
        "report": report,
    })
    k=load_pem_private_key(Path(private_key).read_bytes(),password=None)
    require(isinstance(k,Ed25519PrivateKey),'Ed25519 key required')
    return {'payload':p,'signature':base64.b64encode(k.sign(DOMAIN+canonical(p))).decode('ascii')}

def verify(
    envelope: SignedAttestation, *, public_key: str | Path, run_id: str,
    evaluator_revision: str, plan_digest: str,
) -> VerifiedAttestation:
    from cryptography.hazmat.primitives.serialization import load_pem_public_key
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    from cryptography.exceptions import InvalidSignature
    fields(envelope,'payload signature'); p=validate_payload(envelope['payload'])
    require((p['run_id'],p['evaluator_revision'],p['plan_digest'])==(run_id,evaluator_revision,plan_digest),'unexpected run/plan/evaluator')
    key=load_pem_public_key(Path(public_key).read_bytes()); require(isinstance(key,Ed25519PublicKey),'Ed25519 public key required')
    try: key.verify(base64.b64decode(envelope['signature'],validate=True),DOMAIN+canonical(p))
    except (InvalidSignature,ValueError,TypeError) as exc: raise ValueError('invalid evaluator signature') from exc
    return {'signature_verified':True,'run_id':run_id,'plan_digest':plan_digest,'certified':False,'report':p['report']}
