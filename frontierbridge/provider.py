"""Provider boundary for text-only experiments; live transport must be explicitly supplied."""
from dataclasses import dataclass
from typing import Protocol
from .ledger import Ledger

@dataclass(frozen=True)
class Reply:
    text: str
    input_tokens: int
    output_tokens: int
    model_revision: str

class Provider(Protocol):
    def generate(self, *, instructions: str, prompt: str, max_output_tokens: int) -> Reply: ...

@dataclass(frozen=True)
class Price:
    model_revision: str
    input_microusd_per_million: int
    output_microusd_per_million: int
    source: str
    def __post_init__(self):
        if not self.model_revision or not self.source or any(type(x) is not int or x<0 for x in (self.input_microusd_per_million,self.output_microusd_per_million)):
            raise ValueError('invalid price manifest')
    def charge(self, i, o):
        if any(type(x) is not int or x<0 for x in (i,o)):
            raise ValueError('invalid token usage')
        return (i*self.input_microusd_per_million+o*self.output_microusd_per_million+999999)//1000000

class MeteredProvider:
    def __init__(self, provider: Provider, ledger: Ledger, price: Price):
        self.provider,self.ledger,self.price=provider,ledger,price
    def generate(self, *, call_id, instructions, prompt, max_input_tokens, max_output_tokens):
        if any(type(x) is not int or x<=0 for x in (max_input_tokens,max_output_tokens)):
            raise ValueError('invalid token ceilings')
        # Input bound is supplied by caller and is NOT a provider-enforced limit.
        # On unknown usage the reservation remains pending; never retry automatically.
        self.ledger.reserve(call_id,self.price.charge(max_input_tokens,max_output_tokens))
        r=self.provider.generate(instructions=instructions,prompt=prompt,max_output_tokens=max_output_tokens)
        if not isinstance(r,Reply): raise ValueError('invalid response; reservation retained')
        self.ledger.settle(call_id,self.price.charge(r.input_tokens,r.output_tokens))
        if r.model_revision!=self.price.model_revision or r.input_tokens>max_input_tokens or r.output_tokens>max_output_tokens:
            raise ValueError('provider revision or token ceiling mismatch; no usable result')
        if not isinstance(r.text,str) or len(r.text)>8192:
            raise ValueError('invalid output')
        return r

class ResponsesAdapter:
    """Optional injected official SDK client. No client initialization or network by default.
    Client must be configured by operator with retries disabled, approved account and timeout.
    Only text, no tools or stored reasoning. Tested using fake SDK, not live API.
    """
    def __init__(self, client, model_revision):
        self.client,self.model_revision=client,model_revision
    def generate(self, *, instructions, prompt, max_output_tokens):
        r=self.client.responses.create(model=self.model_revision,instructions=instructions,input=prompt,max_output_tokens=max_output_tokens,store=False)
        if r.usage is None: raise ValueError('missing usage; reservation retained')
        # Incomplete output is billed and returned as empty candidate, not retried.
        return Reply(r.output_text if r.status=='completed' else '',r.usage.input_tokens,r.usage.output_tokens,r.model)
