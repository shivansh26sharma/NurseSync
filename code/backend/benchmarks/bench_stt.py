"""Speech-to-text accuracy (WER) and speed on YOUR recordings.

Whisper needs its model downloaded once, so run this on a machine with internet
access the first time. Put recordings and reference transcripts side by side:

    benchmarks/audio/handoff1.wav      (or .webm / .m4a / .mp3)
    benchmarks/audio/handoff1.txt      (exactly what was said, plain text)

    python benchmarks/bench_stt.py [--dir benchmarks/audio] [--language en]

Reports word error rate (WER), cold model-load time, and per-clip latency /
real-time factor, and writes benchmarks/results/stt.json. Record real nurse-style
handoffs, ideally a mix of speakers, accents and languages: synthetic or
text-to-speech audio will flatter the model.
"""
import argparse
import json
import platform
import re
import statistics as st
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))
EXTS = (".wav", ".webm", ".m4a", ".mp3", ".ogg", ".flac")


def norm(text: str):
    return re.sub(r"[^\w\s']", " ", text.lower()).split()


def wer(ref, hyp):
    """Word error rate via Levenshtein distance over words."""
    r, h = norm(ref), norm(hyp)
    if not r:
        return 0.0 if not h else 1.0
    d = list(range(len(h) + 1))
    for i in range(1, len(r) + 1):
        prev, d[0] = d[0], i
        for j in range(1, len(h) + 1):
            cur = d[j]
            d[j] = min(d[j] + 1, d[j - 1] + 1, prev + (r[i - 1] != h[j - 1]))
            prev = cur
    return d[len(h)] / len(r)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default=str(ROOT / "audio"))
    ap.add_argument("--language", default=None)
    ap.add_argument("--model", default="base")
    a = ap.parse_args()

    clips = sorted(p for p in Path(a.dir).glob("*") if p.suffix.lower() in EXTS and p.with_suffix(".txt").exists())
    if not clips:
        sys.exit(f"No audio+txt pairs found in {a.dir}. See the docstring for the expected layout.")

    from faster_whisper import WhisperModel
    t0 = time.perf_counter()
    model = WhisperModel(a.model, device="cpu", compute_type="int8")
    load_s = time.perf_counter() - t0

    rows = []
    for p in clips:
        ref = p.with_suffix(".txt").read_text().strip()
        t = time.perf_counter()
        segs, info = model.transcribe(str(p), beam_size=5, language=a.language)
        hyp = " ".join(s.text.strip() for s in segs).strip()
        dt = time.perf_counter() - t
        rows.append({"file": p.name, "audio_s": round(info.duration, 2), "latency_s": round(dt, 2),
                     "rtf": round(dt / info.duration, 3) if info.duration else None,
                     "wer": round(wer(ref, hyp), 4), "language": info.language, "hyp": hyp})
        print(f"{p.name:30s} audio {info.duration:5.1f}s  took {dt:5.1f}s  WER {rows[-1]['wer']:.1%}")

    total_ref_words = sum(len(norm(p.with_suffix('.txt').read_text())) for p in clips)
    res = {"model": a.model, "clips": len(rows), "model_load_s": round(load_s, 2),
           "mean_wer": round(st.mean(r["wer"] for r in rows), 4),
           "median_wer": round(st.median(r["wer"] for r in rows), 4),
           "mean_latency_s": round(st.mean(r["latency_s"] for r in rows), 2),
           "max_latency_s": max(r["latency_s"] for r in rows),
           "mean_rtf": round(st.mean(r["rtf"] for r in rows if r["rtf"]), 3),
           "reference_words": total_ref_words,
           "environment": {"python": platform.python_version(), "platform": platform.platform(),
                           "processor": platform.processor() or platform.machine()},
           "per_clip": rows}
    (ROOT / "results" / "stt.json").write_text(json.dumps(res, indent=1, ensure_ascii=False))
    print(f"\nmean WER {res['mean_wer']:.1%} | median {res['median_wer']:.1%} | mean latency {res['mean_latency_s']}s "
          f"| RTF {res['mean_rtf']} | model load {res['model_load_s']}s")


if __name__ == "__main__":
    main()
