"""Generate synthetic eSpeak-NG Turkish audio, train and evaluate Model C.
No training WAV collection is distributed; regenerate deterministically.
"""
import hashlib
import json
import time
from pathlib import Path
import numpy as np
from data import TEMPLATES, NUM_WORDS
from model import structured
from direct_audio import DirectAudioModel, features, train_heads, read_wav
from generate_asr_samples import TurkishSynth

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'direct_audio'
SEED=210

def phrase_rows(split):
    out=[]
    for label,pair in TEMPLATES.items():
        templates=pair[split=='test']
        values=[30,45,90,180] if label.startswith('dön:') else [1,2,3] if label=='hız' else [1,2,3,4,5]
        for template in templates:
            nums=values if '{n}' in template else [None]
            for value in nums:
                text=template.format(n=NUM_WORDS[value]) if value is not None else template
                # Combined commands are never valid motion proposals.
                expected_label,expected_value=('reddet',None) if ' ve ' in text else (label,value)
                out.append({'text':text,'template':template,'label':expected_label,'slot':expected_value})
    return out

def generate(synth, rows, variants):
    result=[]; feats=[]
    for row in rows:
        for speed,pitch in variants:
            pcm=synth.synth(row['text'],speed=speed,pitch=pitch)
            f=features(pcm)
            if f is None: raise RuntimeError('Empty synthesis: '+row['text'])
            feats.append(f); result.append(dict(row,speed=speed,pitch=pitch))
    return np.stack(feats),result

def digest(rows):
    return hashlib.sha256(json.dumps(rows,ensure_ascii=False,sort_keys=True).encode()).hexdigest()

def eval_synthetic(model,synth,rows,variants):
    predictions=[]
    for row in rows:
        expected=structured(row['label'],row['slot'])
        for speed,pitch in variants:
            pcm=synth.synth(row['text'],speed=speed,pitch=pitch)
            start=time.perf_counter();pred=model.classify(pcm); elapsed=(time.perf_counter()-start)*1000
            predictions.append(dict(row,speed=speed,pitch=pitch,expected=expected,predicted=pred['command'],raw_label=pred['label'],raw_slot=pred['slot'],intent_margin=pred['intent_margin'],slot_margin=pred['slot_margin'],similarity=pred['similarity'],reason=pred['reason'],latency_ms=round(elapsed,3)))
    return predictions

def summarize(predictions):
    n=len(predictions); correct=sum(p['expected']==p['predicted'] for p in predictions);raw_intent=sum(p['raw_label']==p['label'] for p in predictions)
    neg=[p for p in predictions if p['expected']['eylem']=='reddet']; pos=[p for p in predictions if p['expected']['eylem']!='reddet']
    return dict(n=n,exact=correct,exact_rate=round(correct/n,6),raw_intent_correct=raw_intent,raw_intent_rate=round(raw_intent/n,6),true_reject=sum(p['predicted']['eylem']=='reddet' for p in neg),negative_examples=len(neg),false_accept=sum(p['predicted']['eylem']!='reddet' for p in neg),accepted_positive=sum(p['predicted']['eylem']!='reddet' for p in pos),positive_examples=len(pos),median_latency_ms=round(float(np.median([p['latency_ms'] for p in predictions])),3))

if __name__=='__main__':
    OUT.mkdir(exist_ok=True)
    train=phrase_rows('train');test=phrase_rows('test')
    assert not set(x['template'] for x in train)&set(x['template'] for x in test)
    assert not set(x['text'] for x in train)&set(x['text'] for x in test)
    synth=TurkishSynth();t=time.perf_counter()
    train_variants=[(138,44),(162,56)]
    test_variants=[(148,62),(176,40)]
    X,rows=generate(synth,train,train_variants)
    m=train_heads(X,[x['label'] for x in rows],[x['slot'] for x in rows]);train_s=time.perf_counter()-t
    m.save(OUT)
    preds=eval_synthetic(m,synth,test,test_variants)
    result={'architecture':'MFCC + log-mel / RBF kernel ridge intent & numeric-slot heads; not Whisper encoder', 'source':'eSpeak-NG tr synthetic speech only', 'train_phrases':len(train),'test_phrases':len(test),'train_templates':len(set(x['template'] for x in train)),'test_templates':len(set(x['template'] for x in test)),'train_examples':len(rows),'train_variants':train_variants,'test_variants':test_variants,'phrase_template_overlap':0,'phrase_text_overlap':0,'train_manifest_hash':digest(rows),'train_seconds':round(train_s,3),'feature_dim':X.shape[1],'support_examples':len(m.X),'learned_head_weights':m.alpha.size,'heldout':summarize(preds)}
    (OUT/'heldout_predictions.json').write_text(json.dumps(preds,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    (OUT/'train_manifest.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    # Compare against the ASR smoke set when present. Some smoke phrases may be train phrases.
    manifest=ROOT/'asr_samples'/'manifest.json'
    if manifest.is_file():
        smoke=[];train_texts={x['text'] for x in train}
        for item in json.loads(manifest.read_text(encoding='utf-8')):
            pcm=read_wav(manifest.parent/item['file']);start=time.perf_counter();p=m.classify(pcm);elapsed=(time.perf_counter()-start)*1000
            smoke.append(dict(file=item['file'],text=item['text'],label=item['label'],expected=item['expected'],predicted=p['command'],raw_label=p['label'],raw_slot=p['slot'],reason=p['reason'],shared_with_train=item['text'] in train_texts,latency_ms=round(elapsed,3)))
        result['shared_smoke']={**summarize(smoke),'train_phrase_overlap':sum(x['shared_with_train'] for x in smoke),'warning':'Common smoke set, not held-out; not equivalent to template-disjoint test.'}
        (OUT/'shared_smoke_predictions.json').write_text(json.dumps(smoke,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    (OUT/'metrics.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False,indent=2))
