"""Exploratory paired cluster sign-flip statistic; not a confirmatory certificate."""
from collections import Counter
from .lab import require, valid_id

def cluster_test(rows):
    """Rows: (task_id, repository_family, baseline_pass, candidate_pass).
    Assumes independent exchangeable cluster signs under the sharp null. Exact
    one-sided permutation of whole-cluster differences, weighting each task equally.
    """
    totals=Counter(); seen=set(); count=0; wins=losses=0
    for task,family,a,b in rows:
        require(valid_id(task) and valid_id(family) and task not in seen,'invalid or duplicate task')
        require(type(a) is bool and type(b) is bool,'invalid paired status')
        seen.add(task); count+=1
        require(count<=10000,'task limit exceeded')
        totals[family]+=int(b)-int(a)
        wins+=not a and b; losses+=a and not b
    require(count>0,'empty pairs')
    require(len(totals)<=200,'cluster limit exceeded')
    nonzero=[abs(v) for v in totals.values() if v]
    dist=Counter({0:1})
    for v in nonzero:
        nxt=Counter()
        for score,n in dist.items():
            nxt[score+v]+=n; nxt[score-v]+=n
        dist=nxt
    observed=sum(totals.values())
    p=sum(n for s,n in dist.items() if s>=observed)/2**len(nonzero)
    return dict(tasks=count,clusters=len(totals),informative_clusters=len(nonzero),wins=wins,losses=losses,uplift=observed/count,one_sided_p=p,cluster_differences=dict(sorted(totals.items())),certified=False,warning='Exploratory sign-flip test assumes independent exchangeable cluster signs; not a confidence interval or proof of generalization.')

def holm(p_values):
    """Holm adjustment for a prespecified family of comparisons."""
    from math import isfinite
    require(isinstance(p_values,dict) and bool(p_values),'empty comparison family')
    require(all(valid_id(k) and type(v) in (int,float) and isfinite(v) and 0<=v<=1 for k,v in p_values.items()),'invalid p value')
    result={}; prev=0; n=len(p_values)
    for i,(key,p) in enumerate(sorted(p_values.items(),key=lambda x:(x[1],x[0]))):
        prev=min(1,max(prev,(n-i)*p)); result[key]=prev
    return result
