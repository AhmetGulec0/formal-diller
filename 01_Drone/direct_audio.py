"""Model C baseline: direct Turkish speech -> intent and numeric slot (no ASR/text).

Features are compact log-mel/MFCC temporal statistics. The learned heads are
RBF-kernel ridge classifiers with a NumPy-only prediction path. This is an
educational alternative to the proposed frozen-Whisper-encoder architecture;
it does not contain Whisper layers or produce transcripts.
"""
from pathlib import Path
import json
import math
import wave
import numpy as np
from model import structured

SAMPLE_RATE = 16000
N_FFT = 512
FRAME = 400
HOP = 160
MELS = 32
MFCC = 16
BINS = 12


def read_wav(path):
    with wave.open(str(path), "rb") as f:
        if (f.getframerate(), f.getnchannels(), f.getsampwidth()) != (SAMPLE_RATE, 1, 2):
            raise ValueError("16 kHz mono 16-bit PCM WAV required")
        count = f.getnframes()
        if not 0 < count <= 8 * SAMPLE_RATE:
            raise ValueError("Audio must be 0–8 seconds")
        return np.frombuffer(f.readframes(count), dtype="<i2").copy()


def mel_bank():
    mel = lambda f: 2595.0 * np.log10(1.0 + f / 700.0)
    hz = lambda m: 700.0 * (10.0 ** (m / 2595.0) - 1.0)
    bounds = hz(np.linspace(mel(80.0), mel(7600.0), MELS + 2))
    fs = np.arange(N_FFT // 2 + 1) * SAMPLE_RATE / N_FFT
    bank = []
    for left, center, right in zip(bounds, bounds[1:], bounds[2:]):
        row = np.maximum(0, np.minimum((fs - left) / (center - left), (right - fs) / (right - center)))
        bank.append(row / max(row.sum(), 1e-8))
    return np.asarray(bank, dtype=np.float32)

_BANK = mel_bank()
_DCT = np.cos(np.pi / MELS * (np.arange(MELS)[:, None] + 0.5) * np.arange(1, MFCC+1)[None,:]).astype(np.float32)
_WINDOW = np.hanning(FRAME).astype(np.float32)


def _speech_region(samples):
    sig = np.asarray(samples)
    if sig.ndim != 1 or not 0 < len(sig) <= 8 * SAMPLE_RATE:
        raise ValueError("Audio must be mono and 0–8 seconds")
    x = sig.astype(np.float32) / 32768.0 if sig.dtype.kind in 'iu' else sig.astype(np.float32)
    if not np.isfinite(x).all(): raise ValueError("Invalid samples")
    if np.sqrt(np.mean(x*x)) < 0.0003: return None
    # Relative energy gating only removes leading/trailing near-silence.
    block=160
    nblocks=len(x)//block
    if nblocks:
        rms=np.sqrt(np.mean(x[:nblocks*block].reshape(-1,block)**2,axis=1))
        active=np.flatnonzero(rms > max(0.0005,float(rms.max())*0.035))
        if len(active): x=x[max(0,(active[0]-2)*block):min(len(x),(active[-1]+3)*block)]
    if len(x)<FRAME: x=np.pad(x,(0,FRAME-len(x)))
    return x


def _pool(seq, bins):
    """Mean bins retain broad order without requiring identical duration."""
    # Interpolate when a clip contains <bins frames.
    if len(seq)<bins:
        old=np.linspace(0,1,len(seq)); new=np.linspace(0,1,bins)
        seq=np.stack([np.interp(new,old,col) for col in seq.T],axis=1)
    return np.array([part.mean(axis=0) for part in np.array_split(seq,bins)],dtype=np.float32).ravel()


def features(samples):
    x=_speech_region(samples)
    if x is None: return None
    duration=len(x)/SAMPLE_RATE
    x=np.r_[x[:1], x[1:]-0.96*x[:-1]]
    windows=np.lib.stride_tricks.sliding_window_view(x,FRAME)[::HOP]
    power=np.abs(np.fft.rfft(windows*_WINDOW,N_FFT))**2
    mel=np.log(np.maximum(power @ _BANK.T,1e-9)).astype(np.float32)
    ceps=mel @_DCT
    # Acoustic energy independent of global amplitude; preserve spectral shape.
    mel=mel-mel.mean(axis=1,keepdims=True)
    delta=np.gradient(ceps,axis=0) if len(ceps)>1 else np.zeros_like(ceps)
    parts=[_pool(mel,BINS),_pool(ceps,BINS),_pool(delta,6),mel.mean(axis=0),mel.std(axis=0),ceps.mean(axis=0),ceps.std(axis=0),np.array([math.log(duration)],dtype=np.float32)]
    return np.concatenate(parts).astype(np.float32)


def kernel(x,z,gamma):
    sq=np.maximum((x*x).sum(1)[:,None]+(z*z).sum(1)[None,:]-2*x@z.T,0)
    return np.exp(-gamma*sq)


def train_heads(X,labels,slots,ridge=0.08):
    if len(X)!=len(labels) or len(X)!=len(slots):raise ValueError("Mismatched labels")
    mean=X.mean(axis=0); scale=np.maximum(X.std(axis=0),1e-3)
    X=np.clip((X-mean)/scale,-6,6).astype(np.float32)
    label_classes=sorted(set(labels)); slot_classes=sorted(set(slots),key=lambda x:(x is None,x if x is not None else 0))
    Y=np.zeros((len(X),len(label_classes)+len(slot_classes)),np.float32)
    for i,(label,slot) in enumerate(zip(labels,slots)):
        Y[i,label_classes.index(label)]=1
        Y[i,len(label_classes)+slot_classes.index(slot)]=1
    gamma=1.0/X.shape[1]
    K=kernel(X,X,gamma); K.flat[::len(X)+1]+=ridge
    alpha=np.linalg.solve(K,Y).astype(np.float32)
    return DirectAudioModel(X,alpha,mean,scale,gamma,label_classes,slot_classes)


class DirectAudioModel:
    def __init__(self,X,alpha,mean,scale,gamma,labels,slots):
        self.X=X; self.alpha=alpha; self.mean=mean; self.scale=scale; self.gamma=gamma
        self.labels=labels; self.slots=slots
    def save(self, directory):
        directory=Path(directory);directory.mkdir(parents=True,exist_ok=True)
        np.savez_compressed(directory/'model.npz',X=self.X,alpha=self.alpha,mean=self.mean,scale=self.scale)
        (directory/'model.json').write_text(json.dumps({'architecture':'MFCC-logmel/RBF-kernel-ridge direct audio multi-head', 'gamma':self.gamma,'labels':self.labels,'slots':self.slots, 'feature_dim':len(self.mean)},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    @classmethod
    def load(cls,directory):
        directory=Path(directory); meta=json.loads((directory/'model.json').read_text(encoding='utf-8'))
        with np.load(directory/'model.npz',allow_pickle=False) as d:
            return cls(d['X'],d['alpha'],d['mean'],d['scale'],meta['gamma'],meta['labels'],meta['slots'])
    def classify(self,samples,margin_floor=0.07,similarity_floor=0.06):
        f=features(samples)
        if f is None: return dict(label='reddet',slot=None,command={'eylem':'reddet'},reason='silence',intent_margin=0.0,slot_margin=0.0,similarity=0.0)
        v=np.clip((f-self.mean)/self.scale,-6,6)[None,:]
        k=kernel(v,self.X,self.gamma)[0];scores=k@self.alpha
        intent=scores[:len(self.labels)]; slot_scores=scores[len(self.labels):]
        order=np.argsort(-intent); i=int(order[0]); label=self.labels[i]
        margin=float(intent[order[0]]-intent[order[1]]) if len(order)>1 else float(intent[order[0]])
        # Restrict a numeric slot to that intent's supported slot vocabulary.
        allowed = [30,45,90,180] if label.startswith('dön:') else [1,2,3,None] if label=='hız' else [1,2,3,4,5,None] if label=='kalk' else [1,2,3,4,5] if label.startswith(('git:','irtifa:')) else [None]
        valid=[j for j,s in enumerate(self.slots) if s in allowed]; so=sorted(valid,key=lambda j:-slot_scores[j]); value=self.slots[so[0]] if so else None
        slot_margin=float(slot_scores[so[0]]-slot_scores[so[1]]) if len(so)>1 else 1.0
        sim=float(k.max())
        reason=''
        if label=='reddet':reason='reject intent'
        elif sim<similarity_floor:reason='unfamiliar audio'
        elif margin<margin_floor:reason='ambiguous acoustic intent'
        elif len(so)>1 and slot_margin<margin_floor:reason='ambiguous numeric slot'
        command={'eylem':'reddet'} if reason else structured(label,value)
        return dict(label=label,slot=value,command=command,reason=reason,intent_margin=round(margin,6),slot_margin=round(slot_margin,6),similarity=round(sim,6))


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description='Model C: direct synthetic-audio classification; command proposal only, no vehicle connection.')
    p.add_argument('wav');p.add_argument('--model',default=str(Path(__file__).resolve().parent/'direct_audio'))
    a=p.parse_args();print(json.dumps(DirectAudioModel.load(a.model).classify(read_wav(a.wav)),ensure_ascii=False,indent=2))
