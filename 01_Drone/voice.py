"""Optional offline ASR with a user-supplied whisper.cpp binary and model.
No downloads, microphone access or live vehicle connection.
"""
import subprocess,tempfile,wave
from pathlib import Path

def transcribe(wav,exe,local_model):
    wav,exe,local_model=map(lambda p:Path(p).resolve(),(wav,exe,local_model))
    for path in [wav,exe,local_model]:
        if not path.is_file():raise FileNotFoundError(path)
    with wave.open(str(wav)) as f:
        if (f.getframerate(),f.getnchannels(),f.getsampwidth())!=(16000,1,2):
            raise ValueError("16 kHz, mono, 16-bit PCM WAV gerekli.")
        if not 0<f.getnframes()<=16000*8:raise ValueError("Ses 0–8 saniye aralığında olmalı.")
    with tempfile.TemporaryDirectory() as d:
        out=Path(d)/"transcript"
        subprocess.run([str(exe),"-m",str(local_model),"-f",str(wav),"-l","tr","-otxt","-of",str(out)],
                       check=True,capture_output=True,text=True,timeout=90)
        return out.with_suffix(".txt").read_text(encoding="utf-8").strip()


def transcribe_python(wav,local_model):
    """Use local multilingual Whisper tiny via optional pywhispercpp binding."""
    from evaluate_asr import OfflineWhisper
    return OfflineWhisper(local_model).transcribe(wav)
