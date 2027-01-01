"""Create and compare an exact common, deterministic phrase-disjoint synthetic set.
Model A+B is evaluated using evaluate_asr.run and actual Whisper tiny weights.
No network/vehicle connection; no fitting or threshold tuning in this script.
"""
import argparse
import json
import time
from pathlib import Path
import numpy as np
from data import TEMPLATES
from model import structured
from direct_audio import DirectAudioModel,read_wav
from direct_audio_train import phrase_rows
from generate_asr_samples import TurkishSynth,write_wav
from evaluate_asr import run as evaluate_ab
ROOT=Path(__file__).resolve().parent
OUT=ROOT/'direct_audio'/'comparison'

def generate():
    OUT.mkdir(parents=True,exist_ok=True)
    candidates=phrase_rows('test'); train=phrase_rows('train');train_phrases={r['text'] for r in train};train_templates={r['template'] for r in train}
    rng=np.random.default_rng(2026)
    variants=[(148,62),(176,40)]; synth=TurkishSynth(); manifest=[]
    for i,label in enumerate(sorted(TEMPLATES)):
        pool=[r for r in candidates if r['label']==label]
        row=pool[int(rng.integers(len(pool)))]
        assert row['text'] not in train_phrases and row['template'] not in train_templates
        speed,pitch=variants[i%len(variants)]
        pcm=synth.synth(row['text'],speed=speed,pitch=pitch)
        filename=f"heldout_{i+1:02d}.wav";write_wav(OUT/filename,pcm)
        manifest.append(dict(row,file=filename,expected=structured(label,row['slot']),speed=speed,pitch=pitch,duration_s=round(len(pcm)/16000,3),source='eSpeak-NG Turkish synthetic speech',selection='1 deterministic seeded sample per intent, no train phrase/template overlap'))
    (OUT/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    return manifest

def compare(model_path,threads):
    manifest=generate(); m=DirectAudioModel.load(ROOT/'direct_audio'); predictions=[]
    for row in manifest:
        pcm=read_wav(OUT/row['file']);start=time.perf_counter();pred=m.classify(pcm);ms=(time.perf_counter()-start)*1000
        predictions.append(dict(file=row['file'],text=row['text'],label=row['label'],expected=row['expected'],predicted=pred['command'],exact=pred['command']==row['expected'],raw_label=pred['label'],raw_slot=pred['slot'],intent_margin=pred['intent_margin'],slot_margin=pred['slot_margin'],reason=pred['reason'],pipeline_ms=round(ms,4)))
    (OUT/'direct_results.json').write_text(json.dumps(predictions,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    ab=evaluate_ab(model_path,OUT/'manifest.json',OUT/'asr_ab_results.json',threads)
    ab_by_file={r['file']:r for r in ab['results']}
    rows=[]
    for r in predictions:
        x=ab_by_file[r['file']]
        rows.append(dict(file=r['file'],text=r['text'],label=r['label'],expected=r['expected'],direct_prediction=r['predicted'],direct_exact=r['exact'],direct_ms=r['pipeline_ms'],ab_transcript=x['transcript'],ab_prediction=x['actual'],ab_exact=x['exact_json'],ab_ms=x['asr_and_nlu_ms']))
    direct_exact=sum(r['direct_exact'] for r in rows); ab_exact=sum(r['ab_exact'] for r in rows); neg=[r for r in rows if r['expected']['eylem']=='reddet']
    summary=dict(source='same 16 Turkish eSpeak-NG synthetic WAV files; one seeded template-disjoint phrase per intent, unseen speed/pitch pairs; no human-recorded audio',n=len(rows),train_template_overlap=0,train_phrase_overlap=0,ab_exact=ab_exact,ab_exact_rate=ab_exact/len(rows),ab_median_ms=ab['median_pipeline_ms'],ab_wer=ab['wer'],ab_cer=ab['cer'],ab_false_accepts=ab['false_accepts'],direct_exact=direct_exact,direct_exact_rate=direct_exact/len(rows),direct_median_ms=round(float(np.median([r['direct_ms'] for r in rows])),4),negative_examples=len(neg),direct_false_accepts=sum(r['direct_prediction']['eylem']!='reddet' for r in neg),scope='small stratified synthetic comparison; not a field accuracy measurement; model C acoustic baseline is not frozen Whisper encoder',rows=rows)
    (OUT/'comparison.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in summary.items() if k!='rows'},ensure_ascii=False,indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--whisper-model',required=True);p.add_argument('--threads',type=int,default=4)
    args=p.parse_args();compare(args.whisper_model,args.threads)
