"""Paper A reproducibility script, part 1 of 2: numbers (note 51, item 4). Written 4 Dec 2026.

Builds Table 4 and the data behind Figures 3-5 from frozen outputs only, so every number in the manuscript traces to a
frozen, hashed file. Read-only on every input; refuses to overwrite its output folder.

Data rules kept:
- Nepal: only summary result JSONs (B4, B5, VAR/BVAR terminal) are read. Nepal forecast files are never opened, and
  NPL rows in the EM-1/AE-1 forecast files are dropped line by line before parsing (their values are never parsed).
- Every input's SHA-256 is computed and looked up in the project's *.sha256 records; the run stops if any input
  is not recorded.
- Each group's registered pooled number is recomputed from its forecast file and must match the frozen result JSON
  within 1e-9 before any figure data is written.

Part 2 (paperA_figs.py, system python with matplotlib) draws the figures from the CSVs written here.
"""
import glob, hashlib, io, json, os, sys
import numpy as np, pandas as pd

# 4 Dec 2026: the project moved from ~/sreh_work/Experiment to Google Drive. EXP is now the SREH_EXP environment
# variable if set, otherwise the Experiment folder that contains this script. Nothing else changed.
EXP = os.environ.get("SREH_EXP") or os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get("SREH_REPRO_OUT") or os.path.join(HERE, "out_v2")  # out_v1: first run, before/after-2023 split only;
# SREH_REPRO_OUT lets a re-run write elsewhere to check that it reproduces out_v2 byte for byte
LAG, HZ = 2, (1, 3, 6, 12)
P = lambda p: os.path.join(EXP, p)

INPUTS = {
    "em1_decision": "em1/outputs/em1_decision.json", "em1_describe": "em1/outputs/em1_describe.json",
    "em1_fc": "em1/outputs/em1_forecasts.csv", "em1_w": "em1/outputs/em1_weights.csv",
    "ae1_decision": "ae1/outputs/em1_decision.json", "ae1_describe": "ae1/outputs/em1_describe.json",
    "ae1_fc": "ae1/outputs/em1_forecasts.csv", "ae1_w": "ae1/outputs/em1_weights.csv",
    "hb1_result": "hb1/confirm_outputs/hb1_result.json", "hb1_fc": "hb1/confirm_outputs/hb1_forecasts.csv",
    "hb1_w": "hb1/confirm_outputs/hb1_weights.csv",
    "hb1s_result": "hb1/secondary_outputs/hb1_secondary_result.json",
    "hb1s_fc": "hb1/secondary_outputs/hb1_secondary_forecasts.csv",
    "ae2_result": "ae2/confirm_outputs/ae2_result.json", "ae2_fc": "ae2/confirm_outputs/ae2_forecasts.csv",
    "ae2_w": "ae2/confirm_outputs/ae2_weights.csv",
    "b4_result": "nepal_b4/b4_outputs/b4_result.json", "b5_result": "nf1/b5/out_B5/b5_result.json",
    "var_result": "var_nepal/reg/terminal_outputs/var_read_result.json",
    "em2_result": "em2/choose_w_outputs/em2_choose_w_result.json",
}
PERIODS = (("2010-19", "2010-01", "2019-12"), ("2020-23", "2020-01", "2023-12"),
           ("2024-25Q1", "2024-01", "2025-03"), ("2025-26", "2025-04", "2026-06"))
WIN_NEW = ("2025-04", "2026-06")  # HB-1 and AE-2 registered scoring window


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def recorded_hashes():
    """hash -> record files holding it: *.sha256 records, and the runs' own *_log.csv files (HB-1 writes its
    output hashes there)."""
    s = {}
    files = glob.glob(os.path.join(EXP, "**", "*.sha256"), recursive=True) + glob.glob(os.path.join(EXP, "**", "*_log.csv"), recursive=True)
    for r in files:
        if "/.venv" in r or "/zs1/models" in r or r.startswith(HERE):
            continue
        for line in open(r, errors="ignore"):
            for t in line.replace(",", " ").split():
                if len(t) == 64 and all(c in "0123456789abcdef" for c in t):
                    s.setdefault(t, set()).add(os.path.relpath(r, EXP))
    return s


