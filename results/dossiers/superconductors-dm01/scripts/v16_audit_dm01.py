#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
v16_audit_dm01.py — Re-evaluation V16 complete et audit hors-fuite de DM01 (Discovered Materials Challenge DM01).
Utilise exactement eval_tpl, np_famille et recherche_loi du noyau LUNAR / dm01_cuprates_submission.py.
"""
import csv
import hashlib
import itertools
import json
import math
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
DATA_TSV = ROOT / "audit_data" / "dm01_cup_index.tsv"
if not DATA_TSV.exists():
    DATA_TSV = Path("/workspace/lunar_core/lunar_live/par_agents/LK-145/data/dm01_cup_index.tsv")
OUT_JSON = ROOT / "audit_data" / "v16_audit_results.json"

TP = {0: 170, 1: 300, 2: 300, 3: 400}   # t'/t x 1000 (Pavarini et al. 2001)
J  = {0: 146, 1: 125, 2: 140, 3: 130}   # meV (Coldea 2001 / neutrons / RIXS)
NOMS = {0: "LSCO", 1: "YBCO", 2: "BSCCO", 3: "HBCCO"}

def cdiv(a, b):
    q = abs(a) // abs(b)
    return q if (a >= 0) == (b >= 0) else -q

def n_eff(n):
    return min(max(n, 1), 3)

def eval_tpl(tpl, a, b, tp, j, n):
    ne = n_eff(n)
    y = 0
    if tpl == 0:
        y = cdiv(a * j * tp, 1000)
    elif tpl == 1:
        y = cdiv(a * j * (tp + b), 1000)
    elif tpl == 2:
        y = cdiv(a * j * tp * ne, 1000)
    elif tpl == 3:
        fac = 1000 + cdiv(b * tp, 100)
        y = cdiv(a * j * fac * ne, 1000000)
    elif tpl == 4:
        den = b + cdiv(1000, ne)
        if den == 0:
            return 0
        y = cdiv(a * j * tp, den)
    elif tpl == 5:
        y = cdiv(a * (j + b) * tp * ne, 100000)
    elif tpl == 6:
        y = cdiv(a * j * math.isqrt(tp) * ne, 100)
    elif tpl == 7:
        pen = max(4 - ne, 1)
        y = cdiv(a * j * tp * pen, 1000)
    return max(y, 0)

def np_famille(rows, f):
    sn = sum(r["np"] for r in rows if r["fam"] == f)
    cn = sum(1 for r in rows if r["fam"] == f)
    return cdiv(sn + cdiv(cn, 2), cn) if cn else 1

def recherche_loi_fams(rows, fam_max_x100, train_fams):
    best = (999999, 0, 1, 0)
    for tpl in range(8):
        ai = 1
        while ai <= 400:
            bi = 0
            while bi <= 40:
                a, b = ai, bi * 5
                if tpl in (0, 2, 6, 7):
                    b = 0
                s = sum(abs(eval_tpl(tpl, a, b, TP[f], J[f], np_famille(rows, f)) - fam_max_x100[f]) for f in train_fams)
                m = cdiv(s, len(train_fams))
                if m < best[0]:
                    best = (m, tpl, a, b)
                bi = 41 if tpl in (0, 2, 6, 7) else bi + 1
            ai = ai + 1 if ai < 80 else ai + 5
    return best

def presland(p_val):
    return max(0.0, 1.0 - 82.6 * (p_val - 0.16) ** 2)

def dm01_tcmax(f):
    return 2.50 * J[f] * (TP[f] / 1000.0)

def main():
    rows = []
    with DATA_TSV.open() as fh:
        for r in csv.DictReader(fh, delimiter="\t"):
            rows.append({
                "i": int(r["i"]), "fam": int(r["fam"]),
                "tc": int(r["tc_x100"]) / 100.0, "tc_x100": int(r["tc_x100"]),
                "np": int(r["n_planes"]),
                "p": int(r["p_milli"]) / 1000.0 if int(r["p_milli"]) >= 0 else None,
                "p_milli": int(r["p_milli"]),
                "lata": int(r["lata_m"]) / 1000.0, "latc": int(r["latc_m"]) / 1000.0,
                "dens": int(r["dens_m"]) / 1000.0, "formula": r["formula"],
            })

    sha_tsv = hashlib.sha256(DATA_TSV.read_bytes()).hexdigest()

    exact_dups = len(rows) - len(set((r["fam"], r["tc_x100"], r["np"], r["p_milli"], r["lata"], r["latc"], r["dens"], r["formula"]) for r in rows))
    formula_dups = len(rows) - len(set(r["formula"] for r in rows))
    feat_tc_dups = len(rows) - len(set((r["fam"], r["tc_x100"], r["np"], r["p_milli"], r["lata"], r["latc"], r["dens"]) for r in rows))
    tr_formulas = set(r["formula"] for r in rows if r["fam"] != 3)
    te_formulas = set(r["formula"] for r in rows if r["fam"] == 3)
    overlap_formulas = len(tr_formulas & te_formulas)

    fam_max = {f: max(r["tc"] for r in rows if r["fam"] == f) for f in range(4)}
    fam_max_x100 = {f: max(r["tc_x100"] for r in rows if r["fam"] == f) for f in range(4)}

    # Exact 4-fold Leave-One-Family-Out CV using exact kernel recherche_loi
    lofo = []
    for hold in range(4):
        tr_fams = [f for f in range(4) if f != hold]
        mae_tr, tpl, a, b = recherche_loi_fams(rows, fam_max_x100, tr_fams)
        pred = eval_tpl(tpl, a, b, TP[hold], J[hold], np_famille(rows, hold)) / 100.0
        obs = fam_max[hold]
        base_pred = float(np.mean([fam_max[f] for f in tr_fams]))
        lofo.append({
            "holdout": NOMS[hold], "tpl": tpl, "a": a, "b": b,
            "train_mae_K": round(mae_tr / 100.0, 4),
            "pred_K": round(pred, 4), "obs_K": round(obs, 4),
            "abs_err_K": round(abs(pred - obs), 4),
            "base_pred_K": round(base_pred, 4),
            "base_abs_err_K": round(abs(base_pred - obs), 4),
        })

    obs4 = np.array([x["obs_K"] for x in lofo])
    pred4 = np.array([x["pred_K"] for x in lofo])
    base4 = np.array([x["base_pred_K"] for x in lofo])
    lofo_mae = float(np.mean(np.abs(pred4 - obs4)))
    lofo_base_mae = float(np.mean(np.abs(base4 - obs4)))
    lofo_r2 = float(1.0 - np.sum((obs4 - pred4)**2) / np.sum((obs4 - obs4.mean())**2))
    lofo_base_r2 = float(1.0 - np.sum((obs4 - base4)**2) / np.sum((obs4 - obs4.mean())**2))
    perms = list(itertools.permutations(pred4))
    lofo_perm_p = sum(1 for pr in perms if float(np.mean(np.abs(np.array(pr) - obs4))) <= lofo_mae + 1e-12) / len(perms)

    # Fixed template tpl=0 1-param LOFO-CV
    lofo_tpl0 = []
    for hold in range(4):
        tr_fams = [f for f in range(4) if f != hold]
        best_a = min(range(50, 401, 5), key=lambda a: sum(abs(cdiv(a*J[f]*TP[f],1000) - fam_max_x100[f]) for f in tr_fams))
        pred = cdiv(best_a * J[hold] * TP[hold], 1000) / 100.0
        obs = fam_max[hold]
        lofo_tpl0.append({"holdout": NOMS[hold], "a": best_a, "pred_K": round(pred, 4), "obs_K": obs, "abs_err_K": round(abs(pred - obs), 4)})
    lofo_tpl0_mae = float(np.mean([x["abs_err_K"] for x in lofo_tpl0]))
    lofo_tpl0_r2 = float(1.0 - np.sum((obs4 - np.array([x["pred_K"] for x in lofo_tpl0]))**2) / np.sum((obs4 - obs4.mean())**2))
    perms0 = list(itertools.permutations([x["pred_K"] for x in lofo_tpl0]))
    lofo_tpl0_perm_p = sum(1 for pr in perms0 if float(np.mean(np.abs(np.array(pr) - obs4))) <= lofo_tpl0_mae + 1e-12) / len(perms0)

    def eval_subset(key, label, pairs, ref_val, target_filter_used):
        P = np.array([x[0] for x in pairs], dtype=float)
        O = np.array([x[1] for x in pairs], dtype=float)
        n = len(O)
        mae = float(np.mean(np.abs(P - O)))
        rmse = float(np.sqrt(np.mean((P - O) ** 2)))
        ref_mae = float(np.mean(np.abs(ref_val - O)))
        gain = ref_mae - mae
        ss_res = float(np.sum((O - P) ** 2))
        ss_tot = float(np.sum((O - O.mean()) ** 2))
        r2 = float(1.0 - ss_res / ss_tot) if ss_tot > 0 else None
        r = float(np.corrcoef(P, O)[0, 1]) if (np.std(P) > 1e-12 and np.std(O) > 1e-12) else None

        rng = np.random.default_rng(20261231)
        B = 10000
        idx = rng.integers(0, n, size=(B, n))
        b_mae = np.mean(np.abs(P[idx] - O[idx]), axis=1)
        b_ref = np.mean(np.abs(ref_val - O[idx]), axis=1)
        b_gain = b_ref - b_mae
        ci_mae = [round(float(np.percentile(b_mae, 2.5)), 4), round(float(np.percentile(b_mae, 97.5)), 4)]
        ci_gain = [round(float(np.percentile(b_gain, 2.5)), 4), round(float(np.percentile(b_gain, 97.5)), 4)]

        if np.std(P) > 1e-12:
            perm_cnt = 0
            for _ in range(5000):
                if float(np.mean(np.abs(rng.permutation(P) - O))) <= mae + 1e-12:
                    perm_cnt += 1
            pval = (perm_cnt + 1) / 5001.0
            p_method = "permutation_5000"
        else:
            pval = float((np.sum(b_gain <= 0) + 1) / (B + 1))
            p_method = "paired_bootstrap_10000"

        return {
            "key": key, "label": label, "n": n,
            "target_filter_used": target_filter_used,
            "dm01_mae_K": round(mae, 4), "dm01_mae_ci95_K": ci_mae,
            "dm01_rmse_K": round(rmse, 4),
            "r2": round(r2, 4) if r2 is not None else None,
            "pearson_r": round(r, 4) if r is not None else None,
            "ref_mean_K": round(float(ref_val), 4),
            "ref_mae_K": round(ref_mae, 4),
            "mae_gain_K": round(gain, 4), "mae_gain_ci95_K": ci_gain,
            "p_value": pval, "p_method": p_method,
        }

    tr_orig, te_orig, lsco_p, lsco_p_obsmax, hbcco_all = [], [], [], [], []
    for r in rows:
        f = r["fam"]
        tm = dm01_tcmax(f)
        if r["p"] is not None:
            pr = tm * presland(r["p"])
            lsco_p.append((pr, r["tc"]))
            lsco_p_obsmax.append((fam_max[f] * presland(r["p"]), r["tc"]))
            tr_orig.append((pr, r["tc"]))
        else:
            if r["tc"] >= 0.85 * fam_max[f]:
                if f == 3:
                    te_orig.append((tm, r["tc"]))
                else:
                    tr_orig.append((tm, r["tc"]))
        if f == 3:
            hbcco_all.append((tm, r["tc"]))

    tr_mean_orig = float(np.mean([o for _, o in tr_orig]))
    tr_mean_all = float(np.mean([r["tc"] for r in rows if r["fam"] != 3]))
    lsco_p_mean = float(np.mean([o for _, o in lsco_p]))

    subsets = [
        eval_subset("H1_train_orig_N99", "Train LSCO+YBCO+BSCCO (protocole DM01 original, filtre >=85% Tc_max)", tr_orig, tr_mean_orig, True),
        eval_subset("H2_test_HBCCO_N8", "Test HBCCO (protocole DM01 original, filtre >=85% Tc_max_HBCCO)", te_orig, tr_mean_orig, True),
        eval_subset("H3_LSCO_known_p_N33_DM01", "LSCO dopage p connu uniquement (zero filtre cible, Tc_max=62.05 K)", lsco_p, lsco_p_mean, False),
        eval_subset("H4_LSCO_known_p_N33_obsMax", "LSCO dopage p connu uniquement (Presland avec Tc_max observe=45.20 K)", lsco_p_obsmax, lsco_p_mean, False),
        eval_subset("H5_HBCCO_all_N53_nofilter", "HBCCO complet (N=53, zero filtre cible, pred constante Tc_max=130 K)", hbcco_all, tr_mean_all, False),
    ]

    # Structural OLS baseline (confounding check)
    tr_rows_orig = [r for r in rows if r["fam"] != 3 and (r["p"] is not None or r["tc"] >= 0.85 * fam_max[r["fam"]])]
    te_rows_8 = [r for r in rows if r["fam"] == 3 and r["tc"] >= 0.85 * fam_max[3]]
    X_tr = np.array([[1.0, r["lata"], r["latc"], r["dens"], r["np"]] for r in tr_rows_orig])
    y_tr = np.array([r["tc"] for r in tr_rows_orig])
    beta, *_ = np.linalg.lstsq(X_tr, y_tr, rcond=None)
    ols_tr = X_tr @ beta
    X_te8 = np.array([[1.0, r["lata"], r["latc"], r["dens"], r["np"]] for r in te_rows_8])
    y_te8 = np.array([r["tc"] for r in te_rows_8])
    ols_te8 = X_te8 @ beta

    hypotheses = [
        {"id": "H1_train_orig_N99", "p": subsets[0]["p_value"], "zero_leakage": False, "status_v16": "INVALIDE_FILTRE_CIBLE", "note": "Filtre tc >= 0.85 * fam_max utilise la cible"},
        {"id": "H2_test_HBCCO_N8", "p": subsets[1]["p_value"], "zero_leakage": False, "status_v16": "INVALIDE_FILTRE_CIBLE", "note": "Filtre tc >= 0.85 * fam_max_HBCCO utilise la cible du test"},
        {"id": "H3_LSCO_known_p_N33_DM01", "p": subsets[2]["p_value"], "zero_leakage": True, "status_v16": "ECHEC_GAIN_MAE", "note": "Zero filtre cible; r=0.7774 mais MAE gain=-12.61 K (surestimation LSCO 62.05 vs 45.20 K)"},
        {"id": "H4_LSCO_known_p_N33_obsMax", "p": subsets[3]["p_value"], "zero_leakage": True, "status_v16": "REDECOUVERTE_PARTIELLE", "note": "Presland 1991 (zero filtre cible); forme dome confirmee (r=0.7774) mais MAE 9.54 vs moy 7.62 K"},
        {"id": "H5_HBCCO_all_N53_nofilter", "p": subsets[4]["p_value"], "zero_leakage": True, "status_v16": "ECHEC", "note": "Zero filtre cible; dopage p absent de 3DSC_MP pour HBCCO (gain=-11.59 K)"},
        {"id": "H6_LOFO_4fam_kernel_search", "p": lofo_perm_p, "zero_leakage": True, "status_v16": "SURVIT_LOFO_CV" if lofo_perm_p <= 0.05 else "NON_SIGNIFICATIF", "note": "LOFO-CV 4 familles sur les 8 gabarits exacts du noyau (zero filtre cible)"},
        {"id": "H7_LOFO_4fam_fixed_tpl0", "p": lofo_tpl0_perm_p, "zero_leakage": True, "status_v16": "SURVIT_LOFO_CV" if lofo_tpl0_perm_p <= 0.05 else "NON_SIGNIFICATIF", "note": "LOFO-CV 4 familles sur gabarit fixe Tc_max = a*J*(t'/t) (1 parametre)"},
    ]
    m = len(hypotheses)
    order = sorted(range(m), key=lambda k: hypotheses[k]["p"])
    prev = 1.0
    for rank_idx in range(m - 1, -1, -1):
        k = order[rank_idx]
        q = min(prev, hypotheses[k]["p"] * m / (rank_idx + 1))
        hypotheses[k]["q_bh"] = round(q, 6)
        hypotheses[k]["pass_bh_5pct"] = bool(q <= 0.05)
        prev = q

    out = {
        "challenge": "Discovered Materials Challenge DM01 (High-Tc Cuprate Superconductivity)",
        "dataset": "dm01_cup_index.tsv (extracted from 3DSC_MP, Sommer et al., Sci. Data 10, 816, 2023)",
        "dataset_sha256": sha_tsv,
        "total_rows": len(rows),
        "leakage_audit": {
            "exact_row_duplicates": exact_dups,
            "formula_duplicates": formula_dups,
            "feature_tc_duplicates_different_formula": feat_tc_dups,
            "train_test_formula_overlap": overlap_formulas,
            "target_encoding_in_features": False,
            "target_dependent_selection_filter": True,
            "target_filter_detail": "Le seuil arbitraire tc >= 0.85 * fam_max[f] utilise la cible tc (et fam_max[3] du jeu de test HBCCO) pour selectionner les 66 entrees sans dopage connu en entrainement et les 8 entrees de test HBCCO.",
        },
        "family_maxima_K": {NOMS[f]: fam_max[f] for f in range(4)},
        "lofo_cv_4fam_exact_kernel": {
            "folds": lofo,
            "lofo_mae_K": round(lofo_mae, 4),
            "lofo_base_mean_mae_K": round(lofo_base_mae, 4),
            "lofo_mae_gain_K": round(lofo_base_mae - lofo_mae, 4),
            "lofo_r2": round(lofo_r2, 4),
            "lofo_base_r2": round(lofo_base_r2, 4),
            "exact_perm_p_24": round(lofo_perm_p, 6),
        },
        "lofo_cv_4fam_fixed_tpl0": {
            "folds": lofo_tpl0,
            "lofo_mae_K": round(lofo_tpl0_mae, 4),
            "lofo_r2": round(lofo_tpl0_r2, 4),
            "exact_perm_p_24": round(lofo_tpl0_perm_p, 6),
        },
        "entry_subsets": subsets,
        "structural_ols_baseline": {
            "features": ["lata_A", "latc_A", "density_g_cm3", "n_planes"],
            "train_N99_mae_K": round(float(np.mean(np.abs(ols_tr - y_tr))), 4),
            "train_N99_r2": round(float(1.0 - np.sum((y_tr - ols_tr)**2)/np.sum((y_tr - y_tr.mean())**2)), 4),
            "test_HBCCO_N8_mae_K": round(float(np.mean(np.abs(ols_te8 - y_te8))), 4),
        },
        "benjamini_hochberg_fdr_5pct": hypotheses,
    }
    OUT_JSON.write_text(json.dumps(out, indent=2, ensure_ascii=False))
    print(json.dumps(out["lofo_cv_4fam_exact_kernel"], indent=2))
    print("\nBH FDR 5%:")
    for h in hypotheses:
        print(f"  {h['id']:30s} p={h['p']:.5g} q_bh={h['q_bh']:.5g} pass={h['pass_bh_5pct']} zero_leak={h['zero_leakage']} -> {h['status_v16']}")

if __name__ == "__main__":
    main()
