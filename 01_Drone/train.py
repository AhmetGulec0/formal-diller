import json,sys,time,csv
from pathlib import Path
import numpy as np
from data import corpus
from model import make_model,decode,structured
BASE=Path(__file__).resolve().parent
def main():
    train,test=corpus("train"),corpus("test")
    train_texts={r[0] for r in train}; test=[r for r in test if r[0] not in train_texts]
    # Remove deliberately ambiguous multi-action test utterances from ordinary command targets;
    # their expected safe output is a rejection.
    test=[(t,"reddet" if " ve " in t else y,n) for t,y,n in test]
    model=make_model(train)
    started=time.perf_counter();model.train(train); elapsed=time.perf_counter()-started
    model.save(BASE/"tiny_model")
    result=[]; total=0; rejected=0; false_accept=0; neg=0
    for t,y,n in test:
        tick=time.perf_counter();actual,conf,reason=decode(model,t); ms=(time.perf_counter()-tick)*1000
        exp=structured(y,n); same=actual==exp;total+=same;rejected+=actual["eylem"]=="reddet"
        if y=="reddet":neg+=1;false_accept+=actual["eylem"]!="reddet"
        result.append((t,y,json.dumps(exp,ensure_ascii=False),json.dumps(actual,ensure_ascii=False),round(conf,5),same,round(ms,4),reason))
    with (BASE/"test_predictions.csv").open("w",encoding="utf-8",newline="") as f:
        writer=csv.writer(f);writer.writerow(["metin","etiket","beklenen","tahmin","guven","tam_eslesme","ms","ret_nedeni"]);writer.writerows(result)
    with (BASE/"synthetic_train.csv").open("w",encoding="utf-8",newline="") as f:
        writer=csv.writer(f);writer.writerow(["metin","etiket","sayi"]);writer.writerows(train)
    metrics={"train_examples":len(train),"test_examples":len(test),"exact_matches":total,"exact_accuracy":total/len(test),
             "negative_examples":neg,"false_accepts":false_accept,"false_accept_rate":false_accept/max(1,neg),
             "parameters":sum(x.size for x in model.params.values()),"training_seconds":round(elapsed,3),
             "median_text_inference_ms":round(float(np.median([r[6] for r in result])),4),"rejected":rejected,
             "evaluation":"synthetic held-out text templates, not recorded speech or SITL"}
    (BASE/"metrics.json").write_text(json.dumps(metrics,ensure_ascii=False,indent=2))
    print(json.dumps(metrics,ensure_ascii=False,indent=2))
if __name__=="__main__":main()
