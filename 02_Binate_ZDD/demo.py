from pathlib import Path
import csv,json
from itertools import combinations
from zdd_sat import *

BASE=Path(__file__).resolve().parent
def pigeonhole(p,h):
    clauses=[[i*h+j+1 for j in range(h)] for i in range(p)]
    for j in range(h):
        for i,k in combinations(range(p),2):clauses.append([-(i*h+j+1),-(k*h+j+1)])
    return clauses,p*h
def main():
    examples={"XOR":[[1,2],[-1,-2]],"Syntactic-but-independent":[[1,2],[-1,2]],"UNSAT-2":[[1,2],[-1,2],[1,-2],[-1,-2]]}
    profile={k:binate_profile(v,2) for k,v in examples.items()}
    print(json.dumps(profile,ensure_ascii=False,indent=2))
    instances=[("xor",examples["XOR"],2),("contradiction",examples["UNSAT-2"],2),
               ("chain",[[1],[-1,2],[-2,3],[-3,4],[-4]],4),
               ("pigeonhole_3_2",*pigeonhole(3,2)),("pigeonhole_4_3",*pigeonhole(4,3)),
               ("pigeonhole_3_3",*pigeonhole(3,3))]
    rows=[]
    for name,cnf,n in instances:
        for strategy in ["natural","min_product","binate_aware"]:
            for order in ["interleaved","sign_grouped"]:
                r=solve(cnf,n,strategy,order)
                verified=verify_unsat(cnf,n,r["proof"]) if r["status"]=="UNSAT" else eval_cnf(cnf,r["assignment"])
                assert verified
                row={"instance":name,"vars":n,"strategy":strategy,"literal_order":order,"status":r["status"],"verified":verified,
                     "initial_zdd_nodes":r["initial_zdd_nodes"],"peak_zdd_nodes":r["peak_zdd_nodes"],"peak_clauses":r["peak_clauses"],
                     "steps":len(r["trace"]),"elapsed_ms":r["elapsed_ms"]}
                rows.append(row)
                if name=="pigeonhole_3_2" and strategy=="binate_aware" and order=="interleaved":
                    (BASE/"example_unsat_proof.json").write_text(json.dumps({"cnf":cnf,"n":n,"result":r},indent=2))
    (BASE/"binate_profiles.json").write_text(json.dumps(profile,indent=2))
    with (BASE/"benchmark.csv").open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
    print(f"{len(rows)} ölçüm: tamamı model veya ispat ile doğrulandı.")
if __name__=="__main__":main()
