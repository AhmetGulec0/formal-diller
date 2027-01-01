"""Run real offline Whisper tiny inference and measure ASR + intent on a labeled WAV corpus."""
import argparse
from pathlib import Path
import hashlib
import json
import statistics
import time
import wave
import re
import numpy as np
from model import TinyEncoder, decode, norm

BASE=Path(__file__).resolve().parent
def load_pcm(path):
    with wave.open(str(path),"rb") as f:
        if (f.getframerate(),f.getnchannels(),f.getsampwidth())!=(16000,1,2):
            raise ValueError("16 kHz, mono, int16 PCM WAV required")
        if not 0 < f.getnframes() <= 16000*8:
            raise ValueError("0–8 second WAV required")
        return np.frombuffer(f.readframes(f.getnframes()),dtype="<i2").astype(np.float32)/32768

DOMAIN_PROMPT="Türkçe drone uçuş komutları ve ölçü birimleri. İrtifa, metre, derece, kalkış, iniş, sağ, sol, ileri, geri, bekleme, onay, iptal."

class OfflineWhisper:
    def __init__(self, model_path,threads=4,domain_prompt=False):
        from pywhispercpp.model import Model
        p=Path(model_path).resolve()
        if not p.is_file():
            raise FileNotFoundError(p)
        self.model=Model(str(p),language="tr",n_threads=threads,
                         no_context=True,print_progress=False,
                         print_realtime=False,print_timestamps=False,temperature=0.0,
                         redirect_whispercpp_logs_to=None,
                         context_params={"use_gpu":False},
                         **({"initial_prompt":DOMAIN_PROMPT} if domain_prompt else {}))
    def transcribe(self,path):
        return " ".join(s.text.strip() for s in self.model.transcribe(load_pcm(path)) if s.text.strip())

def edit_distance(a,b):
    row=list(range(len(b)+1))
    for i,x in enumerate(a,1):
        nxt=[i]
        for j,y in enumerate(b,1):
            nxt.append(min(row[j]+1,nxt[-1]+1,row[j-1]+(x!=y)))
        row=nxt
    return row[-1]
def normalized_word_tokens(s):
    return re.findall(r"[a-zçğıöşü]+|[0-9]+",norm(s))

def run(model_path,manifest_path,out_path,threads,domain_prompt=False):
    manifest_path=Path(manifest_path)
    rows=json.loads(manifest_path.read_text(encoding="utf-8"))
    asr=OfflineWhisper(model_path,threads,domain_prompt)
    small=TinyEncoder.load(BASE/"tiny_model")
    results=[]
    words=edits=chars=char_edits=0
    for row in rows:
        tic=time.perf_counter()
        hypothesis=asr.transcribe(manifest_path.parent/row["file"])
        asr_ms=(time.perf_counter()-tic)*1000
        tic=time.perf_counter()
        actual,conf,reason=decode(small,hypothesis)
        total_ms=asr_ms+(time.perf_counter()-tic)*1000
        a,b=normalized_word_tokens(row["text"]),normalized_word_tokens(hypothesis)
        edits+=edit_distance(a,b); words+=len(a)
        x,y=" ".join(a)," ".join(b)
        char_edits+=edit_distance(x,y); chars+=len(x)
        results.append({**row,"transcript":hypothesis,"actual":actual,"intent_confidence":round(conf,5),
                        "exact_json":row["expected"]==actual,"wer_edits":edit_distance(a,b),
                        "reference_words":len(a),"asr_ms":round(asr_ms,2),
                        "asr_and_nlu_ms":round(total_ms,2),"reason":reason})
    negatives=[r for r in results if r["expected"]["eylem"]=="reddet"]
    report={"asr":"Whisper tiny multilingual pretrained (pywhispercpp), CPU only, no fine-tuning",
            "initial_prompt":DOMAIN_PROMPT if domain_prompt else None,
            "model_sha256":hashlib.sha256(Path(model_path).read_bytes()).hexdigest(),
            "dataset":str(manifest_path.name),
            "evaluation":"synthetic Turkish eSpeak-NG speech, not human or training corpus",
            "examples":len(results),"exact_matches":sum(r["exact_json"] for r in results),
            "exact_accuracy":sum(r["exact_json"] for r in results)/len(results),
            "wer":edits/max(1,words),"cer":char_edits/max(1,chars),
            "negative_examples":len(negatives),
            "false_accepts":sum(r["actual"]["eylem"]!="reddet" for r in negatives),
            "median_asr_ms":round(statistics.median(r["asr_ms"] for r in results),2),
            "median_pipeline_ms":round(statistics.median(r["asr_and_nlu_ms"] for r in results),2),
            "results":results}
    Path(out_path).write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({k:v for k,v in report.items() if k!="results"},ensure_ascii=False,indent=2))
    for row in results:
        print(row["file"],row["text"],"=>",repr(row["transcript"]),row["actual"],"PASS" if row["exact_json"] else "FAIL")
    return report

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--whisper-model",required=True)
    p.add_argument("--manifest",default=str(BASE/"asr_samples"/"manifest.json"))
    p.add_argument("--output",default=str(BASE/"asr_results.json"))
    p.add_argument("--threads",type=int,default=4)
    p.add_argument("--domain-prompt",action="store_true")
    a=p.parse_args()
    run(a.whisper_model,a.manifest,a.output,a.threads,a.domain_prompt)
