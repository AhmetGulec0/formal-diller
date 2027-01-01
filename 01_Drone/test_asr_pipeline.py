"""No optional ASR/SITL packages needed: data/metric/guard regression only."""
from pathlib import Path
import unittest
import tempfile
import wave
import json
import numpy as np
from evaluate_asr import load_pcm,edit_distance,normalized_word_tokens
from model import TinyEncoder
from drone import Controller
BASE=Path(__file__).resolve().parent
class TestASRPipeline(unittest.TestCase):
    def test_pcm_and_manifest(self):
        rows=json.loads((BASE/"asr_samples"/"manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(len(rows),12)
        for row in rows:
            pcm=load_pcm(BASE/"asr_samples"/row["file"])
            self.assertTrue(0<len(pcm)<=16000*8)
            self.assertEqual(pcm.dtype,np.float32)
            self.assertLessEqual(abs(pcm).max(),1)
            self.assertGreater(abs(pcm).max(),.001)
    def test_invalid_wav_format(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"bad.wav"
            with wave.open(str(p),"wb") as f:
                f.setnchannels(1);f.setsampwidth(2);f.setframerate(8000);f.writeframes(b"\0"*100)
            with self.assertRaises(ValueError):load_pcm(p)
    def test_word_metric(self):
        self.assertEqual(normalized_word_tokens("İKİ metre!"),["iki","metre"])
        self.assertEqual(edit_distance("iki metre ileri git".split(),"iki metre git".split()),1)
    def test_audio_requires_written_confirm(self):
        c=Controller(TinyEncoder.load(BASE/"tiny_model"))
        c.arm_manual();c.handle("üç metreye kalk");c.handle("onayla")
        self.assertEqual(c.handle("Bekle.",audio=True)["durum"],"onay bekliyor")
        self.assertEqual(c.handle("onayla",audio=True)["durum"],"reddedildi")
        self.assertEqual(c.handle("onayla")["durum"],"uygulandı")
if __name__=="__main__":unittest.main(verbosity=2)
