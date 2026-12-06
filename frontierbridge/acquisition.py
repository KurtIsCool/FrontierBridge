"""Pinned SWE-bench Lite development snapshot; evaluator-side only."""
import json
from pathlib import Path
import urllib.request
from .private_storage import create_private_directory
from .repository import sha, import_swebench, load_rows, require, valid_hash

DATASET = 'princeton-nlp/SWE-bench_Lite'
REVISION = '6ec7bb89b9342f664a54a6e0a6ea6501d3437cc2'
DEV_SHA = '8312f321838051849d2fa7c6ca071244733a3e90bb517ff6ca8186f722199b5c'
DEV_BYTES = 119551
URL = f'https://huggingface.co/datasets/{DATASET}/resolve/{REVISION}/data/dev-00000-of-00001.parquet'

def fetch_dev(destination, *, rights_reviewed=False):
    require(rights_reviewed is True, 'operator dataset and repository rights review required')
    dest = Path(destination)
    require(not dest.exists(), 'destination already exists')
    with urllib.request.urlopen(URL, timeout=30) as response:
        data = response.read(DEV_BYTES + 1)
    require(len(data) == DEV_BYTES and sha(data) == DEV_SHA, 'dataset checksum/size mismatch')
    with dest.open('xb') as f: f.write(data)
    return {'dataset':DATASET,'revision':REVISION,'sha256':DEV_SHA,'bytes':DEV_BYTES,'split':'dev'}

def prepare_subset(parquet_path, directory, *, ids, provenance, splits):
    """Do not distribute raw rows to agents. Never overwrite a prior run."""
    path = Path(parquet_path)
    require(path.stat().st_size == DEV_BYTES and sha(path.read_bytes()) == DEV_SHA, 'not the pinned parquet')
    require(provenance.get('dataset_id') == DATASET and provenance.get('dataset_revision') == REVISION, 'provenance does not match pinned snapshot')
    require(isinstance(ids,list) and 0 < len(ids) <= 5 and len(set(ids)) == len(ids), 'choose 1–5 explicit unique development IDs')
    import pyarrow.parquet as pq  # optional, installed on the data worker
    rows = pq.read_table(path).to_pylist()
    require(len(rows) == 23, 'unexpected pinned split count')
    selected = [row for row in rows if row['instance_id'] in ids]
    require(len(selected) == len(ids) and {r['instance_id'] for r in selected} == set(ids), 'unknown or duplicate ID')
    require(all(splits.get(r['repo'],{}).get('split') == 'development' for r in selected), 'smoke subset is development only')
    directory = Path(directory)
    create_private_directory(directory)
    raw=directory/'private_dataset.json'
    raw.write_text(json.dumps(selected,ensure_ascii=False,allow_nan=False),encoding='utf-8'); raw.chmod(0o600)
    m=import_swebench(raw,provenance,splits)
    (directory/'public_manifest.json').write_text(json.dumps(m,indent=2),encoding='utf-8')
    return {'dataset_sha256':m['source_sha256'],'instances':len(selected),'public_manifest':str(directory/'public_manifest.json'),'private_dataset':str(raw),'certified':False}
