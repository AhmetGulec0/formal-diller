"""Validate human-recorded WAV metadata and split by pseudonymous speaker.
No audio is transmitted; no biometric identity is inferred.
"""
import argparse,csv,hashlib,json,random,wave
from pathlib import Path
from collections import defaultdict

def prepare(manifest,out_dir,seed=2026):
    manifest=Path(manifest).resolve();root=manifest.parent
    out_dir=Path(out_dir)
    samples=[];seen=set();speakers=defaultdict(list)
    with manifest.open(encoding="utf-8-sig",newline="") as f:
        reader=csv.DictReader(f)
        if not {"speaker_id","wav","transcript"}.issubset(reader.fieldnames or []):
            raise ValueError("CSV requires speaker_id,wav,transcript")
        for row in reader:
            sid=row["speaker_id"].strip();transcript=row["transcript"].strip();wav_path=(root/row["wav"]).resolve()
            if not sid or not transcript:raise ValueError("speaker_id and transcript cannot be empty")
            if not wav_path.is_relative_to(root):raise ValueError("Audio path must remain below the manifest directory")
            if not wav_path.is_file():raise FileNotFoundError(wav_path)
            with wave.open(str(wav_path),"rb") as w:
                if (w.getnchannels(),w.getframerate(),w.getsampwidth(),w.getcomptype())!=(1,16000,2,"NONE"):
                    raise ValueError("Expected 16 kHz mono signed 16-bit PCM: "+wav_path.name)
                frames=w.getnframes()
                if not 0<frames<=8*16000:raise ValueError("Expected 0–8 seconds: "+wav_path.name)
                digest=hashlib.sha256(w.readframes(frames)).hexdigest()
            if digest in seen:raise ValueError("Duplicate PCM samples: "+wav_path.name)
            seen.add(digest)
            sample={"speaker_id":sid,"wav":wav_path.relative_to(root).as_posix(),
                    "transcript":transcript,"duration_s":round(frames/16000,4),"pcm_sha256":digest}
            speakers[sid].append(sample)
    ids=sorted(speakers);rng=random.Random(seed);rng.shuffle(ids)
    if len(ids)<3:raise ValueError("At least 3 independent speakers are necessary for a nonempty speaker-separated train/validation/test split.")
    ntest=max(1,round(len(ids)*.15));nval=max(1,round(len(ids)*.15))
    splits={"test":ids[:ntest],"validation":ids[ntest:ntest+nval],"train":ids[ntest+nval:]}
    out_dir.mkdir(parents=True,exist_ok=True);summary={"seed":seed,"splits":{}}
    for part,group in splits.items():
        data=[sample for sid in group for sample in speakers[sid]]
        (out_dir/(part+".json")).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf-8")
        summary["splits"][part]={"speakers":len(group),"samples":len(data),"duration_s":round(sum(x["duration_s"] for x in data),4)}
    (out_dir/"summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding="utf-8")
    return summary

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("manifest");p.add_argument("--output",default="voice_manifests");p.add_argument("--seed",type=int,default=2026)
    args=p.parse_args();print(json.dumps(prepare(args.manifest,args.output,args.seed),ensure_ascii=False,indent=2))
