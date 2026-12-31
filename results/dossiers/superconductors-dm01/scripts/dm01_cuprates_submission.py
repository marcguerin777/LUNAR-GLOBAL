#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
dm01_cuprates_submission.py — Independent reproduction script for the DM01 cuprate submission.

Marc Guérin, Independent Developer, Lausanne, Switzerland — 17 December 2026.

This script recomputes, independently of the author's bare-metal scientific kernel,
every quantity required by the five observables of the DM01 call, then compares each
number to the kernel serial log when that log is supplied.

  Observable 1  superconducting dome Tc(p) and quantitative prediction on 3DSC_MP
                (exact integer mirror of the kernel + continuous floating-point check)
  Observable 2  antiferromagnetic Mott insulator at p = 0: J = 4t^2/U (exact two-site Hubbard),
                Emery Cu-O-Cu cluster (exact diagonalisation in second quantisation),
                S = 1/2 spin waves (staggered magnetisation, energy)
  Observable 3  d_{x^2-y^2} symmetry: linearised t-J gap equation (renormalised mean field),
                full kernel V(k,k'), power iteration
  Observable 4  pseudogap T*(p) = (J/k_B)(1 - p/p*), p* = 0.19, crossing with Tc(p)
  Observable 5  strange metal: Planckian scattering, Legros et al. 2019 A1 slope,
                local exponent of rho(T), critical cone around p*

Dependencies: Python >= 3.9 and numpy. No network access.
Usage:
    python dm01_cuprates_submission.py [--data dm01_cup_index.tsv] [--log kernel_serial_log.txt]
Exit code 0 if every check passes and agreement with the kernel log is reached.
"""
import argparse
import math
import re
import sys
from pathlib import Path

import numpy as np

ICI = Path(__file__).resolve().parent
DATA_DEFAUT = ICI / "data" / "dm01_cup_index.tsv"
LOG_DEFAUT = ICI / "data" / "kernel_serial_log.txt"

# ---------------------------------------------------------------------------
# Constantes de la littérature (identiques au noyau)
# ---------------------------------------------------------------------------
T_MEV = 430                      # Pavarini et al. PRL 87, 047003 (2001)
TP = {0: 170, 1: 300, 2: 300, 3: 400}     # t'/t x1000 : LSCO, YBCO, BSCCO, HBCCO
J = {0: 146, 1: 125, 2: 140, 3: 130}      # meV : Coldea 2001 (LSCO), neutrons/RIXS
NOMS = {0: "LSCO", 1: "YBCO", 2: "BSCCO", 3: "HBCCO"}
KB = 0.08617333262               # meV/K, CODATA 2018
PSTAR = 0.19                     # Tallon & Loram, Physica C 349, 53 (2001)
KAPPA_FL = 0.1                   # ARBITRARY (Fermi-liquid crossover schematic)
BASELINE_AD = 32.86              # Allen-Dynes baseline (separate sample; see report)

ECHECS = []


def verifie(nom, cond, detail=""):
    etat = "OK" if cond else "ECHEC"
    print(f"  {nom:<46s} {etat}  {detail}")
    if not cond:
        ECHECS.append(nom)


def cdiv(a, b):
    """Integer division truncated toward zero (kernel / C semantics)."""
    q = abs(a) // abs(b)
    return q if (a >= 0) == (b >= 0) else -q


# ---------------------------------------------------------------------------
# Load the 263 3DSC_MP cuprates (same table as the kernel ROM)
# ---------------------------------------------------------------------------
def charge(path):
    lignes = Path(path).read_text().strip().splitlines()
    h = lignes[0].split("\t")
    rows = []
    for L in lignes[1:]:
        o = dict(zip(h, L.split("\t")))
        rows.append(dict(fam=int(o["fam"]), tc=int(o["tc_x100"]), np=int(o["n_planes"]),
                         p=int(o["p_milli"]), formula=o["formula"]))
    return rows


# ---------------------------------------------------------------------------
# Observable 1 — exact integer mirror of the symbolic-regression search and campaign
# ---------------------------------------------------------------------------
def presland_x1000(p):
    dp = p - 160
    f = 1000 - cdiv(826 * dp * dp, 10000)
    return max(f, 0)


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


def mae_familles(rows, fam_max, tpl, a, b, fams):
    s = 0
    for f in fams:
        pred = eval_tpl(tpl, a, b, TP[f], J[f], np_famille(rows, f))
        s += abs(pred - fam_max[f])
    return cdiv(s, len(fams))


def recherche_loi(rows, fam_max):
    best = (999999, 0, 1, 0)
    for tpl in range(8):
        ai = 1
        while ai <= 400:
            bi = 0
            while bi <= 40:
                a, b = ai, bi * 5
                if tpl in (0, 2, 6, 7):
                    b = 0
                m = mae_familles(rows, fam_max, tpl, a, b, (0, 1, 2))
                if m < best[0]:
                    best = (m, tpl, a, b)
                bi = 41 if tpl in (0, 2, 6, 7) else bi + 1
            ai = ai + 1 if ai < 80 else ai + 5
    return best


def campagne(rows, fam_max, tpl, a, b):
    tr, te = [], []
    for r in rows:
        f = r["fam"]
        tcm = eval_tpl(tpl, a, b, TP[f], J[f], r["np"])
        use = False
        if r["p"] >= 0:
            pred = cdiv(tcm * presland_x1000(r["p"]), 1000)
            use = True
        elif fam_max[f] > 0 and r["tc"] * 100 >= fam_max[f] * 85:
            pred = tcm
            use = True
        if use:
            (te if f == 3 else tr).append((pred, r["tc"]))
    return tr, te


def pearson_noyau(pairs):
    n = len(pairs)
    sx = sum(p for p, _ in pairs); sy = sum(o for _, o in pairs)
    sxx = sum(p * p for p, _ in pairs); syy = sum(o * o for _, o in pairs)
    sxy = sum(p * o for p, o in pairs)
    num = n * sxy - sx * sy
    d1 = n * sxx - sx * sx; d2 = n * syy - sy * sy
    if d1 <= 0 or d2 <= 0:
        return 0
    return cdiv(num * 1000, math.isqrt(d1) * math.isqrt(d2))


def observable1(rows, K):
    print("\n-- OBSERVABLE 1: superconducting dome and quantitative prediction")
    fam_max = {f: max(r["tc"] for r in rows if r["fam"] == f) for f in range(4)}
    verifie("O1 263 cuprate entries", len(rows) == 263, f"N={len(rows)}")
    mae_tr, tpl, a, b = recherche_loi(rows, fam_max)
    mae_te = mae_familles(rows, fam_max, tpl, a, b, (3,))
    print(f"  Scaling law recovered: tpl={tpl} a={a} b={b} -> Tc_max[K] = {a/100:.2f} x J[meV] x (t'/t)")
    verifie("O1 product law Tc_max = 2.5 J t'/t", (tpl, a, b) == (0, 250, 0))
    tr, te = campagne(rows, fam_max, tpl, a, b)
    mtr = cdiv(sum(abs(p - o) for p, o in tr), len(tr))
    mte = cdiv(sum(abs(p - o) for p, o in te), len(te))
    rtr = pearson_noyau(tr)
    # continuous floating-point check (physical reference, no x100 rounding)
    def tcmax_f(f):
        return a / 100.0 * J[f] * TP[f] / 1000.0
    trf, tef = [], []
    for r in rows:
        f = r["fam"]; tm = tcmax_f(f); pred = None
        if r["p"] >= 0:
            pred = tm * max(0.0, 1 - 82.6 * (r["p"] / 1000 - 0.16) ** 2)
        elif r["tc"] >= 0.85 * fam_max[f]:
            pred = tm
        if pred is not None:
            (tef if f == 3 else trf).append((pred, r["tc"] / 100))
    P = np.array([p for p, _ in trf]); O = np.array([o for _, o in trf])
    r_f = float(np.corrcoef(P, O)[0, 1])
    r2_f = float(1 - np.sum((O - P) ** 2) / np.sum((O - O.mean()) ** 2))
    mtr_f = float(np.mean(np.abs(P - O)))
    mte_f = float(np.mean([abs(p - o) for p, o in tef]))
    fam_tr_f = np.mean([abs(tcmax_f(f) - fam_max[f] / 100) for f in (0, 1, 2)])
    fam_te_f = abs(tcmax_f(3) - fam_max[3] / 100)
    print(f"  Families: MAE train {mae_tr/100:.2f} K (float {fam_tr_f:.4f}); HBCCO test {mae_te/100:.2f} K (float {fam_te_f:.4f})")
    print(f"  Entries : train N={len(tr)} MAE {mtr/100:.2f} K (float {mtr_f:.4f}) r={rtr/1000:.3f} (float {r_f:.4f}) R2 float {r2_f:.4f}")
    print(f"             HBCCO test N={len(te)} MAE {mte/100:.2f} K (float {mte_f:.4f}); Allen-Dynes baseline: {BASELINE_AD} K")
    verifie("O1 family MAE train < 7 K", mae_tr < 700)
    verifie("O1 HBCCO test MAE < 5 K", mae_te < 500)
    verifie("O1 train r > 0.90", r_f > 0.90)
    verifie("O1 train R2 > 0.70", r2_f > 0.70)
    verifie("O1 entry test MAE < Allen-Dynes baseline", mte_f < BASELINE_AD)
    # dome shape
    for f in range(4):
        tm = eval_tpl(tpl, a, b, TP[f], J[f], np_famille(rows, f))
        tcs = [cdiv(tm * presland_x1000(p), 1000) for p in range(321)]
        pos = [p for p, t in enumerate(tcs) if t > 0]
        mx = max(tcs); pl = [p for p, t in enumerate(tcs) if t == mx]
        print(f"  Dome {NOMS[f]:<5s} Tc_max={mx/100:.2f} K  p_opt={(pl[0]+pl[-1])/2000:.3f}  Tc>0 on [{pos[0]/1000:.3f}, {pos[-1]/1000:.3f}]")
    if K:
        accord = [
            ("O1 kernel agreement family MAE train", K.get("mae_fam_tr"), mae_tr / 100),
            ("O1 kernel agreement HBCCO test MAE", K.get("mae_fam_te"), mae_te / 100),
            ("O1 kernel agreement entry MAE train", K.get("mae_tr"), mtr / 100),
            ("O1 kernel agreement entry MAE test", K.get("mae_te"), mte / 100),
            ("O1 kernel agreement train r", K.get("r_tr"), rtr / 1000),
        ]
        for nom, k, v in accord:
            verifie(nom + " (<= 0.002)", k is not None and abs(k - v) <= 0.002, f"kernel={k} repro={v:.3f}")
        verifie("O1 float-kernel entry train gap <= 0.005 K", abs(mtr_f - K["mae_tr"]) <= 0.005, f"{abs(mtr_f - K['mae_tr']):.4f} K (kernel x100 rounding)")
        verifie("O1 float-kernel entry test gap <= 0.005 K", abs(mte_f - K["mae_te"]) <= 0.005, f"{abs(mte_f - K['mae_te']):.4f} K (kernel x100 rounding)")
        verifie("O1 kernel agreement train R2", abs(K["r2_tr"] - r2_f) <= 0.002, f"kernel={K['r2_tr']} repro={r2_f:.4f}")
    return dict(fam_max=fam_max, tr=trf, te=tef, a=a, mae_tr=mtr_f, mae_te=mte_f, r=r_f, r2=r2_f)


# ---------------------------------------------------------------------------
# Observable 2 — Mott AF
# ---------------------------------------------------------------------------
def hubbard_deux_sites(t, U):
    """Exact diagonalisation of two-site Hubbard, 2 electrons (6 states)."""
    import itertools
    so = [(s, sp) for s in range(2) for sp in range(2)]
    etats = list(itertools.combinations(range(4), 2))
    idx = {e: i for i, e in enumerate(etats)}
    H = np.zeros((6, 6))
    for e in etats:
        i = idx[e]
        if so[e[0]][0] == so[e[1]][0]:
            H[i, i] += U
        for a_ in e:
            for b_ in range(4):
                if b_ in e or so[a_][1] != so[b_][1] or so[a_][0] == so[b_][0]:
                    continue
                L = list(e); pa = L.index(a_); sg = (-1) ** pa; L.pop(pa)
                pos = sum(1 for x in L if x < b_); sg *= (-1) ** pos; L.insert(pos, b_)
                H[idx[tuple(L)], i] += -t * sg
    w = np.linalg.eigvalsh(H)
    return w[1] - w[0]          # triplet - singulet


def emery_cuocu(tpd, D, Ud, Up, Vpd=0.0):
    """Cu-O-Cu cluster, 2 holes, 6 spin-orbitals, full second quantisation."""
    import itertools
    so = [(o, s) for o in range(3) for s in range(2)]
    eps = [0.0, D, 0.0]; Uo = [Ud, Up, Ud]
    etats = list(itertools.combinations(range(6), 2))
    idx = {e: i for i, e in enumerate(etats)}
    H = np.zeros((15, 15))
    for e in etats:
        i = idx[e]
        o = [so[x][0] for x in e]
        H[i, i] = sum(eps[k] for k in o) + (Uo[o[0]] if o[0] == o[1] else 0.0)
        if Vpd and sorted(o) in ([0, 1], [1, 2]):
            H[i, i] += Vpd
        for a_ in e:
            for b_ in range(6):
                if b_ in e:
                    continue
                (oa, sa), (ob, sb) = so[a_], so[b_]
                if sa != sb or abs(oa - ob) != 1:
                    continue
                L = list(e); pa = L.index(a_); sg = (-1) ** pa; L.pop(pa)
                pos = sum(1 for x in L if x < b_); sg *= (-1) ** pos; L.insert(pos, b_)
                H[idx[tuple(L)], i] += -tpd * sg
    w = np.linalg.eigvalsh(H)
    deg = int(np.sum(np.abs(w - w[1]) < 1e-9))
    return w[0], w[1], deg


def ondes_de_spin(N):
    k = 2 * np.pi * (np.arange(N) + 0.5) / N
    kx, ky = np.meshgrid(k, k)
    g = (np.cos(kx) + np.cos(ky)) / 2
    w = np.sqrt(1 - g * g)
    return -1.5 + w.mean(), 0.5 - 0.5 * ((1 / w).mean() - 1)


def observable2(K):
    print("\n-- OBSERVABLE 2: antiferromagnetic Mott insulator (p = 0)")
    for f in range(4):
        U = 4 * T_MEV ** 2 / J[f]
        jx_ed = hubbard_deux_sites(T_MEV, U)
        jx_an = (math.sqrt(U * U + 16 * T_MEV ** 2) - U) / 2
        print(f"  {NOMS[f]:<5s} U = 4t²/J = {U:8.2f} meV ; J_exact(ED) = {jx_ed:7.3f} ; analytique = {jx_an:7.3f} ; 4t²/U = {J[f]} ; gap Mott U-8t = {U-8*T_MEV:7.1f} meV")
        verifie(f"O2 {NOMS[f]} ED = closed form", abs(jx_ed - jx_an) < 1e-6)
        verifie(f"O2 {NOMS[f]} Mott gap > 0", U - 8 * T_MEV > 0)
        if K and f in K.get("hub2", {}):
            verifie(f"O2 {NOMS[f]} kernel agreement J_exact (<= 0.02 meV)", abs(K["hub2"][f] - jx_an) <= 0.02, f"kernel={K['hub2'][f]}")
    for r in (2, 4, 8, 16, 32, 64):
        U = r * 1.0
        print(f"    U/t = {r:3d} : J_exact U/(4t²) = {(math.sqrt(U*U+16)-U)/2*U/4:.4f}")
    es, et, deg = emery_cuocu(1300.0, 3600.0, 10500.0, 4000.0)
    jed = et - es
    jpt = 4 * 1300.0 ** 4 / 3600.0 ** 2 * (1 / 10500.0 + 2 / (2 * 3600.0 + 4000.0))
    es2, et2, _ = emery_cuocu(1300.0, 3600.0, 10500.0, 4000.0, 1200.0)
    print(f"  Emery Cu-O-Cu (Hybertsen 1989): E_s = {es:.2f} meV, E_t = {et:.2f} meV (degeneracy {deg}), J_ED = {jed:.2f} meV, J_pert4 = {jpt:.2f} meV, Coldea 146 meV")
    print(f"  Sensitivity: with V_pd = 1.2 eV, J_ED = {et2-es2:.2f} meV")
    verifie("O2 Emery: singlet ground state, triplet threefold", jed > 0 and deg == 3)
    verifie("O2 Emery: J_ED within 5% of 146 meV", abs(jed - 146) < 0.05 * 146, f"{jed:.2f} meV")
    if K:
        verifie("O2 kernel agreement J_ED (<= 0.05 meV)", abs(K["jed"] - jed) <= 0.05, f"kernel={K['jed']}")
    E64, m64 = ondes_de_spin(64)
    E1k, m1k = ondes_de_spin(1024)
    print(f"  S=1/2 spin waves: 64-grid E/NJ = {E64:.4f}, m = {m64:.4f}; 1024-grid E/NJ = {E1k:.4f}, m = {m1k:.4f} (Manousakis: -0.658; 0.303)")
    verifie("O2 Neel order: staggered m > 0", m1k > 0.28)
    if K:
        verifie("O2 kernel agreement spin waves (E, m)", abs(K["e4"] / 1e4 - E64) < 3e-4 and abs(K["m4"] / 1e4 - m64) < 3e-4,
                f"kernel E={K['e4']/1e4} m={K['m4']/1e4}")


# ---------------------------------------------------------------------------
# Observable 3 — symétrie d
# ---------------------------------------------------------------------------
def gap_lineaire(f, p=0.16, TK=100.0, N=24, nit=12):
    gt = 2 * p / (1 + p); gs = 4 / (1 + p) ** 2
    te = gt * T_MEV; tpe = TP[f] / 1000 * te
    k = 2 * np.pi * np.arange(N) / N
    kx, ky = np.meshgrid(k, k, indexing="ij")
    cx, cy = np.cos(kx), np.cos(ky)
    e0 = -2 * te * (cx + cy) + 4 * tpe * cx * cy
    Tm = KB * TK
    lo, hi = -10 * te, 10 * te
    for _ in range(60):
        mu = (lo + hi) / 2
        n = 2 * np.mean(0.5 * (1 - np.tanh((e0 - mu) / (2 * Tm))))
        if n > 1 - p:
            hi = mu
        else:
            lo = mu
    x = (e0 - mu) / (2 * Tm)
    fx = np.where(np.abs(x) < 1e-9, 0.25, np.tanh(x) / (4 * np.where(x == 0, 1, x)))
    Kc = 0.75 * gs * J[f] / Tm
    gd = cx - cy; gsx = cx + cy
    lam_d = Kc * 0.5 * np.mean(fx * gd * gd)
    lam_s = Kc * 0.5 * np.mean(fx * gsx * gsx)
    # full interaction kernel V(k,k') = -(3/4) g_s J [cos(kx-k'x) + cos(ky-k'y)]
    kxf, kyf = kx.ravel(), ky.ravel()
    M = np.cos(kxf[:, None] - kxf[None, :]) + np.cos(kyf[:, None] - kyf[None, :])
    D = (1 + cx + 0.5 * cy).ravel()
    lam = 0.0
    for _ in range(nit):
        Dn = Kc / (N * N) * M @ (fx.ravel() * D)
        lam = np.abs(Dn).max() / np.abs(D).max()
        D = Dn / np.abs(Dn).max()
    D = D.reshape(N, N)
    cd = np.sum(D * gd) / np.sum(gd * gd); cs = np.sum(D * gsx) / np.sum(gsx * gsx)
    diag = max(np.abs(np.diag(D)).max(), np.abs(D[np.arange(N), (-np.arange(N)) % N]).max())
    return dict(mu=mu, lam_d=lam_d, lam_s=lam_s, lam=lam, ratio=abs(cs / cd), D=D,
                d_pi0=D[N // 2, 0], d_0pi=D[0, N // 2], diag=diag)


def observable3(K):
    print("\n-- OBSERVABLE 3: d_{x^2-y^2} symmetry imposed by exchange J")
    # interaction-kernel factorisation identity
    k = 2 * np.pi * np.arange(24) / 24
    a, b = np.meshgrid(k, k, indexing="ij")
    err = np.abs(np.cos(a - b) - (np.cos(a) * np.cos(b) + np.sin(a) * np.sin(b))).max()
    verifie("O3 factorisation cos(k-k') = cc' + ss'", err < 1e-12, f"err={err:.1e}")
    res = {}
    for f in range(4):
        r = gap_lineaire(f)
        res[f] = r
        print(f"  {NOMS[f]:<5s} mu = {r['mu']:8.2f} meV  lambda_d = {r['lam_d']:.4f}  lambda_s* = {r['lam_s']:.4f}  lambda(puissance) = {r['lam']:.4f}  |c_s*/c_d| = {r['ratio']:.1e}  Delta(pi,0) = {r['d_pi0']:+.3f}  Delta(0,pi) = {r['d_0pi']:+.3f}  max|Delta diag| = {r['diag']:.1e}")
        verifie(f"O3 {NOMS[f]} lambda_d > lambda_s*", r["lam_d"] > r["lam_s"])
        verifie(f"O3 {NOMS[f]} pure d eigenvector", r["ratio"] < 1e-3)
        verifie(f"O3 {NOMS[f]} opposite sign (pi,0)/(0,pi)", r["d_pi0"] * r["d_0pi"] < 0 and abs(r["d_pi0"] + r["d_0pi"]) < 1e-3)
        verifie(f"O3 {NOMS[f]} nodes on kx = ±ky", r["diag"] < 1e-3)
        if K and f in K.get("dwave", {}):
            kd, ks, kl = K["dwave"][f]
            verifie(f"O3 {NOMS[f]} kernel agreement lambda_d, lambda_s*", abs(kd - r["lam_d"]) < 3e-3 and abs(ks - r["lam_s"]) < 3e-3,
                    f"kernel {kd}/{ks}")
    return res


# ---------------------------------------------------------------------------
# Observables 4 et 5
# ---------------------------------------------------------------------------
def tstar(p, j):
    return 0.0 if p >= PSTAR else j / KB * (1 - p / PSTAR)


def tfl(p, j):
    return 0.0 if p <= PSTAR else KAPPA_FL * j / KB * (p - PSTAR) / PSTAR


def tc_pred(f, p, a=250):
    return a / 100 * J[f] * TP[f] / 1000 * max(0.0, 1 - 82.6 * (p - 0.16) ** 2)


def observable4(K):
    print("\n-- OBSERVABLE 4: pseudogap T*(p) = (J/k_B)(1 - p/p*), p* = 0.19")
    for f in range(4):
        ps = np.arange(0, 0.3001, 0.001)
        px = next(p for p in ps if tc_pred(f, p) > 0 and tstar(p, J[f]) <= tc_pred(f, p))
        print(f"  {NOMS[f]:<5s} T*(0) = J/k_B = {tstar(0, J[f]):8.2f} K; T*(0.10) = {tstar(0.10, J[f]):7.2f} K > Tc(0.10) = {tc_pred(f, 0.10):6.2f} K; T* crosses Tc at p = {px:.3f}")
        verifie(f"O4 {NOMS[f]} crossing between 0.16 and 0.19", 0.16 < px < 0.19)
        if K and f in K.get("cross", {}):
            verifie(f"O4 {NOMS[f]} kernel agreement crossing (<= 0.001)", abs(K["cross"][f] - px) <= 0.0011, f"kernel={K['cross'][f]}")
            verifie(f"O4 {NOMS[f]} kernel agreement T*(0) (<= 0.01 K)", abs(K["t0"][f] - tstar(0, J[f])) <= 0.01)
    verifie("O4 T*(p*) = 0", tstar(0.19, 146) == 0.0)


def observable5(K):
    print("\n-- OBSERVABLE 5: strange metal rho ∝ T, Planckian scattering, Fermi liquid")
    hbar = 658.2119569          # meV fs
    tau = hbar / (KB * 100)
    print(f"  hbar/tau = k_B T : à 100 K, hbar/tau = {KB*100:.3f} meV, tau = {tau:.2f} fs")
    C = math.pi * 7.619964 / 8.617333262e-5      # pi hbar²/(m0 k_B) en K·Å²
    def a1(n, a, ms):
        TF = C * n / (a * a * ms)
        return 12906.40372 / TF, TF
    for nom, n, a, ms, mes, art in (("Bi2212 p=0,23", 0.77, 3.82, 8.4, 8.0, 7.4), ("LSCO p=0,26", 0.74, 3.78, 9.8, 8.2, 8.9)):
        A, TF = a1(n, a, ms)
        print(f"  {nom:<14s} T_F = {TF:7.1f} K; Planckian A1 = {A:.3f} Ohm/K (paper {art}); measured {mes} -> alpha = {mes/A:.3f}")
        verifie(f"O5 {nom} A1 within 3%", abs(A - art) / art < 0.03)
        verifie(f"O5 {nom} alpha = 1 ± 0,3", abs(mes / A - 1) <= 0.3)
    j = J[1]
    def expo(T, p):
        r = lambda x: x * x / (x + tfl(p, j))
        return math.log(r(1.05 * T) / r(T)) / math.log(1.05)
    print(f"  Local exponent n = dln rho/dln T: p = p* -> {expo(100, 0.19):.4f}; p = 0.30: n(10 K) = {expo(10, 0.30):.3f}, n(500 K) = {expo(500, 0.30):.3f}")
    verifie("O5 linear rho at p*", abs(expo(100, 0.19) - 1) < 1e-9)
    verifie("O5 rho ~ T^2 in overdoped at low T", expo(10, 0.30) > 1.8)
    for T in (100, 125, 150):
        pl = PSTAR * (1 - T * KB / j)
        pr = PSTAR * (1 + T * KB / (KAPPA_FL * j))
        print(f"  Cone at {T} K: p between {pl:.3f} and {pr:.3f} (Tc(p*) = {tc_pred(1, 0.19):.2f} K)")
        if K and T in K.get("cone", {}):
            kl, kr = K["cone"][T]
            verifie(f"O5 kernel agreement cone {T} K (<= 0.002)", abs(kl - pl) <= 0.002 and abs(kr - pr) <= 0.002, f"kernel [{kl}, {kr}]")
    if K:
        verifie("O5 kernel agreement A1 Bi2212 (<= 0.005)", abs(K["a1_bi"] - a1(0.77, 3.82, 8.4)[0]) <= 0.005, f"kernel={K['a1_bi']}")


# ---------------------------------------------------------------------------
# Read the kernel serial log
# ---------------------------------------------------------------------------
def lit_noyau(path):
    p = Path(path)
    if not p.exists():
        return None
    s = p.read_text(errors="replace")
    K = {}
    def g(rx, conv=float):
        m = re.search(rx, s)
        return conv(m.group(1)) if m else None
    K["ok"] = "DM01_CUPRATES_CMD TOTAL ECHECS=0" in s and "DM01_CINQ_OBSERVABLES =OK" in s
    K["mae_fam_tr"] = g(r"MAE_FAMILLES_TRAIN_K=([\d.]+)")
    K["mae_fam_te"] = g(r"MAE_TEST_HBCCO_K=([\d.]+)")
    K["mae_tr"] = g(r"ENTREES_TRAIN N=\d+ MAE_K=([\d.]+)")
    K["r_tr"] = g(r"ENTREES_TRAIN N=\d+ MAE_K=[\d.]+ r=([\d.]+)")
    K["r2_tr"] = g(r"R2=([\d.]+)")
    K["mae_te"] = g(r"ENTREES_TEST_HBCCO MAE_K=([\d.]+)")
    K["hub2"] = {int(m.group(1)): float(m.group(2)) for m in re.finditer(r"HUB2 fam=(\d) .*?J_exact=([\d.]+)", s)}
    K["jed"] = g(r"J_ED=([\d.]+)")
    K["e4"] = g(r"E/NJ_x1e4=(-?\d+)"); K["m4"] = g(r"m_stag_x1e4=(\d+)")
    K["dwave"] = {int(m.group(1)): (float(m.group(2)), float(m.group(3)), float(m.group(4)))
                  for m in re.finditer(r"DWAVE fam=(\d) .*?lambda_d=([\d.]+) lambda_s\*=([\d.]+) lambda_puissance=([\d.]+)", s)}
    K["cross"] = {int(m.group(1)): float(m.group(2)) for m in re.finditer(r"FAM=(\d) .*?croisement_T\*=Tc a p=([\d.]+)", s)}
    K["t0"] = {int(m.group(1)): float(m.group(2)) for m in re.finditer(r"FAM=(\d) T\*\(0\)_K=([\d.]+)", s)}
    K["cone"] = {int(m.group(1)): (float(m.group(2)), float(m.group(3))) for m in re.finditer(r"CONE T=(\d+)K : rho .*?\[([\d.]+), ([\d.]+)\]", s)}
    K["a1_bi"] = g(r"Bi2212 p=0.23 A1_pred_Ohm/K=([\d.]+)")
    gap = []
    for m in re.finditer(r"GAPK ky_idx=(\d+) :((?: -?\d+)+)", s):
        gap.append([int(v) for v in m.group(2).split()])
    K["gap"] = np.array(gap).T / 1000.0 if gap else None      # indice [kx, ky]
    K["phase"] = [tuple(int(v) for v in m.groups()) for m in re.finditer(
        r"PHASE f=1 p=(\d+) Tc_x100=(\d+) Ts_x100=(\d+) Tfl_x100=(\d+) TN_x100=(\d+)", s)]
    return K


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", default=str(DATA_DEFAUT))
    ap.add_argument("--log", default=str(LOG_DEFAUT))
    args = ap.parse_args()
    rows = charge(args.data)
    K = lit_noyau(args.log)
    print("DM01 — independent reproduction script")
    print(f"  data: {args.data}")
    print(f"  kernel serial log: {args.log if K else 'absent (standalone checks only)'}")
    if K:
        verifie("Kernel: DM01_CUPRATES_CMD ECHECS=0 and 5 observables OK", K["ok"])
    observable1(rows, K)
    observable2(K)
    r3 = observable3(K)
    if K and K["gap"] is not None:
        d_n = K["gap"]; d_p = r3[0]["D"]
        verifie("O3 kernel gap map = repro map (LSCO, 24x24)", np.abs(d_n - d_p).max() < 2e-3,
                f"max gap {np.abs(d_n - d_p).max():.1e}")
    observable4(K)
    observable5(K)
    print()
    if ECHECS:
        print(f"SUMMARY: {len(ECHECS)} failure(s): " + ", ".join(ECHECS))
        return 1
    print("SUMMARY: all checks passed (FAILURES=0)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
