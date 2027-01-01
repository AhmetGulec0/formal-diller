import argparse,json
from pathlib import Path
from model import TinyEncoder
from drone import Controller
from voice import transcribe, transcribe_python
BASE=Path(__file__).resolve().parent
SCENARIO=("üç metreye kalk","onayla","iki metre ileri git","üç metre sola kay",
          "bir metre yüksel","doksan derece sağa dön","hızı saniyede bir metre yap","bekle","eve dön","onayla")
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--interactive",action="store_true")
    parser.add_argument("--wav");parser.add_argument("--whisper-exe");parser.add_argument("--whisper-model")
    args=parser.parse_args()
    c=Controller(TinyEncoder.load(BASE/"tiny_model"))
    c.arm_manual() # Simulated ground-station action, not a voice command.
    if args.wav:
        if not args.whisper_model:parser.error("Local Whisper model required")
        text=(transcribe(args.wav,args.whisper_exe,args.whisper_model) if args.whisper_exe else transcribe_python(args.wav,args.whisper_model))
        print(json.dumps(c.handle(text,audio=True),ensure_ascii=False,indent=2))
        print("Sesli çıktı yalnızca onay için hazır; simülasyonda uygulanmadı.")
    elif args.interactive:
        print("Sanal drone. Pilot manuel arm verdi. Çıkış: /quit; pilot kontrolü: /pilot")
        while True:
            line=input("> ").strip()
            if line=="/quit":break
            if line=="/pilot":c.override();continue
            if line=="/resume":c.override(False);continue
            if line=="/arm":c.arm_manual();continue
            print(json.dumps(c.handle(line),ensure_ascii=False))
    else:
        for text in SCENARIO: print(json.dumps(c.handle(text),ensure_ascii=False))
        (BASE/"demo_trace.json").write_text(json.dumps(c.trace,ensure_ascii=False,indent=2))
if __name__=="__main__":main()
