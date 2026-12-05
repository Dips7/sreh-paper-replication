"""Paper A section 8: what an unregistered study could have reported, from frozen result files only (no forecast rows read).
EM-1 / AE-1: em1_describe.json (confirmation group) + em1_decision.json. HB-1: hb1_result.json basket-37 primary + 118 secondary."""
import json, os
# 4 Dec 2026: the project moved from ~/sreh_work/Experiment to Google Drive. EXP is now the SREH_EXP environment
# variable if set, otherwise the Experiment folder that contains this script. Nothing else changed.
EXP = os.environ.get("SREH_EXP") or os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")); HERE = os.path.dirname(os.path.abspath(__file__))
M = ("H", "EQ", "G", "L", "RB", "RL"); HZ = ("1", "3", "6", "12")
def cells_desc(p):
    d = json.load(open(p))["confirmation"]; return {(m, h): (d[h][m]["reduction_vs_B"], d[h][m]["p"]) for m in M for h in HZ}, \
        {h: {k: d[h].get(f"H_{k}") for k in ("pre2020", "2020plus")} for h in HZ}
def cells_hb(ph):
    return {(m, h): (ph[h][m], None) for m in M for h in HZ if m in ph[h]}, None
S = {}
for name, base in (("EM-1", "em1"), ("AE-1", "ae1")):
    c, per = cells_desc(f"{EXP}/{base}/outputs/em1_describe.json"); dec = json.load(open(f"{EXP}/{base}/outputs/em1_decision.json"))
    S[name] = {"registered": {"verdict": "success" if dec["success"] else "not passed", "pooled_H": dec["pooled_reduction_4h"], "n_significant": dec["n_significant"]}, "cells": c, "periods": per}
hb = json.load(open(f"{EXP}/hb1/confirm_outputs/hb1_result.json"))["primary_basket37"]
S["HB-1 (37)"] = {"registered": {"verdict": "pass" if hb["pass"] else "not passed", "pooled_H": hb["pooled_reduction_4h"], "t_adj": hb["t_adj"]}, "cells": cells_hb(hb["per_horizon"])[0]}
sec = json.load(open(f"{EXP}/hb1/secondary_outputs/hb1_secondary_result.json"))["all_scored"]
S["HB-1 (118, secondary)"] = {"registered": {"verdict": "secondary", "pooled_H": sec["pooled_reduction_4h"]}, "cells": cells_hb(sec["per_horizon"])[0]}
out, md = {}, ["| Study | Registered verdict, pooled H vs B | Best H horizon | Best member x horizon (cherry-pick) | Cells > 0 (of 24) | Best H period |", "|---|---|---|---|---|---|"]
for n, s in S.items():
    c = s["cells"]; hbest = max(HZ, key=lambda h: c[("H", h)][0]); cb = max(c, key=lambda k: c[k][0]); pos = sum(v[0] > 0 for v in c.values())
    pb = ""
    if s.get("periods"):
        pb = max(((h, k, v) for h, d in s["periods"].items() for k, v in d.items() if v is not None), key=lambda t: t[2])
        pb = f"H h={pb[0]} {pb[1]}: {100*pb[2]:+.1f}%"
    out[n] = {"registered": s["registered"], "best_H_h": [hbest, c[("H", hbest)][0]], "best_cell": [cb[0], cb[1], c[cb][0], c[cb][1]], "cells_positive": pos, "best_period": pb}
    p = f", p {c[cb][1]:.1g}" if c[cb][1] is not None else ""
    md.append(f"| {n} | {s['registered']['verdict']}, {100*s['registered']['pooled_H']:+.1f}% | h={hbest}: {100*c[('H', hbest)][0]:+.1f}% | {cb[0]} at h={cb[1]}: {100*c[cb][0]:+.1f}%{p} | {pos} | {pb} |")
open(f"{HERE}/counterfactual_table.md", "w").write("\n".join(md) + "\n"); json.dump(out, open(f"{HERE}/counterfactual.json", "w"), indent=1)
print("\n".join(md))
