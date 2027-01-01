"""Generate a reproducible offline synthetic Turkish ASR regression corpus.
Requires espeakng-loader and SciPy; no voices are recorded or downloaded at runtime.
"""
import ctypes
import json
import math
import wave
from pathlib import Path
import numpy as np
from scipy.signal import resample_poly

class TurkishSynth:
    def __init__(self):
        import espeakng_loader
        self.lib = espeakng_loader.load_library()
        if self.lib is None:
            raise RuntimeError("eSpeak-NG shared library could not be loaded")
        lib = self.lib
        lib.espeak_Initialize.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_char_p, ctypes.c_int]
        lib.espeak_Initialize.restype = ctypes.c_int
        self.rate = lib.espeak_Initialize(2, 0, str(Path(espeakng_loader.get_data_path()).parent).encode(), 0)
        if self.rate <= 0:
            raise RuntimeError("eSpeak-NG initialization failed")
        lib.espeak_SetVoiceByName.argtypes = [ctypes.c_char_p]
        lib.espeak_SetVoiceByName.restype = ctypes.c_int
        lib.espeak_SetParameter.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_int]
        lib.espeak_SetParameter.restype = ctypes.c_int
        self.callback_type = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.POINTER(ctypes.c_short), ctypes.c_int, ctypes.c_void_p)
        lib.espeak_SetSynthCallback.argtypes = [self.callback_type]
        lib.espeak_Synth.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_uint, ctypes.c_int, ctypes.c_uint, ctypes.c_uint, ctypes.c_void_p, ctypes.c_void_p]
        lib.espeak_Synth.restype = ctypes.c_int
        lib.espeak_Synchronize.argtypes = []
        lib.espeak_Synchronize.restype = ctypes.c_int
        self.chunks = []
        def callback(data, size, _):
            if data and size > 0:
                self.chunks.append(np.ctypeslib.as_array(data, shape=(size,)).copy())
            return 0
        self.callback = self.callback_type(callback)
        lib.espeak_SetSynthCallback(self.callback)
    def synth(self, text, speed=150, pitch=50, voice="tr"):
        """Return 16 kHz PCM int16 samples: offline robotic speech, not human speech."""
        if self.lib.espeak_SetVoiceByName(voice.encode()) != 0:
            raise ValueError("Unknown eSpeak voice: " + voice)
        self.lib.espeak_SetParameter(1, int(speed), 0)
        self.lib.espeak_SetParameter(3, int(pitch), 0)
        self.chunks = []
        payload = text.encode("utf-8") + b"\0"
        rc = self.lib.espeak_Synth(payload, len(payload), 0, 1, 0, 1, None, None)
        self.lib.espeak_Synchronize()
        if rc != 0 or not self.chunks:
            raise RuntimeError("eSpeak-NG synthesis failed")
        pcm = np.concatenate(self.chunks).astype(np.float32)
        g = math.gcd(self.rate, 16000)
        pcm = resample_poly(pcm, 16000 // g, self.rate // g)
        return np.clip(pcm, -32768, 32767).astype("<i2")

def write_wav(path, pcm):
    with wave.open(str(path), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(16000)
        f.writeframes(pcm.astype("<i2").tobytes())

if __name__ == "__main__":
    import argparse
    from model import structured
    p = argparse.ArgumentParser()
    p.add_argument("--directory", default=str(Path(__file__).resolve().parent/"asr_samples"))
    args = p.parse_args()
    target = Path(args.directory)
    target.mkdir(parents=True, exist_ok=True)
    examples = [
        ("üç metreye kalk","kalk",3),
        ("onayla","onay",None),
        ("iki metre ileri git","git:ileri",2),
        ("üç metre sola kay","git:sol",3),
        ("bir metre yüksel","irtifa:artır",1),
        ("doksan derece sağa dön","dön:sağ",90),
        ("hızını bir yap","hız",1),
        ("bekle","bekle",None),
        ("eve dön","eve_dön",None),
        ("iptal et","iptal",None),
        ("bugün hava güzel","reddet",None),
        ("motoru çalıştır","reddet",None),
    ]
    synth = TurkishSynth()
    rows = []
    for i, (text, label, value) in enumerate(examples):
        filename = f"sample_{i+1:02d}.wav"
        speed = [140, 155, 170][i % 3]
        pitch = [45, 55, 50][i % 3]
        pcm = synth.synth(text, speed=speed, pitch=pitch)
        write_wav(target/filename, pcm)
        rows.append({"file": filename, "text": text, "label": label, "expected": structured(label,value),
                     "speed": speed, "pitch": pitch, "duration_s": round(len(pcm)/16000,3),
                     "source":"eSpeak-NG TR synthetic TTS"})
    (target/"manifest.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2)+"\n",encoding="utf-8")
    print("Generated",len(rows),"synthetic Turkish WAVs.")
