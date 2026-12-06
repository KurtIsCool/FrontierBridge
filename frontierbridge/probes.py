"""Original small repair probes. Not representative software-engineering benchmarks."""
from dataclasses import dataclass
from .expression import compile_expression
from .lab import digest

@dataclass(frozen=True)
class Probe:
    task_id: str
    specification: str
    arguments: tuple
    buggy: str
    cases: tuple  # (label, arguments, expected) — never included in provider prompt
    def prompt(self):
        return f'{self.specification}\nVariables: {", ".join(self.arguments)}\nBuggy expression: {self.buggy}\nReturn only one corrected arithmetic/boolean/conditional expression; no function calls.'
    @property
    def evaluator_digest(self):
        return digest({'version':'bounded-expression-v1','task':self.task_id,'cases':self.cases,'arguments':self.arguments})

PROBES=(
 Probe('clamp','Clamp x to the inclusive interval lo..hi; assume lo <= hi.',('x','lo','hi'),'lo if x < lo else x',(('lower',(-4,0,5),0),('inside',(3,0,5),3),('upper',(9,0,5),5),('boundary',(5,0,5),5))),
 Probe('ceil-div','Return ceil(n / d) for integer n >= 0 and d > 0.',('n','d'),'n // d',(('exact',(6,3),2),('remainder',(7,3),3),('zero',(0,3),0),('small',(1,5),1))),
 Probe('overlap','True if two half-open nonempty intervals [a,b), [c,d) intersect.',('a','b','c','d'),'a <= d and c <= b',(('disjoint',(0,2,4,6),False),('touch',(0,2,2,5),False),('inside',(0,6,2,4),True),('cross',(1,5,3,7),True))),
 Probe('discount','Subtract a fixed nonnegative discount from nonnegative price, never below zero.',('price','discount'),'price-discount',(('regular',(100,20),80),('exceeds',(20,100),0),('equal',(5,5),0),('zero',(0,0),0))),
 Probe('sign','Return -1, 0 or 1 according to sign of x.',('x',),'1 if x >= 0 else -1',(('negative',(-1,),-1),('zero',(0,),0),('positive',(2,),1))),
 Probe('wrap','Return integer x wrapped into 0..size-1, size > 0.',('x','size'),'x if x < size else x-size',(('normal',(2,5),2),('negative',(-1,5),4),('multiple',(10,5),0),('large',(17,5),2))),
)
# Hand-authored fixtures. They verify plumbing, never estimate model performance.
FIXES={'clamp':'lo if x < lo else (hi if x > hi else x)','ceil-div':'(n+d-1)//d','overlap':'a < d and c < b','discount':'0 if price < discount else price-discount','sign':'-1 if x < 0 else (1 if x > 0 else 0)','wrap':'x % size'}

def assess(probe, expression):
    try: fn=compile_expression(expression,probe.arguments)
    except ValueError:
        return {'status':'fail','diagnosis':['invalid_submission'],'checks':[]}
    checks=[]
    for label,args,expected in probe.cases:
        try:
            actual=fn(dict(zip(probe.arguments,args)))
            passed=type(actual) is type(expected) and actual==expected
            error=None
        except (ValueError,ArithmeticError): passed=False; error='domain_or_arithmetic_error'
        checks.append({'case':label,'passed':passed,'error':error})
    failed=[x for x in checks if not x['passed']]
    diagnosis=[]
    if failed: diagnosis.append('behavior_mismatch')
    if any(x['error'] for x in failed): diagnosis.append('execution_error')
    if any(x['case'] in ('boundary','zero','touch','exceeds','negative','remainder','small','multiple','large') for x in failed): diagnosis.append('edge_case_failure')
    return {'status':'fail' if failed else 'pass','diagnosis':diagnosis,'checks':checks}
