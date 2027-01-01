"""Educational ZDD clause-family SAT solver and semantic binate analysis.
Resolution is explicitly enumerated; this is NOT a compressed proof system.
"""
from itertools import product,combinations
from dataclasses import dataclass
import json,time

def clause(c):return frozenset(c)
def taut(c):return any(-lit in c for lit in c)
def canonical(c):return tuple(sorted(c,key=lambda l:(abs(l),l<0)))
def canonical_family(f):return sorted((canonical(c) for c in f),key=lambda c:(len(c),c))
def normalize(cnf,n):
    if not isinstance(n,int) or n<0:raise ValueError("invalid variable count")
    f=set()
    for c in cnf:
        c=clause(c)
        if any(not isinstance(l,int) or isinstance(l,bool) or l==0 or abs(l)>n for l in c):raise ValueError("invalid literal")
        if not taut(c):f.add(c)
    return f

class ZDD:
    """0 = empty family, 1 = family containing only the empty set."""
    def __init__(self,order):
        if len(set(order))!=len(order):raise ValueError("duplicate literals")
        self.rank={lit:i for i,lit in enumerate(order)}
        self.nodes={};self.unique={}
    def mk(self,literal,hi,lo):
        if hi==0:return lo # zero suppression, not BDD reduction
        key=(literal,hi,lo)
        if key not in self.unique:
            i=len(self.nodes)+2;self.unique[key]=i;self.nodes[i]=key
        return self.unique[key]
    def build(self,family):
        f=frozenset(map(frozenset,family))
        memo={}
        def rec(s):
            if not s:return 0
            if s==frozenset({frozenset()}):return 1
            if s in memo:return memo[s]
            lit=min((x for c in s for x in c),key=self.rank.__getitem__)
            hi=frozenset(c-{lit} for c in s if lit in c)
            lo=frozenset(c for c in s if lit not in c)
            result=self.mk(lit,rec(hi),rec(lo));memo[s]=result;return result
        return rec(f)
    def family(self,root):
        memo={0:set(),1:{frozenset()}}
        def rec(i):
            if i in memo:return memo[i]
            lit,hi,lo=self.nodes[i]
            memo[i]={c|{lit} for c in rec(hi)}|rec(lo);return memo[i]
        return rec(root).copy()
    def size(self,root):
        seen=set()
        def visit(i):
            if i<2 or i in seen:return
            seen.add(i);_,hi,lo=self.nodes[i];visit(hi);visit(lo)
        visit(root);return len(seen)
    def union(self,a,b):
        """Canonical recursive family union, no explicit expansion."""
        memo={}
        def rec(x,y):
            if x==0 or x==y:return y
            if y==0:return x
            key=tuple(sorted((x,y)))
            if key in memo:return memo[key]
            rank=lambda i:len(self.rank) if i==1 else self.rank[self.nodes[i][0]]
            if rank(x)==rank(y):
                l,h1,l1=self.nodes[x];_,h2,l2=self.nodes[y];z=self.mk(l,rec(h1,h2),rec(l1,l2))
            elif rank(x)<rank(y):
                l,h,lo=self.nodes[x];z=self.mk(l,h,rec(lo,y))
            else:
                l,h,lo=self.nodes[y];z=self.mk(l,h,rec(x,lo))
            memo[key]=z;return z
        return rec(a,b)

def eval_cnf(cnf,assignment):
    return all(any(assignment[abs(l)]==(l>0) for l in c) for c in cnf)

def brute_sat(cnf,n):
    for bits in product([False,True],repeat=n):
        a=dict(zip(range(1,n+1),bits))
        if eval_cnf(cnf,a):return a
    return None

def binate_profile(cnf,n):
    """Semantic monotonicity from the 0/1 cofactors, with witnesses in both directions."""
    cnf=normalize(cnf,n);out={}
    for var in range(1,n+1):
        others=[v for v in range(1,n+1) if v!=var];rise=fall=None
        for bits in product([False,True],repeat=len(others)):
            a=dict(zip(others,bits))
            v0=eval_cnf(cnf,{**a,var:False});v1=eval_cnf(cnf,{**a,var:True})
            if not v0 and v1 and rise is None:rise=a.copy()
            if v0 and not v1 and fall is None:fall=a.copy()
            if rise is not None and fall is not None:break
        kind="binate" if rise is not None and fall is not None else "positive_unate" if rise is not None else "negative_unate" if fall is not None else "independent"
        out[var]={"kind":kind,"rise_witness":rise,"fall_witness":fall,"syntactic_both_signs":any(var in c for c in cnf) and any(-var in c for c in cnf)}
    return out

