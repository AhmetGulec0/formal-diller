"""Re-run all four focused test suites and the three executable demonstrations."""
from pathlib import Path
import subprocess,sys,shutil
BASE=Path(__file__).resolve().parent
def run(folder,args):
    print("\n===",folder,"===",flush=True)
    subprocess.run(args,cwd=BASE/folder,check=True)
def main():
    py=sys.executable
    for folder,module in [
        ("01_Drone","test_drone"),("02_Binate_ZDD","test_zdd_sat"),
        ("04_Isaguci_Bilgisayar","test_logic_cpu")]:
        run(folder,[py,"-m","unittest","-v",module])
        run(folder,[py,"demo.py"])
    run("01_Drone",[py,"-m","unittest","-v","test_asr_pipeline","test_voice_dataset"])
    run("01_Drone",[py,"direct_audio_test.py"])
    if not shutil.which("node"):
        raise SystemExit("Node.js eksik; Sunshine testleri çalıştırılamadı.")
    run("03_Sunshine",["node","check_patch.mjs"])
    print("\nBütün paket-içi yerel test komutları başarılı. Gerçek ASR/SITL ve upstream web testleri için bölüm ek doğrulama rehberlerine bakın.")
if __name__=="__main__":main()
