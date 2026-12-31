# DM01: cuprate superconductivity

[🇫🇷 Français](README.md) · [🇬🇧 English](README_EN.md)

**Marc Guérin · Independent developer · Lausanne, Switzerland**

 
## In this dossier

1. [The relationship under study](#the-relationship-under-study)
2. [The fifth-family experiment](#experimental-protocol-for-an-independent-fifth-family)
3. [First analysis, 17 December 2026](#first-analysis-17-december-2026)
4. [Re-evaluation, 31 December 2026](#re-running-the-test-31-december-2026)
5. [The five physical observables](#the-five-physical-observables)
6. [Calculations and reproduction](#calculations-and-reproduction)
7. [Lean 4 verification](#mathematical-verification-with-lean-4)
8. [Files and data](#files-and-data)

**Read the PDF reports:** [Initial submission, 17 December (17 pages, French)](reports/DM01_Soumission_17_Decembre_2026_FR.pdf) · [V16 re-evaluation, 31 December (6 pages, French)](reports/DM01_Reevaluation_V16_31_Decembre_2026_FR.pdf) · [Laboratory pack in English](reports/DM01_Cuprates_Pack_Labo_V16_EN.pdf) · [Pack laboratoire en français](reports/DM01_Cuprates_Pack_Labo_V16_FR.pdf)

## The relationship under study

The main relationship produced by LUNAR OS's computational architecture in the DM01 work links the predicted maximum critical temperature of a cuprate family to the antiferromagnetic exchange energy J and the electronic hopping ratio t′/t:

**Maximum critical-temperature relationship: T₍c,max₎ = 2.50 × J × (t′/t).**

**Presland dome: T₍c₎(p) = T₍c,max₎ × max[0, 1 − 82.6 × (p − 0.16)²].**

J is expressed in meV and T₍c,max₎ in kelvin. The ratio t′/t is dimensionless.

The dependence of critical temperature on hole doping p, the number of holes per Cu site, is described by the empirical Presland dome:

This relationship is studied as part of Discovered Materials' open challenge **A Predictive Theory of Cuprate Superconductivity**. The challenge asks for a predictive theory that explains multiple independent experimental observations within a consistent microscopic framework. Its published evaluation criteria include predictive accuracy, breadth of explanation and physical consistency. Using this challenge as a test case makes it possible to assess LUNAR OS outputs on a documented scientific problem without presenting the results as an official solution of the challenge.

## Experimental protocol for an independent fifth family

The test family must be independent of the four families in the current analysis (LSCO, YBCO, BSCCO and HBCCO). Candidates named in the dossier include the thallium cuprates Tl₂Ba₂CuO₆₊δ and Tl₂Ba₂Ca₂Cu₃O₁₀, as well as the single-layer mercury cuprate HgBa₂CuO₄₊δ, subject to sample availability.

1. **Structure and composition: X-ray diffraction.** Identify the phase, composition and oxygen stoichiometry; determine lattice parameters and planar and apical Cu–O distances. Compare the measured structure with the crystallographic references in the pack.
2. **Magnetic exchange J.** On the undoped parent compound, measure J using inelastic neutron scattering (INS) or resonant inelastic X-ray scattering (RIXS).
3. **Hopping ratio t′/t.** Determine the Fermi surface by ARPES and extract the ratio of second- to first-neighbour hopping amplitudes. Record the extraction method and uncertainties.
4. **Freeze the prediction.** Calculate the predicted maximum from the relationship above using the measured values of J and t′/t, before revealing the superconductivity results for the sample series.
5. **Measure the experimental maximum.** Prepare a sample series spanning doping around the optimum, measure p, then determine the top of the dome using SQUID magnetometry and four-probe resistivity. Compare the experimental maximum with the frozen prediction.

**Decision criterion**

Define the absolute deviation:

ΔT₍c₎ = |T₍c,max₎,exp − T₍c,max₎,pred|.

The relationship meets the fifth-family transfer criterion only when both conditions hold:

- ΔT₍c₎ / T₍c,max₎ (predicted) ≤ 20% ;
- ΔT₍c₎ ≤ 25 K.

Exceeding either limit counts as failure of the transfer criterion for that family. Experimental uncertainties in J, t′/t and T₍c₎ must be propagated and reported with the comparison.

**Secondary check: missing doping values in 3DSC_MP**

In 3DSC_MP, doping p is known for 33 of the 263 entries. It is missing for **230 entries**: 37 LSCO, 70 YBCO, 70 BSCCO and 53 HBCCO. Hall-effect or thermopower measurements will complete these data and allow T₍c₎(p) to be studied across the full series.

This check must determine whether the approximately **37% overprediction** observed for the LSCO maximum is due to missing measured doping values in part of the dataset or to a limitation of the Presland parabola for that family. Transfer to a fifth family and completeness of the doping data are separate tests.

## First analysis: 17 December 2026

**Complete PDF report (17 pages, French):** [Open the initial submission](reports/DM01_Soumission_17_Decembre_2026_FR.pdf)

The initial dossier uses 263 entries from 3DSC_MP: LSCO (70), YBCO (70), BSCCO (70) and HBCCO (53). I used LUNAR OS's computational architecture on the first three families and kept HBCCO aside for an initial family-level test.

The 17 December report gives the following results:

| Measure | Reported result |
|---|---:|
| Mean error on maxima of the three training families | 6.42 K |
| Error on the held-out HBCCO family maximum | 2.90 K |
| MAE on 99 selected training entries | 12.61 K |
| Pearson correlation on those 99 entries | 0.946 |
| R² on those 99 entries | 0.728 |
| MAE on the 8 selected HBCCO test entries | 4.36 K |

The 8 HBCCO entries are selected by applying T₍c₎ ≥ 0.85 T₍c,max(family)₎ to entries with unknown doping. The report explicitly states that this threshold is arbitrary. The 31 December audit confirms that this filter depends on the target, including the maximum target value of the HBCCO test family. The 4.36 K result is therefore retained as the original submission result on this selected regime, but must not be presented as an unfiltered score on all HBCCO entries.

The report also notes that the HBCCO test contains only eight observations close to the maximum, that the prediction is constant within that subset and that the test R² is not informative. The 32.86 K Allen–Dynes reference comes from a different sample and an earlier campaign; the comparison is indicative.

## Re-running the test: 31 December 2026

**Complete V16 re-evaluation (6 pages, French):** [Open the PDF dated 31 December 2026](reports/DM01_Reevaluation_V16_31_Decembre_2026_FR.pdf)

**Laboratory pack:** [PDF in English](reports/DM01_Cuprates_Pack_Labo_V16_EN.pdf) · [PDF en français](reports/DM01_Cuprates_Pack_Labo_V16_FR.pdf)

On 31 December, I reran the calculation without the target-dependent T₍c₎ filter and used leave-one-family-out (LOFO) validation on the four family maxima. Each time, I held out one complete family, determined the relationship using the other three, and then predicted the held-out family's maximum.

| Held-out family | Predicted T₍c₎ | Measured T₍c₎ | Absolute error |
|---|---:|---:|---:|
| LSCO | 63.29 K | 45.20 K | 18.09 K |
| YBCO | 95.62 K | 93.90 K | 1.72 K |
| BSCCO | 105.00 K | 107.25 K | 2.25 K |
| HBCCO | 130.00 K | 132.90 K | 2.90 K |

The functional form J(t′/t) is selected in all four folds. The coefficient selected was 2.55 in the first two folds and 2.50 in the other two. The mean LOFO MAE is 6.24 K, compared with 33.68 K for the simple reference evaluated on the same four family maxima. The reported exact permutation test is p = 0.0417, with a BH q-value of 0.048611 in the audit.

This result is more relevant to cross-family generalisation than the filtered 4.36 K score, but it is based on four family maxima. It is not a validation on 263 independent observations or an experimental validation on a fifth family.

## Five physical behaviours I examined

The original dossier presents five computational blocks as the challenge observables. They are reproduced here without claiming that they exhaust all experimental targets in the current public challenge description.

### 1. Superconducting dome

The relationship T₍c,max₎ = 2.50 × J × (t′/t) is combined with the Presland dome. The relationship is determined from the maxima of the training families. The results and limitations of the 85% filter are described above.

### 2. Antiferromagnetic Mott insulator at zero doping

The kernel checks the two-site Hubbard limit J = 4t²/U and positivity of the estimated gap U − 8t. The Cu–O–Cu Emery cluster gives J = 148.58 meV, compared with the 146 meV cited for La₂CuO₄ in Coldea et al. The spin-wave calculation reports staggered magnetisation m = 0.309.

The report states that the Emery cluster is minimal and omits Cu–O repulsion V₍pd₎; with V₍pd₎ = 1.2 eV, the calculated J falls to 102 meV. The 1.8% agreement must therefore not be over-interpreted. The U − 8t gap is a Hubbard-I estimate, with U inferred from J.

### 3. D-wave symmetry

The t–J gap equation is iterated on a 24 × 24 grid. For the four families, the d channel dominates the s⁎ channel, with λ₍d₎ = 1.602 to 1.984 and λ₍s⁎₎ = 0.334 to 0.490. The sign change between (π,0) and (0,π), and nodes along the diagonals, are checked numerically.

The absolute eigenvalues depend on the decoupling convention. I do not derive a critical temperature from this calculation.

### 4. Pseudogap T⁎p

The pseudogap relationship I used is:

**T⁎p = J/(k₍B₎)(1 − p/(0.19)).**

It uses the exchange scale J and reference value p⁎ = 0.19 cited in the literature. The calculated crossing with the superconducting dome lies between p = 0.174 and p = 0.184.

This applies a published relationship to the J values of the families studied; it is not an independent measurement of the pseudogap in new samples.

### 5. Strange-metal transport

The script and kernel log report Planckian slopes of 7.395 Ω/K for Bi2212 and 8.791 Ω/K for LSCO, compared with 7.4 and 8.9 Ω/K in Legros et al. The calculation also reports a local exponent n = 1 at p⁎ = 0.19 and n = 1.891 at p = 0.30, 10 K.

The report explicitly states that the A₁ slope follows from the Planckian assumption and measured effective masses. The Fermi-liquid boundary uses an interpolation and κ₍FL₎ = 0.1, a declared arbitrary value; it is used to sketch the crossover, not to predict its position independently.

## Calculation and reproduction

**What LUNAR OS produced on 17 December:** the system ran the search and checks in its own autonomous environment. The technical dossier documents:

The 17 December report documents:
- a scientific programming language written for this work;
- a compiler emitting native machine code;
- a bare-metal kernel and operating system, without dependence on a third-party operating system;
- deterministic fixed-point arithmetic at resolution 2⁻²⁰;
- a fusion binary reported as 7,553,130 bytes;
- a serial log and an independent Python script.

**17 December 2026 documents and files:** [full initial report](SOUMISSION_17_DECEMBRE_2026_EN.md) · [kernel serial log](audit_data/kernel_serial_log.txt) · [independent Python script](scripts/dm01_cuprates_submission.py) · [input data](audit_data/dm01_cup_index.tsv).

**31 December 2026 re-evaluation and audit:** [DM01 results and LOFO protocol](#re-running-the-test-31-december-2026) · [audit results in JSON](audit_data/v16_audit_results.json) · [unfiltered audit script](scripts/v16_audit_dm01.py).

The companion script uses Python ≥ 3.9 and NumPy. It repeats the relationship-determination calculation using integer arithmetic, then recalculates the five observables using independent methods. The report states an exact match on the integer mirror and a continuous difference no greater than 0.0025 K in the documented comparisons.

From the repository root, reproduction with the archived files can be run as follows:

```bash
python results/dossiers/superconductors-dm01/scripts/dm01_cuprates_submission.py \\
  --data results/dossiers/superconductors-dm01/audit_data/dm01_cup_index.tsv \\
  --log results/dossiers/superconductors-dm01/audit_data/kernel_serial_log.txt
```

This command reproduces the initial dossier calculations and compares them with the archived log. It does not execute the bare-metal kernel itself.

The retained kernel log records:
- 45 named checks across the five observables;
- `DM01_CINQ_OBSERVABLES =OK`;
- `DM01_CUPRATES_CMD TOTAL ECHECS=0`;
- kernel exit code zero.

Checksums recorded in the initial dossier:
- fusion binary: `fbb0f48dcf06a1cf071e416d92391a3bd80b424d77233ce96311e013adefab1f` ;
- serial log: `82f4541033b50629b0c55ba01274cd86a89e97df91658721386522c5a4f03562` ;
- companion Python script: `1c98e43315cb15ed408c9c82c6f0a5471f3b7d42214904333945d915c10d0d91`.

## Mathematical verification with Lean 4

The `DM01_Cuprates.lean` module contains 28 theorems concerning super-exchange relationships, the Mott gap, the Presland law, the T⁎p relation, factorisation and d-wave symmetries. These proofs certify properties of the formalised mathematical expressions under their assumptions. They do not prove experimental validity of the predictions.

## Test on a fifth family

I am looking for a superconductivity laboratory with samples from a fifth cuprate family not used in fitting, such as Tl-1212, Tl-2212 or Tl-2223, depending on availability. The test would examine phase, composition, oxygen content, four-probe resistivity and magnetic susceptibility. Thallium compounds require suitable facilities and dedicated safety procedures.

## Data and files

- 3DSC_MP data and calculation index in `audit_data/`.
- Kernel serial log in `audit_data/kernel_serial_log.txt`.
- 17 December submission script in `scripts/dm01_cuprates_submission.py`.
- Unfiltered audit script in `scripts/v16_audit_dm01.py`.
- CIF/XYZ structures, figures and bilingual laboratory reports in their respective directories.
- [Lean documentation and build instructions](../../reproducibility/formal-verification/README_EN.md)
- [DM01 Lean source](../../reproducibility/formal-verification/lean/LunarProofs/DM01_Cuprates.lean)
- [DM05 Lean source](../../reproducibility/formal-verification/lean/LunarProofs/DM05_Thermal.lean)

## What these results establish

The current public description of DM01 lists twelve open experimental targets, “among others”. The five blocks above are the five observables calculated and documented in the 17 December submission; their inclusion does not mean that all official targets have been met. Only Discovered Materials can determine whether a submission satisfies the complete challenge criteria.
