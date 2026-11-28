"""Entity-extraction accuracy on the team-authored gold set (data/gold_handoffs.json).

The gold set is 24 synthetic handoffs written by the team: it contains no real
patient data and is small, so treat the numbers as a regression benchmark for
the rule-based extractor, not as clinical validation.

    python benchmarks/bench_extraction.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))

from app.services import risk, sbar  # noqa: E402

KEYMAP = {"hr": "heart_rate", "rr": "respiratory_rate", "spo2": "spo2", "temp": "temperature_c",
          "sbp": "systolic", "diastolic": "diastolic", "dbp": "diastolic"}


def prf(tp, fp, fn):
    p = tp / (tp + fp) if tp + fp else 1.0
    r = tp / (tp + fn) if tp + fn else 1.0
    f = 2 * p * r / (p + r) if p + r else 0.0
    return {"tp": tp, "fp": fp, "fn": fn, "precision": round(p, 3), "recall": round(r, 3), "f1": round(f, 3)}


def main(name="gold_handoffs", out_name="extraction"):
    data = json.loads((ROOT / "data" / f"{name}.json").read_text())
    v_tp = v_fp = v_fn = 0
    m_tp = m_fp = m_fn = 0
    a_tp = a_fp = a_fn = 0
    misses = []
    for item in data:
        out = sbar.summarise(item["transcript"])
        nums = risk.parse_vitals(out["entities"]["vitals"])
        gold_v = {KEYMAP[k]: float(v) for k, v in item["gold"]["vitals"].items()}
        tracked = {"heart_rate", "respiratory_rate", "spo2", "temperature_c", "systolic", "diastolic"}
        for k, gv in gold_v.items():
            pv = nums.get(k)
            if pv is not None and abs(pv - gv) < 0.05:
                v_tp += 1
            else:
                v_fn += 1
                misses.append((item["id"], "vital", k, gv, pv))
        for k in tracked - set(gold_v):
            if nums.get(k) is not None:
                v_fp += 1
                misses.append((item["id"], "extra-vital", k, None, nums[k]))
        got_m = {m["name"].lower() for m in out["entities"]["medications"]}
        gold_m = {m.lower() for m in item["gold"]["medications"]}
        m_tp += len(got_m & gold_m); m_fp += len(got_m - gold_m); m_fn += len(gold_m - got_m)
        for x in gold_m - got_m: misses.append((item["id"], "med-missed", x, None, None))
        for x in got_m - gold_m: misses.append((item["id"], "med-extra", x, None, None))
        got_a = {a.lower() for a in out["entities"]["allergies"]}
        gold_a = {a.lower() for a in item["gold"]["allergies"]}
        a_tp += len(got_a & gold_a); a_fp += len(got_a - gold_a); a_fn += len(gold_a - got_a)
        for x in gold_a - got_a: misses.append((item["id"], "allergy-missed", x, None, None))
        for x in got_a - gold_a: misses.append((item["id"], "allergy-extra", x, None, None))
    res = {"handoffs": len(data), "vitals": prf(v_tp, v_fp, v_fn), "medications": prf(m_tp, m_fp, m_fn),
           "allergies": prf(a_tp, a_fp, a_fn), "errors": [list(m) for m in misses]}
    (ROOT / "results" / f"{out_name}.json").write_text(json.dumps(res, indent=1))
    for k in ("vitals", "medications", "allergies"):
        print(f"{k:12s}", res[k])
    for m in misses: print("  miss:", m)


if __name__ == "__main__":
    print("== development set (used while building the extractor) ==")
    main("gold_handoffs", "extraction")
    print("== held-out set (written after the extractor was frozen) ==")
    main("heldout_handoffs", "extraction_heldout")
    print("== Hindi / Hinglish development set ==")
    main("gold_hindi", "extraction_hindi")
    print("== Hindi / Hinglish held-out set (written after the glossary was frozen, never tuned on) ==")
    main("heldout_hindi", "extraction_hindi_heldout")
