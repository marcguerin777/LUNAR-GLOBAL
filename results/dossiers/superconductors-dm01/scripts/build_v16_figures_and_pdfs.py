#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_v16_figures_and_pdfs.py — Genere les schemas d'architecture en blocs, les figures
d'audit V16 (FR + EN) et les deux rapports PDF prets pour laboratoire (FR + EN, format A5
lisible sur telephone et PC) pour le paquet V16 de DM01 (Discovered Materials Challenge DM01).
"""
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import numpy as np

from reportlab.lib.pagesizes import A5
from reportlab.lib.units import mm
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_JUSTIFY, TA_LEFT
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase.pdfmetrics import registerFontFamily
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Image, Table, TableStyle, KeepTogether,
)

ROOT = Path(__file__).resolve().parent.parent
FDIR = ROOT / "figures_3d"
RDIR = ROOT / "reports"
RDIR.mkdir(exist_ok=True)
AUDIT = json.loads((ROOT / "audit_data" / "v16_audit_results.json").read_text())

FD = "/usr/share/fonts/truetype/dejavu/"
pdfmetrics.registerFont(TTFont("DVSerif", FD + "DejaVuSerif.ttf"))
pdfmetrics.registerFont(TTFont("DVSerif-B", FD + "DejaVuSerif-Bold.ttf"))
pdfmetrics.registerFont(TTFont("DVSerif-I", FD + "DejaVuSerif.ttf"))
pdfmetrics.registerFont(TTFont("DVSans", FD + "DejaVuSans.ttf"))
pdfmetrics.registerFont(TTFont("DVSans-B", FD + "DejaVuSans-Bold.ttf"))
pdfmetrics.registerFont(TTFont("DVMono", FD + "DejaVuSansMono.ttf"))
registerFontFamily("DVSerif", normal="DVSerif", bold="DVSerif-B", italic="DVSerif-I")

def make_arch_diagram(lang, out_png):
    fig, ax = plt.subplots(figsize=(8.6, 3.65), dpi=220)
    ax.set_xlim(0, 10.8)
    ax.set_ylim(0, 4.6)
    ax.axis("off")

    if lang == "fr":
        title = "Architecture de calcul et de vérification V16 (Défi Discovered Materials DM01)"
        boxes = [
            (0.15, 2.55, 2.35, 1.45, "#EEF3F8", "#2B4C7E",
             "1. Données source", "Base 3DSC_MP (263 cuprates)\n4 familles : LSCO, YBCO,\nBSCCO, HBCCO\n+ 5 .cif COD expérimentaux"),
            (2.85, 2.55, 2.40, 1.45, "#EEF6EE", "#2E6B3E",
             "2. Noyau nu LUNAR OS", "Exécution bare-metal x86_64\nArithmétique virgule fixe\nRecherche symbolique (8 gabarits)\n+ 5 observables physiques"),
            (5.60, 2.55, 2.35, 1.45, "#FDF3E7", "#A35A17",
             "3. Audit V16 indépendant", "Recalcul double précision\nLOFO-CV 4 familles, Bootstrap\nBenjamini-Hochberg FDR 5 %\nContrôle fuite & doublons"),
            (8.30, 2.55, 2.35, 1.45, "#F4EEF8", "#5E3A7A",
             "4. Paquet laboratoire", "5 .cif / .xyz + liaisons CSV\nRendus 3D PNG + SHA-256\nProtocole de réfutation\nRapports PDF FR / EN"),
            (0.55, 0.30, 9.70, 1.35, "#F7F7F7", "#555555",
             "Garde-fous non négociables (règles V16)",
             "Zéro fuite découverte / évaluation (filtre cible 85 % signalé et écarté)  |  Double vérification indépendante (écart noyau <= 0,0025 K)\n"
             "Comparaison aux références (moyenne LOFO, régression linéaire structurale)  |  Résultats négatifs et limites conservés intégralement"),
        ]
    else:
        title = "Computation and V16 Verification Architecture (Discovered Materials Challenge DM01)"
        boxes = [
            (0.15, 2.55, 2.35, 1.45, "#EEF3F8", "#2B4C7E",
             "1. Source Data", "3DSC_MP dataset (263 cuprates)\n4 families: LSCO, YBCO,\nBSCCO, HBCCO\n+ 5 experimental COD .cif files"),
            (2.85, 2.55, 2.40, 1.45, "#EEF6EE", "#2E6B3E",
             "2. Bare-Metal LUNAR OS", "x86_64 bare-metal execution\nFixed-point arithmetic\nSymbolic search (8 templates)\n+ 5 physical observables"),
            (5.60, 2.55, 2.35, 1.45, "#FDF3E7", "#A35A17",
             "3. Independent V16 Audit", "Float64 recomputation\n4-family LOFO-CV, Bootstrap\nBenjamini-Hochberg FDR 5%\nLeakage & duplicate check"),
            (8.30, 2.55, 2.35, 1.45, "#F4EEF8", "#5E3A7A",
             "4. Laboratory Pack", "5 .cif / .xyz + bond CSVs\n3D PNG renders + SHA-256\nFalsifiable test protocol\nFR / EN PDF reports"),
            (0.55, 0.30, 9.70, 1.35, "#F7F7F7", "#555555",
             "Non-negotiable V16 safeguards",
             "Zero train/eval leakage (85% target-selection filter flagged and rejected)  |  Double independent verification (kernel gap <= 0.0025 K)\n"
             "Confounding & baseline checks (LOFO mean, structural OLS)  |  Negative results and limits reported in full"),
        ]

    ax.text(5.4, 4.35, title, ha="center", va="center", fontsize=10.2, fontweight="bold", color="#1A1A1A")
    for x, y, w, h, fc, ec, head, body in boxes:
        rect = patches.FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.05,rounding_size=0.1",
                                      facecolor=fc, edgecolor=ec, linewidth=1.3)
        ax.add_patch(rect)
        ax.text(x + w/2, y + h - 0.18, head, ha="center", va="top", fontsize=7.8, fontweight="bold", color=ec)
        ax.text(x + w/2, y + h - 0.45, body, ha="center", va="top", fontsize=6.5, color="#222222", linespacing=1.35)

    for x0, x1 in [(2.53, 2.82), (5.28, 5.57), (7.98, 8.27)]:
        ax.annotate("", xy=(x1, 3.27), xytext=(x0, 3.27),
                    arrowprops=dict(arrowstyle="->", color="#333333", lw=1.4))
    ax.annotate("", xy=(6.77, 2.52), xytext=(6.77, 1.68),
                arrowprops=dict(arrowstyle="->", color="#555555", lw=1.2, ls="--"))

    fig.tight_layout(pad=0.2)
    fig.savefig(out_png, dpi=220, bbox_inches="tight", facecolor="white")
    plt.close(fig)

def make_v16_audit_chart(lang, out_png):
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.8, 3.4), dpi=220)

    folds = AUDIT["lofo_cv_4fam_exact_kernel"]["folds"]
    obs = [f["obs_K"] for f in folds]
    pred = [f["pred_K"] for f in folds]
    base = [f["base_pred_K"] for f in folds]
    names = [f["holdout"] for f in folds]

    ax1.plot([30, 145], [30, 145], ls="--", color="#888888", lw=1.0, label="y = x")
    ax1.scatter(obs, base, color="#999999", marker="s", s=45, label="LOFO mean" if lang=="en" else "Moyenne LOFO")
    ax1.scatter(obs, pred, color="#1F5A96", marker="o", s=65, zorder=5, label="DM01 LOFO (MAE 6.24 K)" if lang=="en" else "DM01 LOFO (MAE 6,24 K)")
    offsets = [(6, -10), (-34, 6), (6, -10), (-38, -12)]
    for nm, xo, yp, (dx, dy) in zip(names, obs, pred, offsets):
        ax1.annotate(nm, (xo, yp), xytext=(dx, dy), textcoords="offset points", fontsize=7.4, fontweight="bold", color="#1F5A96")
    ax1.set_xlim(35, 145); ax1.set_ylim(35, 145)
    ax1.set_xlabel("Observed Tc_max (K)" if lang=="en" else "Tc_max observée (K)", fontsize=8.4)
    ax1.set_ylabel("Out-of-fold predicted Tc_max (K)" if lang=="en" else "Tc_max prédite hors pli (K)", fontsize=8.4)
    ax1.set_title("A. 4-Family LOFO-CV (R² = 0.9155)" if lang=="en" else "A. LOFO-CV 4 familles (R² = 0,9155)", fontsize=8.8, fontweight="bold")
    ax1.grid(alpha=0.25)
    ax1.legend(fontsize=6.9, loc="upper left")
    ax1.tick_params(labelsize=7.4)

    subs = {s["key"]: s for s in AUDIT["entry_subsets"]}
    labels = (
        ["LOFO 4 fam.\n(no leak)", "HBCCO N=8\n(85% filter*)", "OLS struct.\nHBCCO N=8", "LSCO p known\nN=33 (DM01)", "HBCCO all\nN=53 (no filt.)"]
        if lang == "en" else
        ["LOFO 4 fam.\n(zéro fuite)", "HBCCO N=8\n(filtre 85%*)", "OLS struct.\nHBCCO N=8", "LSCO p connu\nN=33 (DM01)", "HBCCO total\nN=53 (0 filtre)"]
    )
    maes = [
        AUDIT["lofo_cv_4fam_exact_kernel"]["lofo_mae_K"],
        subs["H2_test_HBCCO_N8"]["dm01_mae_K"],
        AUDIT["structural_ols_baseline"]["test_HBCCO_N8_mae_K"],
        subs["H3_LSCO_known_p_N33_DM01"]["dm01_mae_K"],
        subs["H5_HBCCO_all_N53_nofilter"]["dm01_mae_K"],
    ]
    cols = ["#2E6B3E", "#D9822B", "#7A7A7A", "#C0392B", "#C0392B"]
    y_pos = np.arange(len(labels))
    ax2.barh(y_pos, maes, color=cols, height=0.56, alpha=0.9)
    cis = [
        None,
        subs["H2_test_HBCCO_N8"]["dm01_mae_ci95_K"],
        None,
        subs["H3_LSCO_known_p_N33_DM01"]["dm01_mae_ci95_K"],
        subs["H5_HBCCO_all_N53_nofilter"]["dm01_mae_ci95_K"],
    ]
    for yi, mval, ci in zip(y_pos, maes, cis):
        x_txt = mval + 1.5
        if ci is not None:
            ax2.errorbar(mval, yi, xerr=[[mval - ci[0]], [ci[1] - mval]], fmt="none", ecolor="#111111", elinewidth=1.1, capsize=2.5)
            x_txt = max(mval, ci[1]) + 1.5
        ax2.text(x_txt, yi, f"{mval:.2f} K", va="center", fontsize=7.0, fontweight="bold")
    ax2.set_yticks(y_pos)
    ax2.set_yticklabels(labels, fontsize=7.0)
    ax2.invert_yaxis()
    ax2.set_xlim(0, 72)
    ax2.set_xlabel("MAE (K)", fontsize=8.4)
    ax2.set_title("B. V16 Audit: Survives vs Fails" if lang=="en" else "B. Audit V16 : survit vs échoue", fontsize=8.8, fontweight="bold")
    ax2.grid(axis="x", alpha=0.25)
    ax2.tick_params(labelsize=7.4)

    fig.tight_layout(pad=0.6)
    fig.savefig(out_png, dpi=220, bbox_inches="tight", facecolor="white")
    plt.close(fig)

def build_pdf(lang, out_pdf):
    W, H = A5
    doc = SimpleDocTemplate(
        str(out_pdf), pagesize=A5,
        leftMargin=12*mm, rightMargin=12*mm, topMargin=15*mm, bottomMargin=13*mm,
        title=f"DM01 Cuprates V16 Lab Pack ({lang.upper()})",
        author="Marc Guérin",
    )

    st_title = ParagraphStyle("ttl", fontName="DVSerif-B", fontSize=11.6, leading=14.5, textColor=colors.HexColor("#111111"), spaceAfter=5)
    st_h1 = ParagraphStyle("h1", fontName="DVSerif-B", fontSize=9.8, leading=12.4, textColor=colors.HexColor("#1A365D"), spaceBefore=7, spaceAfter=3, keepWithNext=True)
    st_body = ParagraphStyle("body", fontName="DVSerif", fontSize=8.0, leading=11.0, alignment=TA_JUSTIFY, textColor=colors.HexColor("#1A1A1A"), spaceAfter=3.8)
    st_cap = ParagraphStyle("cap", fontName="DVSans", fontSize=6.9, leading=9.0, alignment=TA_LEFT, textColor=colors.HexColor("#444444"), spaceBefore=2, spaceAfter=5)
    st_mono = ParagraphStyle("mono", fontName="DVMono", fontSize=6.3, leading=8.4, textColor=colors.HexColor("#1A1A1A"), backColor=colors.HexColor("#F5F5F5"), leftIndent=4, rightIndent=4, spaceBefore=2, spaceAfter=4)
    st_th = ParagraphStyle("th", fontName="DVSans-B", fontSize=6.4, leading=8.0, textColor=colors.HexColor("#1A365D"))
    st_td = ParagraphStyle("td", fontName="DVSans", fontSize=6.3, leading=8.0, textColor=colors.HexColor("#1A1A1A"))

    def make_table(rows_raw, col_widths):
        wrapped = []
        for ri, row in enumerate(rows_raw):
            st = st_th if ri == 0 else st_td
            wrapped.append([Paragraph(str(c).replace("\n", "<br/>"), st) for c in row])
        t = Table(wrapped, colWidths=col_widths, repeatRows=1)
        t.setStyle(TableStyle([
            ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#E8EEF5")),
            ("GRID", (0,0), (-1,-1), 0.35, colors.HexColor("#CCCCCC")),
            ("VALIGN", (0,0), (-1,-1), "TOP"),
            ("LEFTPADDING", (0,0), (-1,-1), 2.8),
            ("RIGHTPADDING", (0,0), (-1,-1), 2.8),
            ("TOPPADDING", (0,0), (-1,-1), 2.4),
            ("BOTTOMPADDING", (0,0), (-1,-1), 2.4),
        ]))
        return t

    usable_w = W - 24*mm  # 124.0 mm on A5
    story = []

    def add_page_chrome(canvas, doc_obj):
        canvas.saveState()
        canvas.setFont("DVSans", 7.0)
        canvas.setFillColor(colors.HexColor("#444444"))
        hdr_txt = "Marc Guérin, développeur indépendant, Lausanne, 23 ans — 31 décembre 2026" if lang=="fr" else "Marc Guérin, independent developer, Lausanne, 23 years old — 31 December 2026"
        canvas.drawString(12*mm, H - 9.5*mm, hdr_txt)
        canvas.setStrokeColor(colors.HexColor("#DDDDDD"))
        canvas.setLineWidth(0.4)
        canvas.line(12*mm, H - 11.2*mm, W - 12*mm, H - 11.2*mm)
        canvas.drawRightString(W - 12*mm, 8.0*mm, f"{doc_obj.page}")
        canvas.restoreState()

    if lang == "fr":
        story.append(Paragraph("Supraconductivité des cuprates (DM01) : réévaluation sous critères V16 et dossier laboratoire complet", st_title))
        story.append(Paragraph(
            "Ce dossier rassemble et réévalue, selon les critères publics d'acceptation adoptés dans la version V16 de mon projet LUNAR, "
            "les calculs déjà réalisés et vérifiés pour ma soumission au <b>défi DM01 des Discovered Materials Challenges</b> "
            "(supraconductivité à haute température critique dans les cuprates). Je ne refais pas la physique depuis zéro : je pars "
            "des résultats exacts produits par mon noyau de calcul bare-metal LUNAR OS (exécuté sans système d'exploitation sous "
            "émulateur QEMU x86_64) et déjà reproduits par le script indépendant <i>dm01_cuprates_submission.py</i>, je les soumets "
            "à un audit hors fuite complet, et je livre l'ensemble des fichiers expérimentaux nécessaires pour qu'un laboratoire n'ait "
            "plus rien à recalculer : structures cristallines .cif, coordonnées cartésiennes .xyz, listes de liaisons, rendus 3D, "
            "tables d'audit avec empreintes SHA-256 et protocole expérimental de réfutation.", st_body))

        story.append(Paragraph("1. Inventaire exact des résultats DM01 existants", st_h1))
        story.append(Paragraph(
            "Le travail initial déposé dans mon dossier DM01 porte sur 263 entrées de cuprates extraites de la base publique "
            "3DSC_MP (Sommer et al., <i>Sci. Data</i> 10, 816, 2023, qui apparie les températures critiques expérimentales SuperCon "
            "aux structures cristallines de Materials Project). Ces 263 entrées se répartissent en quatre familles : LSCO (70 entrées, "
            "Tc maximale observée 45,20 K), YBCO (70 entrées, 93,90 K), BSCCO (70 entrées, 107,25 K) et HBCCO (53 entrées, 132,90 K). "
            "Le noyau bare-metal (binaire compilé au point fixe de 7 553 130 octets, empreinte SHA-256 <i>fbb0f48d...</i>) évalue "
            "cinq observables demandés par le défi DM01 :", st_body))

        t_inv = [
            ["Observable DM01", "Grandeur prédite & unités", "Résultat existant (noyau & float64)", "Contrôle initial"],
            ["O1. Dôme Tc(p) et loi d'échelle", "Tc_max [K] = 2,50·J·(t'/t)\nTc(p) = Tc_max·(1-82,6(p-0,16)²)", "MAE familles train 6,42 K, test HBCCO 2,90 K ; entrées N=99 MAE 12,61 K (r=0,946, R²=0,728) ; test HBCCO N=8 MAE 4,36 K (R²=-0,54)", "Accord entier 0,000 K\nfloat <= 0,0025 K"],
            ["O2. Isolant de Mott (p = 0)", "Échange J [meV], gap de Mott U-8t [meV], ondes de spin", "Hubbard 2 sites exact ; Emery Cu-O-Cu (15 états) : J_ED = 148,57 meV (Coldea : 146 meV, écart 1,8 %). Sensibilité V_pd=1,2 eV -> 102,43 meV", "0 échec\n(<= 0,05 meV)"],
            ["O3. Symétrie d_{x²-y²}", "Valeurs propres λ_d, λ_s* (sans dim., grille 24x24)", "λ_d > λ_s* sur les 4 familles (LSCO 1,985 vs 0,335) ; |c_s*/c_d| <= 3,9e-6 ; nœuds sur kx = ±ky", "0 échec\n(<= 1e-3)"],
            ["O4. Pseudogap T*(p)", "T*(p) = (J/k_B)(1-p/p*) [K] avec p* = 0,19", "T*(0) = 1450,6 à 1694,3 K ; croisement avec Tc(p) entre p = 0,174 (HBCCO) et p = 0,184 (LSCO)", "0 échec\n(<= 0,001)"],
            ["O5. Métal étrange ρ ~ T", "Pente planckienne A1 [Ω/K], rapport α = A1_mes / A1_Pl", "Bi2212 p=0,23 : A1=7,396 Ω/K (mesuré 8,0, α=1,082) ; LSCO p=0,26 : A1=8,791 Ω/K (mesuré 8,2, α=0,933)", "0 échec\n(<= 0,005)"],
        ]
        story.append(make_table(t_inv, [24*mm, 32*mm, 47*mm, 21*mm]))
        story.append(Spacer(1, 3*mm))

        story.append(KeepTogether([
            Image(str(FDIR / "arch_block_fr.png"), width=usable_w, height=usable_w * 3.65 / 8.6),
            Paragraph("Figure 1. Chaîne de traitement complète : données publiques 3DSC_MP et COD, exécution sur le noyau bare-metal LUNAR OS, audit indépendant V16 et livrables laboratoire.", st_cap),
        ]))

        story.append(Paragraph("2. Réévaluation stricte sous les critères V16", st_h1))
        story.append(Paragraph(
            "En V16, j'abandonne mes anciennes règles internes trop sévères (correction de Bonferroni globale sur 73 290 hypothèses, "
            "plancher arbitraire de +2 % de R², rejet automatique des redécouvertes) pour adopter les critères publics documentés dans "
            "<i>criteres_publics_officiels.md</i> : correction de Benjamini-Hochberg (FDR 5 %) à l'intérieur du domaine, jugement en "
            "double précision, conservation étiquetée des redécouvertes, et validation croisée + bootstrap. Trois règles restent non "
            "négociables : <b>zéro fuite entre découverte et évaluation</b>, <b>double vérification indépendante</b> et <b>comparaison "
            "aux références / facteurs de confusion</b>.", st_body))
        story.append(Paragraph(
            "<b>Audit de fuite et de doublons (263 entrées).</b> Le fichier <i>dm01_cup_index.tsv</i> ne contient aucun doublon exact "
            "de ligne (0/263), aucun doublon de formule chimique (0/263) et aucun recouvrement de formule entre entraînement (LSCO, "
            "YBCO, BSCCO) et test (HBCCO). Il existe 27 entrées de formules distinctes partageant les mêmes paramètres de maille "
            "Materials Project et la même Tc. Aucune colonne de caractéristiques n'encode la cible Tc.", st_body))
        story.append(Paragraph(
            "<b>Fuite de sélection détectée sur les campagnes par entrée.</b> En revanche, mon audit révèle un défaut majeur dans la "
            "procédure d'évaluation par entrée de DM01 : pour les composés sans dopage connu (230 sur 263), seules les entrées vérifiant "
            "<i>Tc >= 0,85 x Tc_max(famille)</i> avaient été retenues (seuil arbitraire de 85 %, utilisant la cible Tc elle-même, y "
            "compris <i>Tc_max(HBCCO)</i> issu du jeu de test). Sous la règle V16 de zéro fuite, les scores par entrée sur N = 99 et "
            "N = 8 (HBCCO) sont <b>invalidés comme mesure hors fuite</b>. Lorsque je retire ce filtre cible :", st_body))

        t_v16 = [
            ["Hypothèse / test (DM01)", "N", "MAE DM01 (IC 95 %)", "Gain MAE vs réf.", "p / q_BH", "Verdict V16"],
            ["H6. LOFO-CV 4 familles (8 gabarits)", "4 fam.", "6,24 K\n(R²=0,9155)", "+27,44 K\n(réf. 33,68 K)", "p=0,0417\nq=0,0486", "SURVIT\n(zéro fuite)"],
            ["H7. LOFO-CV 4 familles (1 param.)", "4 fam.", "6,24 K\n(R²=0,9155)", "+27,44 K\n(réf. 33,68 K)", "p=0,0417\nq=0,0486", "SURVIT\n(zéro fuite)"],
            ["H1. Entrées train orig. (filtre >=85 %)", "99", "12,61 K\n[10,73 ; 14,65]", "+16,70 K\n[+14,14 ; +19,33]", "p=0,0002\nq=0,00035", "INVALIDÉ\n(fuite filtre)"],
            ["H2. Test HBCCO orig. (filtre >=85 %)", "8", "4,36 K\n[2,36 ; 6,50]", "+60,03 K\n[+55,03 ; +64,78]", "p=0,0001\nq=0,00035", "INVALIDÉ\n(fuite filtre)"],
            ["H3. LSCO p connu (0 filtre, DM01)", "33", "20,23 K\n[16,07 ; 24,34]", "-12,61 K\n[-17,28 ; -7,70]", "p=0,0002\nq=0,00035", "ÉCHEC MAE\n(biais LSCO)"],
            ["H4. LSCO p connu (Presland obs.)", "33", "9,54 K\n[7,15 ; 12,09]", "-1,92 K\n[-5,22 ; +1,41]", "p=0,0002\nq=0,00035", "REDÉCOUV.\nPARTIELLE"],
            ["H5. HBCCO complet (0 filtre, 130 K)", "53", "42,05 K\n[35,48 ; 48,80]", "-11,59 K\n[-21,76 ; -0,93]", "p=0,9828\nq=0,9828", "ÉCHEC\n(p absent)"],
        ]
        story.append(make_table(t_v16, [31*mm, 11*mm, 22*mm, 23*mm, 18*mm, 19*mm]))
        story.append(Spacer(1, 2.5*mm))

        story.append(Paragraph(
            "<b>Ce qui survit réellement sous V16.</b> En validation croisée Leave-One-Family-Out (LOFO-CV) sur les 4 familles, sans "
            "aucun filtre sur la cible et en relançant la recherche symbolique complète du noyau (8 gabarits) strictement sur les "
            "3 familles d'entraînement de chaque pli, le noyau retrouve <b>dans les 4 plis sur 4</b> la loi produit "
            "<i>Tc_max = a · J · (t'/t)</i> avec <i>a = 2,50</i> ou <i>2,55 K/meV</i>. L'erreur moyenne hors pli tombe à <b>6,24 K</b> "
            "(R² = 0,9155) contre 33,68 K pour la moyenne hors pli (gain +27,44 K, p exact de permutation sur 4! = 24 permutations : "
            "1/24 = 0,0417, q_BH = 0,0486 <= 0,05). En comparaison, une régression linéaire ordinaire sur les descripteurs structuraux "
            "(paramètres de maille a, c, densité, nombre de plans) surajuste l'entraînement (MAE 7,17 K, R² = 0,918) mais s'effondre "
            "hors famille sur HBCCO (MAE 51,57 K contre 4,36 K pour DM01). Je précise honnêtement la limite statistique : avec "
            "seulement 4 familles, 1/24 = 0,0417 est la plus petite p-valeur de permutation mathématiquement possible ; l'extrapolation "
            "à une 5e famille indépendante (cuprates au thallium Tl-2201/Tl-2223 ou au baryum-cuivre) reste indispensable. "
            "Les observables O2 à O5 (isolant de Mott, symétrie d, pseudogap, métal étrange) sont conservés en V16 comme "
            "<b>validations analytiques et redécouvertes cohérentes</b> (0 échec en double précision).", st_body))

        story.append(KeepTogether([
            Image(str(FDIR / "v16_lofo_audit_fr.png"), width=usable_w, height=usable_w * 3.4 / 7.8),
            Paragraph("Figure 2. À gauche : prédictions hors pli LOFO-CV sur les 4 familles de cuprates. À droite : comparaison des erreurs moyennes (barres d'erreur = IC bootstrap 95 %) montrant ce qui survit (vert) et ce qui échoue ou est invalidé par le filtre cible (orange/rouge).", st_cap),
        ]))

        story.append(Paragraph("3. Structures cristallines 3D, coordonnées et liaisons", st_h1))
        story.append(Paragraph(
            "Pour qu'un laboratoire dispose immédiatement des géométries atomiques sans rien recalculer, j'ai intégré cinq structures "
            "cristallines expérimentales issues de la Crystallography Open Database (COD), couvrant les quatre familles DM01 "
            "(LSCO, YBCO, BSCCO-2212, HBCCO-1201 et HBCCO-1223). Chaque fichier .cif a été étendu par ses opérations de symétrie "
            "cristallographique en maille conventionnelle complète, exporté en coordonnées cartésiennes .xyz, analysé en distances "
            "interatomiques (liaisons Cu-O planaires, Cu-O apicales, Cu-Cu et cations-O avec conditions périodiques) et rendu en "
            "image 3D PNG directement depuis les coordonnées.", st_body))

        t_str = [
            ["Famille / Structure", "ID COD & Groupe", "Maille a, b, c (Å)", "At. / Liais.", "Cu-O plan (Å)", "Tc_max obs / préd"],
            ["LSCO (La2CuO4)", "COD 1528703\nF m m m", "5,365 ; 5,409 ; 13,170", "28 / 82", "1,9046", "45,20 / 62,05 K"],
            ["YBCO (YBa2Cu3O7)", "COD 1001452\nP m m m", "3,813 ; 3,881 ; 11,630", "13 / 24", "1,855-1,958", "93,90 / 93,75 K"],
            ["BSCCO-2212", "COD 1000285\nA m a a", "5,405 ; 5,402 ; 30,715", "68 / 184", "1,9150", "107,25 / 105,00 K"],
            ["HBCCO-1201", "COD 1008821\nP 4/m m m", "3,878 ; 3,878 ; 9,501", "9 / 15", "1,9388", "97,00 / 130,00 K*"],
            ["HBCCO-1223", "COD 1008863\nP 4/m m m", "3,852 ; 3,852 ; 15,764", "17 / 29", "1,9261", "132,90 / 130,00 K"],
        ]
        story.append(make_table(t_str, [25*mm, 21*mm, 26*mm, 14*mm, 17*mm, 21*mm]))
        story.append(Paragraph("*La constante de famille HBCCO (t'/t = 0,40) correspond au maximum de la famille tricouche Hg-1223 (132,9 K) ; Hg-1201 monocouche est inclus pour comparaison structurale.", st_cap))

        story.append(KeepTogether([
            Image(str(FDIR / "dm01_4_families_3d_panel.png"), width=usable_w, height=usable_w * 5.2 / 16.0),
            Paragraph("Figure 3. Rendus 3D des mailles conventionnelles expérimentales (LSCO, YBCO, BSCCO-2212, HBCCO-1223) générés directement depuis les fichiers .cif/.xyz du paquet. Les liaisons Cu-O planaires sont tracées en rouge.", st_cap),
        ]))

        story.append(Paragraph("4. Grandeurs prédites, incertitudes et protocole de réfutation", st_h1))
        story.append(Paragraph(
            "<b>Incertitudes propagées.</b> Les paramètres de famille J (125-146 meV) et t'/t (0,17-0,40) issus de la littérature "
            "(Coldea et al. 2001 ; Pavarini et al. 2001) portent une incertitude relative estimée à ±10 % chacun (valeur déclarée "
            "arbitraire en l'absence de barre d'erreur uniforme publiée), soit environ ±14 % en quadrature sur Tc_max = 2,50·J·(t'/t) "
            "(±8,7 K pour LSCO, ±13,1 K pour YBCO, ±14,7 K pour BSCCO, ±18,2 K pour HBCCO). Aucune performance industrielle n'est "
            "revendiquée : ce modèle est une loi d'échelle phénoménologique de physique de la matière condensée.", st_body))
        story.append(Paragraph(
            "<b>Protocole expérimental de réfutation (test hors famille).</b> Pour réfuter la loi d'échelle sur une cinquième famille "
            "jamais utilisée (par exemple les cuprates au thallium Tl2Ba2CuO6+δ / Tl2Ba2Ca2Cu3O10 ou un nouveau cuprate dopé en trous "
            "synthétisé sous haute pression) : (1) caractériser la structure par diffraction des rayons X ou des neutrons (vérification "
            "de la distance Cu-O planaire 1,90-1,95 Å et de la distance apicale) ; (2) mesurer le super-échange magnétique J par "
            "diffusion inélastique de neutrons (INS) ou RIXS au bord L3 du cuivre sur le composé parent non dopé (p ~ 0) ; (3) mesurer "
            "la surface de Fermi par spectroscopie de photoémission résolue en angle (ARPES) ou calculer t'/t par DFT (méthode "
            "Pavarini et al. 2001) ; (4) mesurer Tc au dopage optimal p = 0,16 ± 0,01 par susceptibilité magnétique SQUID (champ "
            "faible <= 10 Oe, refroidissement sous champ nul) et résistivité 4 pointes. <b>Critère de réfutation :</b> si la valeur "
            "mesurée Tc_max s'écarte de plus de 20 % (ou > 25 K) de 2,50·J·(t'/t) hors incertitude de mesure sur J et t'/t — comme "
            "cela se produit déjà pour LSCO (+37 %) — la loi linéaire simple est réfutée comme loi universelle et requiert un terme "
            "supplémentaire (désordre apical ou couplage inter-plans).", st_body))

        story.append(Paragraph("5. Reproduction indépendante et inventaire du paquet", st_h1))
        story.append(Paragraph(
            "Un tiers peut reproduire intégralement le calcul physique, l'audit V16 et la génération des fichiers 3D sans accès réseau "
            "en exécutant les trois commandes suivantes depuis la racine du paquet <i>pack_labo_v16/</i> :", st_body))
        story.append(Paragraph(
            "python3 scripts/dm01_cuprates_submission.py --data audit_data/dm01_cup_index.tsv --log audit_data/kernel_serial_log.txt<br/>"
            "python3 scripts/v16_audit_dm01.py<br/>"
            "python3 scripts/build_structures_and_3d.py", st_mono))
        story.append(Paragraph(
            "Empreintes SHA-256 clés : <i>dm01_cup_index.tsv</i> = ae0a68b2...6077 ; <i>kernel_serial_log.txt</i> = 82f45410...3562 ; "
            "<i>cuprates_3dsc.tsv</i> = b91cde59...f2bd. La liste complète des empreintes figure dans <i>SHA256_MANIFEST.txt</i> et "
            "<i>structures_cif_xyz/dm01_structures_bonds_manifest.json</i>.", st_body))

    else:
        story.append(Paragraph("Cuprate Superconductivity (DM01): V16 Criteria Re-evaluation and Complete Laboratory Pack", st_title))
        story.append(Paragraph(
            "This dossier consolidates and re-evaluates, under the public acceptance criteria adopted in version V16 of my LUNAR "
            "project, the already-computed and independently verified results prepared for my submission to the <b>Discovered "
            "Materials Challenge DM01</b> (high-Tc cuprate superconductivity). I do not redo the physics from scratch: I take the "
            "exact outputs produced by my bare-metal LUNAR OS scientific kernel (executed without an OS under QEMU x86_64) and "
            "already reproduced by <i>dm01_cuprates_submission.py</i>, subject them to a strict zero-leakage V16 audit, and package "
            "every experimental and numerical asset so a laboratory has nothing left to recompute: experimental .cif crystal "
            "structures, Cartesian .xyz coordinates, bond tables, 3D PNG renders, audit datasets with SHA-256 checksums, and a "
            "falsifiable experimental test protocol.", st_body))

        story.append(Paragraph("1. Inventory of Existing DM01 Results", st_h1))
        story.append(Paragraph(
            "The original DM01 submission uses 263 cuprate entries extracted from the public 3DSC_MP database (Sommer et al., "
            "<i>Sci. Data</i> 10, 816, 2023, matching SuperCon experimental critical temperatures to Materials Project crystal "
            "structures), spanning four families: LSCO (70 entries, observed max Tc 45.20 K), YBCO (70 entries, 93.90 K), BSCCO "
            "(70 entries, 107.25 K), and HBCCO (53 entries, 132.90 K). The bare-metal kernel binary (7,553,130 bytes, compiled at "
            "compiler fixed point, SHA-256 <i>fbb0f48d...</i>) evaluates all five observables requested by the DM01 call:", st_body))

        t_inv = [
            ["DM01 Observable", "Predicted Quantity & Units", "Existing Output (Kernel & Float64)", "Initial Check"],
            ["O1. Tc(p) dome & scaling law", "Tc_max [K] = 2.50·J·(t'/t)\nTc(p) = Tc_max·(1-82.6(p-0.16)²)", "Family MAE train 6.42 K, HBCCO test 2.90 K; entries N=99 MAE 12.61 K (r=0.946, R²=0.728); HBCCO test N=8 MAE 4.36 K (R²=-0.54)", "Integer gap 0.000 K\nfloat <= 0.0025 K"],
            ["O2. Mott insulator (p = 0)", "Superexchange J [meV], Mott gap U-8t [meV], spin waves", "Exact 2-site Hubbard; Emery Cu-O-Cu (15 states): J_ED = 148.57 meV (Coldea: 146 meV, 1.8% diff). Sensitivity V_pd=1.2 eV -> 102.43 meV", "0 failures\n(<= 0.05 meV)"],
            ["O3. d_{x²-y²} pairing symmetry", "Eigenvalues λ_d, λ_s* (dimensionless, 24x24 grid)", "λ_d > λ_s* on all 4 families (LSCO 1.985 vs 0.335); |c_s*/c_d| <= 3.9e-6; nodes on kx = ±ky", "0 failures\n(<= 1e-3)"],
            ["O4. Pseudogap T*(p)", "T*(p) = (J/k_B)(1-p/p*) [K] with p* = 0.19", "T*(0) = 1450.6 to 1694.3 K; crosses Tc(p) between p = 0.174 (HBCCO) and p = 0.184 (LSCO)", "0 failures\n(<= 0.001)"],
            ["O5. Strange metal ρ ~ T", "Planckian slope A1 [Ω/K], ratio α = A1_meas / A1_Pl", "Bi2212 p=0.23: A1=7.396 Ω/K (meas. 8.0, α=1.082); LSCO p=0.26: A1=8.791 Ω/K (meas. 8.2, α=0.933)", "0 failures\n(<= 0.005)"],
        ]
        story.append(make_table(t_inv, [24*mm, 32*mm, 47*mm, 21*mm]))
        story.append(Spacer(1, 3*mm))

        story.append(KeepTogether([
            Image(str(FDIR / "arch_block_en.png"), width=usable_w, height=usable_w * 3.65 / 8.6),
            Paragraph("Figure 1. End-to-end pipeline: public 3DSC_MP and COD data, bare-metal LUNAR OS kernel execution, independent V16 statistical audit, and laboratory deliverables.", st_cap),
        ]))

        story.append(Paragraph("2. Strict Re-evaluation Under V16 Criteria", st_h1))
        story.append(Paragraph(
            "In V16, I drop overly harsh internal rules (global Bonferroni across 73,290 hypotheses, arbitrary +2% R² floor, automatic "
            "rejection of rediscoveries) in favour of the public criteria documented in <i>criteres_publics_officiels.md</i>: "
            "within-domain Benjamini-Hochberg FDR at 5%, float64 evaluation, labelled retention of rediscoveries, and cross-validation "
            "plus bootstrap CIs. Three rules remain non-negotiable: <b>zero discovery/evaluation leakage</b>, <b>double independent "
            "verification</b>, and <b>baseline / confounding comparison</b>.", st_body))
        story.append(Paragraph(
            "<b>Leakage and duplicate audit (263 rows).</b> The table <i>dm01_cup_index.tsv</i> has 0 exact row duplicates, 0 formula "
            "duplicates, and 0 formula overlap between train (LSCO, YBCO, BSCCO) and test (HBCCO). Twenty-seven distinct formulas "
            "share identical Materials Project lattice parameters and Tc. No input feature encodes the target Tc.", st_body))
        story.append(Paragraph(
            "<b>Target-selection leakage detected in the entry-level campaign.</b> However, my audit identifies a critical flaw in "
            "the original entry-level selection: for compounds without known doping p (230 of 263), only entries satisfying "
            "<i>Tc >= 0.85 x Tc_max(family)</i> were kept (an arbitrary 85% cutoff using the target Tc itself, including test-set "
            "<i>Tc_max(HBCCO)</i>). Under V16's zero-leakage rule, the entry-level metrics on N = 99 and N = 8 (HBCCO) are "
            "<b>invalidated as leakage-free evidence</b>. When the target filter is removed:", st_body))

        t_v16 = [
            ["Hypothesis / Test (DM01)", "N", "DM01 MAE (95% CI)", "MAE Gain vs Ref.", "p / q_BH", "V16 Verdict"],
            ["H6. 4-family LOFO-CV (8 templates)", "4 fam.", "6.24 K\n(R²=0.9155)", "+27.44 K\n(ref. 33.68 K)", "p=0.0417\nq=0.0486", "SURVIVES\n(zero leak)"],
            ["H7. 4-family LOFO-CV (1 param.)", "4 fam.", "6.24 K\n(R²=0.9155)", "+27.44 K\n(ref. 33.68 K)", "p=0.0417\nq=0.0486", "SURVIVES\n(zero leak)"],
            ["H1. Orig. train entries (>=85% filt.)", "99", "12.61 K\n[10.73, 14.65]", "+16.70 K\n[+14.14, +19.33]", "p=0.0002\nq=0.00035", "INVALIDATED\n(filter leak)"],
            ["H2. Orig. HBCCO test (>=85% filt.)", "8", "4.36 K\n[2.36, 6.50]", "+60.03 K\n[+55.03, +64.78]", "p=0.0001\nq=0.00035", "INVALIDATED\n(filter leak)"],
            ["H3. LSCO known p (0 filt., DM01)", "33", "20.23 K\n[16.07, 24.34]", "-12.61 K\n[-17.28, -7.70]", "p=0.0002\nq=0.00035", "FAILS MAE\n(LSCO bias)"],
            ["H4. LSCO known p (Presland obs.)", "33", "9.54 K\n[7.15, 12.09]", "-1.92 K\n[-5.22, +1.41]", "p=0.0002\nq=0.00035", "PARTIAL\nREDISC."],
            ["H5. All HBCCO (0 filt., 130 K)", "53", "42.05 K\n[35.48, 48.80]", "-11.59 K\n[-21.76, -0.93]", "p=0.9828\nq=0.9828", "FAILS\n(no p data)"],
        ]
        story.append(make_table(t_v16, [31*mm, 11*mm, 22*mm, 23*mm, 18*mm, 19*mm]))
        story.append(Spacer(1, 2.5*mm))

        story.append(Paragraph(
            "<b>What genuinely survives V16.</b> Under strict 4-fold Leave-One-Family-Out CV (LOFO-CV) with zero target filter and "
            "the full 8-template kernel search refitted inside each 3-family training fold, the kernel recovers <i>Tc_max = a · J · "
            "(t'/t)</i> (a = 2.50 or 2.55 K/meV) in <b>4 out of 4 folds</b>. Out-of-fold MAE is <b>6.24 K</b> (R² = 0.9155) versus "
            "33.68 K for the LOFO mean baseline (gain +27.44 K, exact 4! = 24 permutation p = 1/24 = 0.0417, q_BH = 0.0486 <= 0.05). "
            "By contrast, an ordinary least-squares baseline on structural features (a, c, density, n_planes) overfits train "
            "(MAE 7.17 K, R² = 0.918) and collapses out-of-family on HBCCO (MAE 51.57 K vs 4.36 K for DM01). I state the statistical "
            "limit plainly: with N = 4 families, 1/24 = 0.0417 is the smallest possible permutation p-value; testing on an "
            "independent 5th family (e.g., Tl-based cuprates) is essential. Observables O2-O5 (Mott insulator, d-wave symmetry, "
            "pseudogap, strange metal) are retained under V16 as <b>analytical validations and consistent rediscoveries</b> "
            "(0 failures in float64).", st_body))

        story.append(KeepTogether([
            Image(str(FDIR / "v16_lofo_audit_en.png"), width=usable_w, height=usable_w * 3.4 / 7.8),
            Paragraph("Figure 2. Left: 4-family LOFO-CV out-of-fold predictions vs observed Tc_max. Right: MAE comparison (error bars = 95% bootstrap CIs) separating what survives (green) from what fails or is invalidated by target filtering (orange/red).", st_cap),
        ]))

        story.append(Paragraph("3. 3D Crystal Structures, Atomic Coordinates, and Bonds", st_h1))
        story.append(Paragraph(
            "So that a laboratory can inspect and use the exact atomic geometries without recomputing anything, I include five "
            "experimental crystal structures retrieved from the Crystallography Open Database (COD), covering all four DM01 families "
            "(LSCO, YBCO, BSCCO-2212, HBCCO-1201, and HBCCO-1223). Each .cif file was symmetry-expanded into its full conventional "
            "unit cell, exported as Cartesian .xyz coordinates, analysed for periodic interatomic bonds (planar Cu-O, apical Cu-O, "
            "Cu-Cu, cation-O), and rendered as a 3D PNG directly from the coordinates.", st_body))

        t_str = [
            ["Family / Structure", "COD ID & SG", "Cell a, b, c (Å)", "At. / Bonds", "Planar Cu-O (Å)", "Tc_max obs / pred"],
            ["LSCO (La2CuO4)", "COD 1528703\nF m m m", "5.365, 5.409, 13.170", "28 / 82", "1.9046", "45.20 / 62.05 K"],
            ["YBCO (YBa2Cu3O7)", "COD 1001452\nP m m m", "3.813, 3.881, 11.630", "13 / 24", "1.855-1.958", "93.90 / 93.75 K"],
            ["BSCCO-2212", "COD 1000285\nA m a a", "5.405, 5.402, 30.715", "68 / 184", "1.9150", "107.25 / 105.00 K"],
            ["HBCCO-1201", "COD 1008821\nP 4/m m m", "3.878, 3.878, 9.501", "9 / 15", "1.9388", "97.00 / 130.00 K*"],
            ["HBCCO-1223", "COD 1008863\nP 4/m m m", "3.852, 3.852, 15.764", "17 / 29", "1.9261", "132.90 / 130.00 K"],
        ]
        story.append(make_table(t_str, [25*mm, 21*mm, 26*mm, 14*mm, 17*mm, 21*mm]))
        story.append(Paragraph("*The HBCCO family constant (t'/t = 0.40) corresponds to the trilayer family maximum Hg-1223 (132.9 K); single-layer Hg-1201 is included for structural comparison.", st_cap))

        story.append(KeepTogether([
            Image(str(FDIR / "dm01_4_families_3d_panel.png"), width=usable_w, height=usable_w * 5.2 / 16.0),
            Paragraph("Figure 3. 3D renders of the experimental conventional unit cells (LSCO, YBCO, BSCCO-2212, HBCCO-1223) generated directly from the pack's .cif/.xyz files. Planar Cu-O bonds are shown in red.", st_cap),
        ]))

        story.append(Paragraph("4. Predicted Quantities, Uncertainties, and Falsifiable Protocol", st_h1))
        story.append(Paragraph(
            "<b>Propagated uncertainties.</b> Literature family constants J (125-146 meV) and t'/t (0.17-0.40) (Coldea et al. 2001; "
            "Pavarini et al. 2001) carry an estimated ±10% relative uncertainty each (declared arbitrary in the absence of uniform "
            "published error bars), yielding ~±14% in quadrature on Tc_max = 2.50·J·(t'/t) (±8.7 K for LSCO, ±13.1 K for YBCO, "
            "±14.7 K for BSCCO, ±18.2 K for HBCCO). No industrial claim is made: this is a phenomenological condensed-matter scaling law.", st_body))
        story.append(Paragraph(
            "<b>Falsifiable experimental protocol (out-of-family test).</b> To falsify the scaling law on an unseen 5th cuprate "
            "family (e.g., Tl2Ba2CuO6+δ / Tl2Ba2Ca2Cu3O10 or a newly synthesised hole-doped cuprate): (1) verify crystal structure "
            "by X-ray or neutron diffraction (planar Cu-O distance 1.90-1.95 Å and apical oxygen distance); (2) measure magnetic "
            "superexchange J via inelastic neutron scattering (INS) or Cu L3-edge RIXS on the undoped parent compound (p ~ 0); "
            "(3) determine t'/t from ARPES Fermi surface mapping or DFT Wannier downfolding (Pavarini et al. 2001); (4) measure "
            "optimal-doping Tc (p = 0.16 ± 0.01) by low-field ZFC SQUID magnetometry (<= 10 Oe) and 4-probe resistivity. "
            "<b>Falsification criterion:</b> if measured Tc_max deviates by > 20% (or > 25 K) from 2.50·J·(t'/t) beyond experimental "
            "error bars on J and t'/t — as already observed for LSCO (+37%) — the simple product law is refuted as universal and "
            "requires an additional term (apical disorder or interlayer coupling).", st_body))

        story.append(Paragraph("5. Independent Reproduction and Pack Manifest", st_h1))
        story.append(Paragraph(
            "Any third party can reproduce the physics checks, the V16 statistical audit, and the 3D structure exports offline by "
            "running the three commands below from the root of <i>pack_labo_v16/</i>:", st_body))
        story.append(Paragraph(
            "python3 scripts/dm01_cuprates_submission.py --data audit_data/dm01_cup_index.tsv --log audit_data/kernel_serial_log.txt<br/>"
            "python3 scripts/v16_audit_dm01.py<br/>"
            "python3 scripts/build_structures_and_3d.py", st_mono))
        story.append(Paragraph(
            "Key SHA-256 checksums: <i>dm01_cup_index.tsv</i> = ae0a68b2...6077; <i>kernel_serial_log.txt</i> = 82f45410...3562; "
            "<i>cuprates_3dsc.tsv</i> = b91cde59...f2bd. Complete file hashes are recorded in <i>SHA256_MANIFEST.txt</i> and "
            "<i>structures_cif_xyz/dm01_structures_bonds_manifest.json</i>.", st_body))

    doc.build(story, onFirstPage=add_page_chrome, onLaterPages=add_page_chrome)

def main():
    make_arch_diagram("fr", FDIR / "arch_block_fr.png")
    make_arch_diagram("en", FDIR / "arch_block_en.png")
    make_v16_audit_chart("fr", FDIR / "v16_lofo_audit_fr.png")
    make_v16_audit_chart("en", FDIR / "v16_lofo_audit_en.png")
    build_pdf("fr", RDIR / "DM01_Cuprates_Pack_Labo_V16_FR.pdf")
    build_pdf("en", RDIR / "DM01_Cuprates_Pack_Labo_V16_EN.pdf")
    print("Generated clean FR & EN PDFs successfully.")

if __name__ == "__main__":
    main()
