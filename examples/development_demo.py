"""Scripted fixture, no LLM calls, no empirical performance claims."""
import json
import tempfile
from argparse import ArgumentParser
from contextlib import nullcontext
from pathlib import Path
from types import SimpleNamespace
from frontierbridge.lab import Policy
from frontierbridge.probes import PROBES,FIXES
from frontierbridge.provider import Price,Reply,MeteredProvider
from frontierbridge.ledger import Ledger
from frontierbridge.runner import Journal
from frontierbridge.experiment import plan,execute
from frontierbridge.intelligence import propose


def main(workdir: Path | None = None) -> None:
    """Run the scripted demonstration, optionally retaining its two databases."""
    baseline=Policy('baseline',())
    candidate=Policy('fixture-candidate',('acceptance_criteria',))
    def scripted(**kw):
        p=next(p for p in PROBES if p.prompt()==kw['prompt'])
        answer=FIXES[p.task_id] if 'acceptance criteria' in kw['instructions'] else p.buggy
        return Reply(answer,20,10,'scripted-fixture')
    if workdir is not None:
        workdir.mkdir(exist_ok=False)
    with (nullcontext(workdir) if workdir is not None
          else tempfile.TemporaryDirectory()) as d:
        root=Path(d); journal=Journal(root/'runs.sqlite'); ledger=Ledger(root/'budget.sqlite',10000)
        meter=MeteredProvider(SimpleNamespace(generate=scripted),ledger,Price('scripted-fixture',1000000,1000000,'fictional fixture price'))
        p=plan(experiment_id='demo',baseline=baseline,candidate=candidate,seed=42,task_ids=[p.task_id for p in PROBES])
        report=execute(experiment_plan=p,metered=meter,journal=journal,max_input_tokens=100,max_output_tokens=20)
        candidates=propose(journal.records(),baseline,model_revision='scripted-fixture')
        print(json.dumps({'evidence_kind':'scripted_fixture_only','paid_api_calls':0,'plan':p,'report':report,'candidate_hypotheses':candidates,'ledger':ledger.snapshot()},indent=2,allow_nan=False))

if __name__=='__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--workdir', type=Path, help='fresh directory for public fixture databases')
    main(parser.parse_args().workdir)
