"""NumPy-only regression tests for direct Model C and frozen evaluation evidence."""
import json
import tempfile
import unittest
import wave
from pathlib import Path
import numpy as np
from direct_audio import DirectAudioModel,features,read_wav,train_heads

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'direct_audio'

def load(path):return json.loads(Path(path).read_text(encoding='utf-8'))

class DirectAudioTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.model=DirectAudioModel.load(OUT)
    def test_waveform_contract(self):
        with tempfile.TemporaryDirectory() as d:
            valid=Path(d)/'ok.wav'; invalid=Path(d)/'bad.wav'
            for p,rate in [(valid,16000),(invalid,44100)]:
                with wave.open(str(p),'wb') as f:
                    f.setnchannels(1);f.setsampwidth(2);f.setframerate(rate);f.writeframes(np.zeros(400,dtype='<i2').tobytes())
            self.assertEqual(len(read_wav(valid)),400)
            with self.assertRaises(ValueError):read_wav(invalid)
    def test_silence_refuses(self):
        self.assertEqual(self.model.classify(np.zeros(16000,dtype=np.int16))['command'],{'eylem':'reddet'})
        self.assertIsNone(features(np.zeros(500,dtype=np.float32)))
    def test_features_deterministic(self):
        t=np.arange(16000,dtype=np.float32)/16000;x=.1*np.sin(2*np.pi*470*t)
        a=features(x);b=features(x.copy())
        self.assertEqual(a.shape,(769,));np.testing.assert_array_equal(a,b);self.assertTrue(np.isfinite(a).all())
    def test_actual_head_learning_and_round_trip(self):
        t=np.arange(12000,dtype=np.float32)/16000
        low=[.15*np.sin(2*np.pi*f*t) for f in (300,310,320)];high=[.15*np.sin(2*np.pi*f*t) for f in (1500,1510,1520)]
        X=np.stack([features(x) for x in low+high]); model=train_heads(X,['kalk']*3+['bekle']*3,[3]*3+[None]*3)
        with tempfile.TemporaryDirectory() as d:
            model.save(d);reloaded=DirectAudioModel.load(d)
            self.assertEqual(reloaded.classify(low[0])['command'],{'eylem':'kalk','irtifa':3})
            self.assertEqual(reloaded.classify(high[0])['command'],{'eylem':'bekle'})
    def test_heldout_evidence_and_split(self):
        train=load(OUT/'train_manifest.json');heldout=load(OUT/'heldout_predictions.json');met=load(OUT/'metrics.json');
        self.assertFalse({r['template'] for r in train}&{r['template'] for r in heldout})
        self.assertFalse({r['text'] for r in train}&{r['text'] for r in heldout})
        self.assertFalse({(r['speed'],r['pitch']) for r in train}&{(r['speed'],r['pitch']) for r in heldout})
        self.assertEqual(len(train),met['train_examples']);self.assertEqual(sum(r['expected']==r['predicted'] for r in heldout),met['heldout']['exact'])
    def test_shared_smoke_raw_evidence(self):
        rows=load(OUT/'shared_smoke_predictions.json');self.assertEqual(len(rows),12)
        for row in rows:
            actual=self.model.classify(read_wav(ROOT/'asr_samples'/row['file']))
            self.assertEqual(actual['command'],row['predicted'])
    def test_same_wav_comparison(self):
        p=OUT/'comparison';manifest=load(p/'manifest.json');direct=load(p/'direct_results.json');ab=load(p/'asr_ab_results.json');summary=load(p/'comparison.json')
        self.assertEqual(len(manifest),16);self.assertEqual(len({x['label'] for x in manifest}),16)
        self.assertEqual([r['file'] for r in direct],[r['file'] for r in ab['results']]);self.assertEqual([r['expected'] for r in direct],[r['expected'] for r in ab['results']])
        self.assertEqual(summary['direct_exact'],sum(r['exact'] for r in direct));self.assertEqual(summary['ab_exact'],sum(r['exact_json'] for r in ab['results']))
        for row in direct:
            self.assertEqual(self.model.classify(read_wav(p/row['file']))['command'],row['predicted'])

if __name__=='__main__':unittest.main(verbosity=2)
