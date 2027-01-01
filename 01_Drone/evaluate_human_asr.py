"""Independent evaluation of licensed human Turkish command WAVs (not training).
No third-party audio is bundled. Use --fetch-missing explicitly to retrieve the
fixed Kaggle file list and verify every SHA-256 before real Whisper inference.
"""
from pathlib import Path
import argparse
import hashlib
import json
import statistics
import time
import urllib.parse
import urllib.request
from evaluate_asr import OfflineWhisper,load_pcm,edit_distance,normalized_word_tokens
from model import TinyEncoder,decode

BASE=Path(__file__).resolve().parent
MODEL_SHA="be07e048e1e599ad46341c8d2a135645097a538221678b7acdd1b1919c6e1b21"
KAGGLE_BASE="https://www.kaggle.com/api/v1/datasets/download/muratkurtkaya/turkish-speech-command-dataset/"
def retrieve(row,p):
    url=KAGGLE_BASE+urllib.parse.quote(row["dataset_path"],safe="")
    with urllib.request.urlopen(url,timeout=20) as r:
        data=r.read(50000)
    if hashlib.sha256(data).hexdigest()!=row["sha256"]:
        raise ValueError("Wrong downloaded sample digest: "+row["file"])
    p.write_bytes(data)

def run(model_path,manifest_path,audio_dir,output,fetch_missing=False,threads=4):
    model_path=Path(model_path)
    if hashlib.sha256(model_path.read_bytes()).hexdigest()!=MODEL_SHA:
        raise ValueError("Expected exact multilingual Whisper tiny weights")
    manifest=json.loads(Path(manifest_path).read_text(encoding="utf-8"))
    audio_dir=Path(audio_dir);audio_dir.mkdir(parents=True,exist_ok=True)
    asr=OfflineWhisper(model_path,threads)
    nlu=TinyEncoder.load(BASE/"tiny_model")
    results=[]
    for row in manifest["samples"]:
        if not row.get("retrieved",True):continue
        p=audio_dir/row["file"]
        if not p.is_file():
            if not fetch_missing:raise FileNotFoundError(p)
            retrieve(row,p)
        if hashlib.sha256(p.read_bytes()).hexdigest()!=row["sha256"]:
            raise ValueError("Audio digest mismatch: "+row["file"])
        load_pcm(p)
        start=time.perf_counter()
        text=asr.transcribe(p)
        asr_ms=(time.perf_counter()-start)*1000
        actual,confidence,reason=decode(nlu,text)
        ref,hyp=normalized_word_tokens(row["text"]),normalized_word_tokens(text)
        results.append({**row,"transcript":text,"actual":actual,
                        "exact_json":actual==row["expected"],
                        "correct_transcript":ref==hyp,"intent_confidence":round(confidence,5),
                        "asr_ms":round(asr_ms,2),"wer_edits":edit_distance(ref,hyp),
                        "reference_words":len(ref),"reason":reason})
        print(row["file"],repr(text),actual,flush=True)
    negatives=[r for r in results if r["expected"]["eylem"]=="reddet"]
    positives=[r for r in results if r["expected"]["eylem"]!="reddet"]
    report={"source":manifest["source"],"data_license":manifest["license"],"version":manifest["version"],
            "selection":manifest["selection"],"planned_examples":len(manifest["samples"]),
            "examples":len(results),"positive_examples":len(positives),"negative_examples":len(negatives),
            "positive_exact_json":sum(r["exact_json"] for r in positives),
            "negative_rejections":sum(r["exact_json"] for r in negatives),
            "false_accepts":sum(r["actual"]["eylem"]!="reddet" for r in negatives),
            "exact_matches":sum(r["exact_json"] for r in results),
            "exact_accuracy":sum(r["exact_json"] for r in results)/max(1,len(results)),
            "correct_transcripts":sum(r["correct_transcript"] for r in results),
            "wer":sum(r["wer_edits"] for r in results)/max(1,sum(r["reference_words"] for r in results)),
            "median_asr_ms":round(statistics.median(r["asr_ms"] for r in results),2),
            "model_sha256":MODEL_SHA,"asr":"Whisper tiny, multilingual pretrained CPU; language tr, no prompt, no fine-tune",
            "evaluation":"isolated human words from public corpus; not participant recordings of this course; no flight or parameterized phrase evaluation",
            "results":results}
    Path(output).write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({k:v for k,v in report.items() if k!="results"},ensure_ascii=False,indent=2))
    return report

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--whisper-model",required=True)
    p.add_argument("--manifest",default=str(BASE/"human_command_manifest.json"))
    p.add_argument("--audio-dir",required=True)
    p.add_argument("--output",default=str(BASE/"human_asr_results.json"))
    p.add_argument("--fetch-missing",action="store_true")
    p.add_argument("--threads",default=4,type=int)
    a=p.parse_args()
    run(a.whisper_model,a.manifest,a.audio_dir,a.output,a.fetch_missing,a.threads)
