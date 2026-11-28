"""Turn benchmarks/results/*.json into LaTeX table fragments for the final report.

    python benchmarks/make_tables.py ../../project-report-final/generated/bench_tables.tex

Any benchmark that has not been run yet is shown as "not yet measured" rather
than being left blank or invented.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RES = ROOT / "results"


def load(name):
    p = RES / name
    return json.loads(p.read_text()) if p.exists() else None


def pc(x):
    return f"{100 * x:.1f}\\%"


def main(out_path):
    ext, held, pipe, stt = load("extraction.json"), load("extraction_heldout.json"), load("pipeline.json"), load("stt.json")
    L = []
    # ---- extraction table
    L.append(r"\newcommand{\extractiontable}{%")
    L.append(r"\begin{tabular}{@{}l l r r r r@{}}\toprule")
    L.append(r"Set & Field & Precision & Recall & F1 & Gold items \\ \midrule")
    for label, d in (("Development (24 handoffs)", ext), ("Held-out (8 handoffs)", held)):
        if d is None:
            L.append(rf"{label} & \multicolumn{{5}}{{l}}{{not yet measured}} \\")
            continue
        for k, name in (("vitals", "Vital-sign values"), ("medications", "Medications"), ("allergies", "Allergies")):
            m = d[k]
            L.append(rf"{label if k == 'vitals' else ''} & {name} & {pc(m['precision'])} & {pc(m['recall'])} & {pc(m['f1'])} & {m['tp'] + m['fn']} \\")
        L.append(r"\midrule")
    L[-1] = r"\bottomrule"
    L.append(r"\end{tabular}}")
    # ---- Hindi extraction table
    hd, hh = load("extraction_hindi.json"), load("extraction_hindi_heldout.json")
    L.append(r"\newcommand{\hinditable}{%")
    L.append(r"\begin{tabular}{@{}l l r r r r@{}}\toprule")
    L.append(r"Set & Field & Precision & Recall & F1 & Gold items \\ \midrule")
    for label, d in (("Hindi development (11)", hd), ("Hindi held-out (10)", hh)):
        if d is None:
            L.append(rf"{label} & \multicolumn{{5}}{{l}}{{not yet measured}} \\")
            continue
        for k, name in (("vitals", "Vital-sign values"), ("medications", "Medications"), ("allergies", "Allergies")):
            m = d[k]
            L.append(rf"{label if k == 'vitals' else ''} & {name} & {pc(m['precision'])} & {pc(m['recall'])} & {pc(m['f1'])} & {m['tp'] + m['fn']} \\")
        L.append(r"\midrule")
    L[-1] = r"\bottomrule"
    L.append(r"\end{tabular}}")
    # ---- pipeline latency
    L.append(r"\newcommand{\latencytable}{%")
    if pipe is None:
        L.append(r"\textit{Not yet measured.}}")
    else:
        e = pipe["environment"]
        L.append(r"\begin{tabular}{@{}l r r r@{}}\toprule")
        L.append(r"Operation & Mean (ms) & p95 (ms) & Samples \\ \midrule")
        for key, label in (("sbar_and_entities", "SBAR structuring + entity extraction"), ("risk_score", "Risk scoring"),
                           ("save_handoff_api", "\\texttt{POST} save handoff (auth, pipeline, DB writes)"),
                           ("get_timeline", "\\texttt{GET} patient timeline")):
            m = pipe[key]
            L.append(rf"{label} & {m['mean_ms']:.2f} & {m['p95_ms']:.2f} & {m['n']} \\")
        L.append(rf"\texttt{{GET}} patient detail & {pipe['get_patient_detail_mean_ms']:.2f} & -- & 20 \\")
        L.append(r"\bottomrule\end{tabular}}")
        L.append(rf"\newcommand{{\latencyenv}}{{Python {e['python']}, {e['cpu_count']} CPU cores ({e['processor']}), {e['database']}, measured {e['measured_on']}}}")
    # ---- STT
    L.append(r"\newcommand{\stttable}{%")
    if stt is None:
        L.append(r"\begin{tabular}{@{}l l@{}}\toprule Metric & Result \\ \midrule")
        L.append(r"Word error rate (WER) & not yet measured \\")
        L.append(r"Warm transcription latency / real-time factor & not yet measured \\")
        L.append(r"Cold model load & observed 10--20 s during development; not benchmarked \\ \bottomrule\end{tabular}}")
    else:
        L.append(r"\begin{tabular}{@{}l l@{}}\toprule Metric & Result \\ \midrule")
        L.append(rf"Recordings / reference words & {stt['clips']} / {stt['reference_words']} \\")
        L.append(rf"Mean WER (median) & {pc(stt['mean_wer'])} ({pc(stt['median_wer'])}) \\")
        L.append(rf"Mean latency per clip & {stt['mean_latency_s']:.2f} s \\")
        L.append(rf"Mean real-time factor & {stt['mean_rtf']:.2f} \\")
        L.append(rf"Cold model load & {stt['model_load_s']:.1f} s \\ \bottomrule\end{{tabular}}}}")
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    Path(out_path).write_text("\n".join(L) + "\n")
    print("wrote", out_path)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "bench_tables.tex")