def load_fc(rel, cols=("country", "origin", "h", "y_true", "s2", "B", "H")):
    """Forecast file without NPL rows: lines starting with 'NPL,' are skipped before parsing."""
    with open(P(rel)) as f:
        head = f.readline(); body = [ln for ln in f if not ln.startswith("NPL,")]
    df = pd.read_csv(io.StringIO(head + "".join(body)), usecols=list(cols))
    assert (df.country != "NPL").all()
    df["origin"] = pd.PeriodIndex(df.origin, freq="M"); df["tgt"] = df.origin - LAG + df.h
    return df.dropna(subset=["y_true", "s2", "B", "H"])


def red(x, m="H"):
    lB = ((x.y_true - x.B) ** 2 / x.s2).sum(); lM = ((x.y_true - x[m]) ** 2 / x.s2).sum()
    return float(1 - lM / lB) if len(x) else float("nan")


def in_win(x, a, b):
    return x[(x.tgt >= pd.Period(a, "M")) & (x.tgt <= pd.Period(b, "M"))]


def main():
    if os.path.exists(OUT):
        raise SystemExit(f"refusing: {OUT} exists (version by folder name)")
    rec = recorded_hashes(); manifest = {}
    for k, rel in INPUTS.items():
        h = sha(P(rel)); manifest[k] = {"path": rel, "sha256": h, "recorded": h in rec, "recorded_in": sorted(rec.get(h, []))}
    missing = [v["path"] for v in manifest.values() if not v["recorded"]]
    if missing:
        raise SystemExit(f"refusing: inputs not in any *.sha256 record: {missing}")
    J = {k: json.load(open(P(v))) for k, v in INPUTS.items() if v.endswith(".json")}

    # ---- groups: scored economies and the registered pooled number to reproduce
    groups = {
        "EM-1 (81)": ("em1_fc", sorted(J["em1_describe"]["confirmation"]["per_country_h_all"]), None,
                      J["em1_decision"]["pooled_reduction_4h"]),
        "AE-1 (36)": ("ae1_fc", sorted(J["ae1_describe"]["confirmation"]["per_country_h_all"]), None,
                      J["ae1_decision"]["pooled_reduction_4h"]),
        "HB-1 basket (36)": ("hb1_fc", sorted(J["hb1_result"]["primary_basket37"]["per_economy"]), WIN_NEW,
                             J["hb1_result"]["primary_basket37"]["pooled_reduction_4h"]),
        "HB-1 secondary (118)": ("hb1s_fc", sorted(J["hb1s_result"]["all_scored"]["per_economy"]), WIN_NEW,
                                 J["hb1s_result"]["all_scored"]["pooled_reduction_4h"]),
        "AE-2 (35)": ("ae2_fc", sorted(J["ae2_result"]["primary"]["per_economy"]), WIN_NEW,
                      J["ae2_result"]["primary"]["pooled_reduction_4h"]),
    }
    checks, F = {}, {}
    for g, (key, scored, win, target) in groups.items():
        df = load_fc(INPUTS[key]); df = df[df.country.isin(scored)]; F[g] = df
        got = red(in_win(df, *win) if win else df)
        checks[g] = {"economies": len(scored), "registered_pooled": target, "recomputed": got, "absdiff": abs(got - target)}
        if abs(got - target) > 1e-9:
            raise SystemExit(f"refusing: {g} pooled {got} != frozen {target}")
    os.makedirs(OUT)

    # ---- Figure 3: pooled reduction (4 horizons) by target period
    f3 = []
    for g, df in F.items():
        for name, a, b in PERIODS:
            x = in_win(df, a, b)
            f3.append({"group": g, "period": name, "reduction_H_vs_B": red(x) if len(x) else None,
                       "reduction_C2_vs_B": red(x.assign(C2=0.5 * x.B + 0.5 * x.H), "C2") if len(x) else None,
                       "rows": int(len(x)), "economies": int(x.country.nunique())})
    pd.DataFrame(f3).to_csv(os.path.join(OUT, "fig3_reduction_by_period.csv"), index=False)

    # ---- Figure 5: reduction by horizon, targets before 2023 vs 2023 onward
    f5 = []
    for g, df in F.items():
        t = df.tgt
        spans = (("before 2023", t < pd.Period("2023-01", "M")), ("2023 onward", t >= pd.Period("2023-01", "M")),
                 ("2023-01..2025-03", (t >= pd.Period("2023-01", "M")) & (t <= pd.Period("2025-03", "M"))),
                 ("2025-04..2026-06", (t >= pd.Period("2025-04", "M")) & (t <= pd.Period("2026-06", "M"))))
        for lab, sel in spans:
            for h in HZ:
                x = df[sel & (df.h == h)]
                f5.append({"group": g, "span": lab, "h": h, "reduction_H_vs_B": red(x) if len(x) else None, "rows": int(len(x))})
    pd.DataFrame(f5).to_csv(os.path.join(OUT, "fig5_reduction_by_horizon_pre_post_2023.csv"), index=False)

    # ---- Figure 4: L's pooled weight by origin (expanding window, the frozen runs)
    f4 = []
    for g, key in (("EM-1", "em1_w"), ("AE-1", "ae1_w"), ("HB-1", "hb1_w"), ("AE-2", "ae2_w")):
        w = pd.read_csv(P(INPUTS[key]))
        for r in w.itertuples(index=False):
            f4.append({"run": g, "origin": r.origin, "h": int(r.h), "w_B": r.B, "w_RB": r.RB, "w_L": r.L})
    pd.DataFrame(f4).to_csv(os.path.join(OUT, "fig4_L_weight_by_origin.csv"), index=False)
    em2 = J["em2_result"]
    json.dump({"note": "EM-2 saved only window metrics (expanding, W=36, W=60), not weight series; the windowed L "
               "weights of note 33 are not in a frozen file, so Figure 4 shows the expanding-window weights of the "
               "frozen runs. EM-2's metrics are reproduced here as the window comparison.",
               "metrics": em2["metrics"], "decision": em2["decision"]},
              open(os.path.join(OUT, "fig4_window_metrics_em2.json"), "w"), indent=1)

    # ---- Table 4
    em1d, ae1d = J["em1_decision"], J["ae1_decision"]
    hb, hbs, ae = J["hb1_result"], J["hb1s_result"], J["ae2_result"]
    T = []
    for name, d in (("EM-1", em1d), ("AE-1", ae1d)):
        T.append({"test": name, "economies": checks[f"{name} ({'81' if name == 'EM-1' else '36'})"]["economies"],
                  "window": "full confirmation history",
                  "rule": ">= 3 of 4 horizons with HAC one-sided p < 0.05 and pooled reduction >= 3%",
                  "verdict": "PASSED" if d["success"] else "NOT PASSED", "pooled": d["pooled_reduction_4h"],
                  "per_h": {str(h): d["per_horizon"][str(h)]["reduction"] for h in HZ},
                  "stat": f"{d['n_significant']} of 4 horizons significant",
                  "secondary": ""})
    pb = hb["primary_basket37"]
    T.append({"test": "HB-1", "economies": pb["n_economies"], "window": "2025-04..2026-06",
              "rule": "t_adj = t / 1.1697 > 1.645 and pooled reduction > 0",
              "verdict": "PASSED" if pb["pass"] else "NOT PASSED", "pooled": pb["pooled_reduction_4h"],
              "per_h": {str(h): pb["per_horizon"][str(h)]["H"] for h in HZ},
              "stat": f"t_adj {pb['t_adj']:.2f}",
              "secondary": f"nearest-20: {100*hb['secondary_nearest20']['pooled_reduction_4h']:+.1f}% (t_adj {hb['secondary_nearest20']['t_adj']:.2f}); "
                           f"all 118 scored: {100*hbs['all_scored']['pooled_reduction_4h']:+.1f}% (t_adj {hbs['all_scored']['t_adj']:.2f})"})
    pa = ae["primary"]; c2 = ae["secondary_C2"]; eu = ae["secondary_euro20"]; er = ae["secondary_EM1_rule"]
    T.append({"test": "AE-2", "economies": pa["n_economies"], "window": "2025-04..2026-06",
              "rule": "A1: naive t > 2.742 and pooled reduction > 0",
              "verdict": "PASSED" if pa["pass"] else "NOT PASSED", "pooled": pa["pooled_reduction_4h"],
              "per_h": {str(h): pa["per_horizon"][str(h)]["H"] for h in HZ},
              "stat": f"t {pa['t_naive']:.2f} (t_adj {pa['t_adj']:.2f})",
              "secondary": f"C2: {100*c2['pooled_reduction_4h']:+.1f}% (t {c2['t_naive']:.2f}); euro-20: {100*eu['pooled_reduction_4h']:+.1f}%; "
                           f"EM-1 rule: {er['n_significant']} of 4 significant, not met"})
    for name, d, win in (("Nepal B4", J["b4_result"], "-".join(J["b4_result"]["window"])),
                         ("Nepal B5", J["b5_result"]["B5_2026"], "2026 targets"),
                         ("Nepal B4+B5", J["b5_result"]["combined_B4_B5"], "B4 and B5 combined")):
        T.append({"test": name, "economies": 1, "window": win,
                  "rule": "H better than B at >= 3 of 4 horizons (directional)",
                  "verdict": "NOT PASSED" if d["H_better_than_B_horizons"] < 3 else "PASSED", "pooled": None,
                  "per_h": {str(h): d["per_horizon"][str(h)]["H"]["reduction_vs_B"] for h in HZ},
                  "stat": f"H better at {d['H_better_than_B_horizons']} of 4", "secondary": ""})
    vs = J["var_result"]["scores"]["B4+B5"]
    for m in ("VAR_Ext", "BVAR_Ext"):
        T.append({"test": f"Nepal {m} (extra benchmark)", "economies": 1, "window": "B4+B5 targets",
                  "rule": "descriptive (registered as an extra benchmark, no pass rule)", "verdict": "descriptive",
                  "pooled": None, "per_h": {str(h): vs[str(h)][m]["reduction_vs_B"] for h in HZ},
                  "stat": "", "secondary": ""})
    json.dump(T, open(os.path.join(OUT, "table4.json"), "w"), indent=1)
    pct = lambda v: "" if v is None else f"{100*v:+.1f}%"
    md = ["| Test | Economies | Window | Registered rule | Outcome | h1 | h3 | h6 | h12 | Pooled | Statistic | Secondary |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in T:
        md.append(f"| {r['test']} | {r['economies']} | {r['window']} | {r['rule']} | {r['verdict']} | "
                  + " | ".join(pct(r["per_h"][str(h)]) for h in HZ) + f" | {pct(r['pooled'])} | {r['stat']} | {r['secondary']} |")
    md += ["", "Reduction in scaled loss vs guarded SARIMA (positive = better). Nepal rows: reduction in loss as in the"
           " B4/B5 registrations; no pooled number is registered for them.",
           "Source: paperA_repro.py from the frozen files listed in inputs_manifest.json."]
    open(os.path.join(OUT, "table4.md"), "w").write("\n".join(md) + "\n")

    # Figure data tables in markdown (table view for each figure)
    def mdtab(cols, rows):
        return "\n".join(["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)] + ["| " + " | ".join(r) + " |" for r in rows])
    with open(os.path.join(OUT, "figure_tables.md"), "w") as f:
        f.write("## Figure 3 data: reduction H vs B by target period (pooled over h 1, 3, 6, 12)\n\n")
        f.write(mdtab(["Group"] + [p[0] for p in PERIODS], [[g] + [pct(next(r["reduction_H_vs_B"] for r in f3 if r["group"] == g and r["period"] == p[0])) for p in PERIODS] for g in F]) + "\n\n")
        f.write("## Figure 5 data: reduction H vs B by horizon, before 2023 vs 2023 onward\n\n")
        f.write(mdtab(["Group", "Targets"] + [f"h{h}" for h in HZ], [[g, sp] + [pct(next(r["reduction_H_vs_B"] for r in f5 if r["group"] == g and r["span"] == sp and r["h"] == h)) for h in HZ] for g in F for sp in ("before 2023", "2023 onward", "2023-01..2025-03", "2025-04..2026-06")]) + "\n")
    json.dump({"inputs": manifest, "checks": checks}, open(os.path.join(OUT, "inputs_manifest.json"), "w"), indent=1)
    print(json.dumps(checks, indent=1)); print("\n".join(md))


if __name__ == "__main__":
    main()