def split(f,v):
    pos=[c for c in f if v in c];neg=[c for c in f if -v in c];other=f-set(pos)-set(neg)
    return pos,neg,other

def resolvent(p,q,v):
    assert v in p and -v in q
    return (p-{v})|(q-{-v})

def candidates(f,v):
    pos,neg,other=split(f,v)
    return {r for p in pos for q in neg if not taut(r:=resolvent(p,q,v))}-other

def choose(f,strategy):
    variables=sorted({abs(l) for c in f for l in c})
    if strategy=="natural":return variables[0]
    def cost(v):
        p,q,other=split(f,v)
        if strategy=="min_product":return (len(p)*len(q),v)
        # Pure literals need no resolution. Among binate variables estimate
        # distinct non-tautological new clauses and net family size.
        if strategy=="binate_aware":return (bool(p and q),len(candidates(f,v))-len(p)-len(q),len(p)*len(q),v)
        raise ValueError("unknown strategy")
    return min(variables,key=cost)

def order_for(n,style):
    if style=="interleaved":return [l for v in range(1,n+1) for l in (v,-v)]
    if style=="sign_grouped":return list(range(1,n+1))+list(range(-1,-n-1,-1))
    raise ValueError("unknown literal order")

def solve(cnf,n,strategy="binate_aware",literal_order="interleaved"):
    original=normalize(cnf,n);manager=ZDD(order_for(n,literal_order))
    root=manager.build(original);known={frozenset(c):i+1 for i,c in enumerate(canonical_family(original))}
    proof={"inputs":[list(c) for c in canonical_family(original)],"steps":[],"final":None}
    peak_nodes=manager.size(root);peak_clauses=len(original);trace=[];history=[];started=time.perf_counter()
    while True:
        f=manager.family(root)
        if frozenset() in f:
            proof["final"]=known[frozenset()]
            result={"status":"UNSAT","assignment":None,"proof":proof}
            break
        if not f:
            assignment={v:False for v in range(1,n+1)}
            for var,removed in reversed(history):
                for val in [False,True]:
                    assignment[var]=val
                    if eval_cnf(removed,assignment):break
                else:raise AssertionError("model reconstruction")
            assert eval_cnf(original,assignment)
            result={"status":"SAT","assignment":assignment,"proof":None}
            break
        var=choose(f,strategy);pos,neg,other=split(f,var)
        history.append((var,set(pos+neg)))
        new=set(other);count=0
        for p in sorted(pos,key=canonical):
            for q in sorted(neg,key=canonical):
                r=resolvent(p,q,var)
                if taut(r):continue
                count+=1
                if r not in known:
                    rid=len(known)+1;known[r]=rid
                    proof["steps"].append({"id":rid,"parents":[known[p],known[q]],"pivot":var,"clause":list(canonical(r))})
                new.add(r)
        # Subsumption is satisfiability preserving; proof DAG retains every parent.
        minimal=set()
        for c in sorted(new,key=lambda c:(len(c),canonical(c))):
            if not any(d<=c for d in minimal):minimal.add(c)
        kept=manager.build(other & minimal);added=manager.build(minimal-other)
        root=manager.union(kept,added)
        nodes=manager.size(root);peak_nodes=max(peak_nodes,nodes);peak_clauses=max(peak_clauses,len(minimal))
        trace.append({"variable":var,"positive":len(pos),"negative":len(neg),"non_taut_resolutions":count,
                      "before_clauses":len(f),"after_clauses":len(minimal),"after_zdd_nodes":nodes})
    result.update({"strategy":strategy,"literal_order":literal_order,"initial_zdd_nodes":manager.size(manager.build(original)),
                   "peak_zdd_nodes":peak_nodes,"peak_clauses":peak_clauses,"elapsed_ms":round((time.perf_counter()-started)*1000,4),"trace":trace})
    return result

def verify_unsat(cnf,n,proof):
    """Independent explicit resolution checker; accepts only a derived/input empty clause."""
    try:
        if [list(c) for c in canonical_family(normalize(cnf,n))]!=proof["inputs"]:return False
        table={i+1:clause(c) for i,c in enumerate(proof["inputs"])}
        for step in proof["steps"]:
            i,pair,v,claimed=step["id"],step["parents"],step["pivot"],clause(step["clause"])
            if i in table or i!=len(table)+1 or len(pair)!=2 or not 1<=v<=n:return False
            p,q=(table[j] for j in pair)
            if v not in p or -v not in q:return False
            expected=(p-{v})|(q-{-v})
            if taut(expected) or expected!=claimed:return False
            table[i]=expected
        return table[proof["final"]]==frozenset()
    except (KeyError,TypeError,ValueError,IndexError):return False
