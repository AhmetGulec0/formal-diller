"""Single fixed five-class human keyword spotting experiment; no vehicle access.

Training and test IDs and digests are frozen in separate manifests. All audio
must be locally obtained under the source license. No model is serialized.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import statistics
import time
import urllib.parse
import urllib.request

import numpy as np
from direct_audio import features, read_wav, kernel, train_heads

BASE = Path(__file__).resolve().parent
CLASSES = ("dur", "iptal", "ileri", "geri", "aç")
ACTIONS = {"dur": "bekle", "iptal": "iptal"}
RIDGE, MARGIN, SIMILARITY = .08, .07, .06  # fixed Model C baseline settings
KAGGLE = "https://www.kaggle.com/api/v1/datasets/download/muratkurtkaya/turkish-speech-command-dataset/"

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def checked_audio(row, folder, fetch):
    path = folder / row["file"]
    if not path.is_file():
        if not fetch:
            raise FileNotFoundError(path)
        with urllib.request.urlopen(KAGGLE + urllib.parse.quote(row["dataset_path"], safe=""), timeout=20) as response:
            data = response.read(50000)
        if hashlib.sha256(data).hexdigest() != row["sha256"]:
            raise ValueError("Unexpected downloaded digest: " + row["file"])
        path.write_bytes(data)
    if sha(path) != row["sha256"]:
        raise ValueError("Audio digest mismatch: " + row["file"])
    return read_wav(path)

def validate(train, test):
    for rows, expected in ((train, 10), (test, 4)):
        if Counter(r["text"] for r in rows) != {c: expected for c in CLASSES}:
            raise ValueError("Expected fixed balanced split")
        for key in ("speaker_tag", "dataset_path", "sha256"):
            if len({r[key] for r in rows}) != len(rows):
                raise ValueError("Duplicate data in split: " + key)
        for r in rows:
            if not r.get("retrieved") or r["expected"] != {"eylem": ACTIONS.get(r["text"], "reddet")}:
                raise ValueError("Unexpected manifest row")
    for key in ("speaker_tag", "dataset_path", "sha256"):
        if {r[key] for r in train} & {r[key] for r in test}:
            raise ValueError("Train/test overlap: " + key)

def classify(model, pcm):
    f = features(pcm)
    if f is None:
        return None, {"eylem": "reddet"}, 0., 0., "silence"
    z = np.clip((f - model.mean) / model.scale, -6, 6)[None, :]
    k = kernel(z, model.X, model.gamma)[0]
    scores = (k @ model.alpha)[:len(model.labels)]
    order = np.argsort(-scores)
    raw = model.labels[order[0]]
    margin = float(scores[order[0]] - scores[order[1]])
    similarity = float(k.max())
    # Closed-class classification is never authorization for physical action.
    reason = ("not an allowed isolated keyword" if raw not in ACTIONS else
              "unfamiliar acoustic features" if similarity < SIMILARITY else
              "ambiguous acoustic class" if margin < MARGIN else "")
    return raw, {"eylem": "reddet" if reason else ACTIONS[raw]}, margin, similarity, reason

def run(train_audio, test_audio, output, fetch=False):
    train_manifest = BASE / "keyword_train_manifest.json"
    test_manifest = BASE / "human_command_manifest.json"
    tm = json.loads(train_manifest.read_text(encoding="utf-8"))
    if tm["holdout_manifest_sha256"] != sha(test_manifest):
        raise ValueError("Holdout manifest changed after training selection")
    train = tm["samples"]
    test = json.loads(test_manifest.read_text(encoding="utf-8"))["samples"]
    validate(train, test)
    train_audio, test_audio = Path(train_audio), Path(test_audio)
    for folder in (train_audio, test_audio):
        folder.mkdir(parents=True, exist_ok=True)
    start = time.perf_counter()
    X = [features(checked_audio(r, train_audio, fetch)) for r in train]
    if any(x is None for x in X):
        raise ValueError("Training sample has no acoustic features")
    model = train_heads(np.stack(X), [r["text"] for r in train], [None] * len(train), ridge=RIDGE)
    fit_ms = round((time.perf_counter() - start) * 1000, 2)
    rows = []
    for r in test:
        pcm = checked_audio(r, test_audio, fetch)
        start = time.perf_counter()
        raw, command, margin, similarity, reason = classify(model, pcm)
        rows.append({**r, "raw_keyword": raw, "actual": command,
                     "correct_keyword": raw == r["text"], "exact_json": command == r["expected"],
                     "margin": round(margin, 6), "similarity": round(similarity, 6), "reason": reason,
                     "inference_ms": round((time.perf_counter() - start) * 1000, 3)})
        print(r["file"], raw, command, flush=True)
    positive = [r for r in rows if r["expected"]["eylem"] != "reddet"]
    negative = [r for r in rows if r["expected"]["eylem"] == "reddet"]
    baseline = json.loads((BASE / "human_asr_results.json").read_text(encoding="utf-8"))
    # Comparison is valid only if the same exact files and expected JSONs were tested.
    if [(r["sha256"], r["expected"]) for r in baseline["results"]] != [(r["sha256"], r["expected"]) for r in rows]:
        raise ValueError("Whisper baseline used different holdout")
    report = {"source": tm["source"], "source_url": tm["source_url"], "source_license": tm["source_license"],
              "selection": tm["selection"], "method": "MFCC/logmel temporal features + RBF kernel ridge, fixed Model C baseline settings; direct five-word classifier",
              "train_manifest_sha256": sha(train_manifest), "holdout_manifest_sha256": sha(test_manifest),
              "train_examples": len(train), "train_source_speaker_tags": len({r["speaker_tag"] for r in train}),
              "holdout_examples": len(rows), "holdout_source_speaker_tags": len({r["speaker_tag"] for r in test}),
              "overlapping_source_speaker_tags": 0, "classes": model.labels, "feature_dim": len(model.mean),
              "ridge": RIDGE, "gamma": float(model.gamma), "margin_floor": MARGIN, "similarity_floor": SIMILARITY,
              "raw_keyword_correct": sum(r["correct_keyword"] for r in rows),
              "exact_matches": sum(r["exact_json"] for r in rows),
              "exact_accuracy": sum(r["exact_json"] for r in rows) / len(rows),
              "positive_examples": len(positive), "positive_exact_json": sum(r["exact_json"] for r in positive),
              "negative_examples": len(negative), "negative_rejections": sum(r["exact_json"] for r in negative),
              "false_accepts": sum(r["actual"]["eylem"] != "reddet" for r in negative),
              "median_inference_ms": round(statistics.median(r["inference_ms"] for r in rows), 3),
              "feature_extraction_and_fit_ms_including_disk_reads": fit_ms,
              "per_class": {c: {"raw_correct": sum(r["correct_keyword"] for r in rows if r["text"] == c),
                                "exact_json": sum(r["exact_json"] for r in rows if r["text"] == c),
                                "count": sum(r["text"] == c for r in rows)} for c in CLASSES},
              "prior_whisper_same_test": {k: baseline[k] for k in ("exact_matches", "positive_exact_json", "negative_rejections", "false_accepts")},
              "limitations": "Single fixed closed-vocabulary experiment, no holdout tuning; anonymous source tags not individually verified; no out-of-vocabulary or phrase validation, no Whisper fine-tune, no physical vehicle control, no third-party audio or fitted weights distributed.",
              "results": rows}
    Path(output).write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k != "results"}, ensure_ascii=False, indent=2))
    return report

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--train-audio-dir", required=True)
    p.add_argument("--test-audio-dir", required=True)
    p.add_argument("--output", default=str(BASE / "human_keyword_results.json"))
    p.add_argument("--fetch-missing", action="store_true")
    a = p.parse_args()
    run(a.train_audio_dir, a.test_audio_dir, a.output, a.fetch_missing)
