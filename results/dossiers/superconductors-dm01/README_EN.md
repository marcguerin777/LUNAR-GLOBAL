# DM01 · Cuprate superconductivity

**Marc Guérin · Creator of LUNAR OS · Independent developer based in Lausanne**

## Purpose

I present a computational approach linking the maximum critical temperature of cuprate families to two microscopic family parameters, antiferromagnetic exchange (J) and the hopping ratio (t'/t):

[
T_{c,max}=2.50,J,(t'/t)
]

The scaling law is combined with the Presland dome:

[
T_c(p)=T_{c,max}left(1-82.6(p-0.16)^2ight)
]

This work is a contribution to Discovered Materials' **A Predictive Theory of Cuprate Superconductivity** challenge. It is not an announcement of a prize or official validation by the organiser.

## 17 December 2026 · 3DSC_MP submission

The initial dossier uses 263 entries from 3DSC_MP: LSCO (70), YBCO (70), BSCCO (70) and HBCCO (53). Symbolic regression is performed on the first three families; HBCCO is reserved as a family-level test.

The 17 December report gives the following results:

| Measure | Reported result |
|---|---:|
| Mean error on maxima of the three training families | 6.42 K |
| Error on the held-out HBCCO family maximum | 2.90 K |
| MAE on 99 selected training entries | 12.61 K |
| Pearson correlation on those 99 entries | 0.946 |
| R² on those 99 entries | 0.728 |
| MAE on the 8 selected HBCCO test entries | 4.36 K |

The 8 HBCCO entries are selected by applying (T_c geq 0.85,T_{c,max}^{family}) to entries with unknown doping. The report explicitly states that this threshold is arbitrary. The 31 December audit confirms that this filter depends on the target, including the maximum target value of the HBCCO test family. The 4.36 K result is therefore retained as the original submission result on this selected regime, but must not be presented as an unfiltered score on all HBCCO entries.

The report also notes that the HBCCO test contains only eight observations close to the maximum, that the prediction is constant within that subset and that the test R² is not informative. The 32.86 K Allen–Dynes reference comes from a different sample and an earlier campaign; the comparison is indicative.

## 31 December 2026 · Audit without the 85% filter

The audit removes the target-dependent (T_c) filter and performs leave-one-family-out (LOFO) validation on the four family maxima. At each turn, one complete family is held out and the model is searched on the other three.

| Held-out family | Predicted (T_c) | Measured (T_c) | Absolute error |
|---|---:|---:|---:|
| LSCO | 63.29 K | 45.20 K | 18.09 K |
| YBCO | 95.62 K | 93.90 K | 1.72 K |
| BSCCO | 105.00 K | 107.25 K | 2.25 K |
| HBCCO | 130.00 K | 132.90 K | 2.90 K |

The functional form (J(t'/t)) is selected in all four folds. The integer coefficient is 2.55 in the first two folds and 2.50 in the other two. The mean LOFO MAE is 6.24 K, compared with 33.68 K for the simple reference evaluated on the same four family maxima. The reported exact permutation test is (p=0.0417), with a BH q-value of 0.048611 in the audit.

This result is more relevant to cross-family generalisation than the filtered 4.36 K score, but it is based on four family maxima. It is not a validation on 263 independent observations or an experimental validation on a fifth family.

## The five observables calculated in the 17 December dossier

The original dossier presents five computational blocks as the challenge observables. They are reproduced here without claiming that they exhaust all experimental targets in the current public challenge description.

### 1. Superconducting dome

The law (T_{c,max}=2.50,J,(t'/t)) is combined with the Presland dome. Symbolic regression uses the maxima of the training families. The results and limitations of the 85% filter are described above.

### 2. Antiferromagnetic Mott insulator at zero doping

The kernel checks the two-site Hubbard limit (J=4t^2/U) and positivity of the estimated gap (U-8t). The Cu–O–Cu Emery cluster gives (J=148.58) meV, compared with the 146 meV cited for La₂CuO₄ in Coldea et al. The spin-wave calculation reports staggered magnetisation (m=0.309).

The report states that the Emery cluster is minimal and omits Cu–O repulsion (V_{pd}); with (V_{pd}=1.2) eV, the calculated (J) falls to 102 meV. The 1.8% agreement must therefore not be over-interpreted. The (U-8t) gap is a Hubbard-I estimate, with (U) inferred from (J).

### 3. (d_{x^2-y^2}) wave symmetry

The (t-J) gap equation is iterated on a 24 × 24 grid. For the four families, the (d) channel dominates the (s^*) channel, with (lambda_d=1.602) to 1.984 and (lambda_{s^*}=0.334) to 0.490. The sign change between ((pi,0)) and ((0,pi)), and nodes along the diagonals, are checked numerically.

The report states that the absolute eigenvalues depend on the decoupling convention and that no critical temperature is derived from this calculation.

### 4. Pseudogap (T^*(p))

The relation used is (T^*(p)=(J/k_B)(1-p/0.19)), using the exchange scale (J) and (p^*=0.19) cited in the literature. The calculated crossing with the superconducting dome lies between (p=0.174) and (p=0.184).

This applies a published relationship to the (J) values of the families studied; it is not an independent measurement of the pseudogap in new samples.

### 5. Strange-metal transport

The script and kernel log report Planckian slopes of 7.395 Ω/K for Bi2212 and 8.791 Ω/K for LSCO, compared with 7.4 and 8.9 Ω/K in Legros et al. The calculation also reports a local exponent (n=1) at (p^*=0.19) and (n=1.891) at (p=0.30), 10 K.

The report explicitly states that the (A_1) slope follows from the Planckian assumption and measured effective masses. The Fermi-liquid boundary uses an interpolation and (kappa_{FL}=0.1), a declared arbitrary value; it is used to sketch the crossover, not to predict its position independently.

## Computing pipeline and reproduction

The 17 December report documents:
- a scientific programming language written for this work;
- a compiler emitting native machine code;
- a bare-metal kernel and operating system, without dependence on a third-party operating system;
- deterministic fixed-point arithmetic at resolution (2^{-20});
- a fusion binary reported as 7,553,130 bytes;
- a serial log and an independent Python script.

The companion script uses Python ≥ 3.9 and NumPy. It repeats the symbolic search using integer arithmetic, then recalculates the five observables using independent methods. The report states an exact match on the integer mirror and a continuous difference no greater than 0.0025 K in the documented comparisons.

The retained kernel log records:
- 45 named checks across the five observables;
- `DM01_CINQ_OBSERVABLES =OK`;
- `DM01_CUPRATES_CMD TOTAL ECHECS=0`;
- kernel exit code zero.

Checksums recorded in the initial dossier:
- fusion binary: `fbb0f48dcf06a1cf071e416d92391a3bd80b424d77233ce96311e013adefab1f` ;
- serial log: `82f4541033b50629b0c55ba01274cd86a89e97df91658721386522c5a4f03562` ;
- companion Python script: `1c98e43315cb15ed408c9c82c6f0a5471f3b7d42214904333945d915c10d0d91`.

## Lean 4 formal proofs

The `DM01_Cuprates.lean` module contains 28 theorems concerning super-exchange relationships, the Mott gap, the Presland law, the (T^*(p)) relation, factorisation and d-wave symmetries. These proofs certify properties of the formalised mathematical expressions under their assumptions. They do not prove experimental validity of the predictions.

## Independent experiment sought

I am looking for a superconductivity laboratory able to select, with me, a fifth cuprate family excluded from fitting, particularly Tl-1212, Tl-2212 or Tl-2223 depending on sample availability.

The proposed protocol includes X-ray diffraction phase characterisation, composition and oxygen-content analysis, four-probe resistivity and AC or DC magnetic susceptibility. Complementary spectroscopy may examine the gap and electronic structure. The prediction should be recorded before measurement.

Thallium compounds require appropriate facilities, risk assessment, containment procedures and specialist waste management.

**I am seeking a research partner to test this prediction on an independent family and publish the result, whether or not it confirms the model.**

## Reproduction files

- 3DSC_MP data and calculation index in `audit_data/`.
- Kernel serial log in `audit_data/kernel_serial_log.txt`.
- 17 December submission script in `scripts/dm01_cuprates_submission.py`.
- Unfiltered audit script in `scripts/v16_audit_dm01.py`.
- CIF/XYZ structures, figures and bilingual laboratory reports in their respective directories.
- [DM01 and DM05 Lean code](../../reproducibility/formal-verification/README_EN.md)

## Challenge scope

The current public description of DM01 lists twelve open experimental targets, “among others”. The five blocks above are the five observables calculated and documented in the 17 December submission; their inclusion does not mean that all official targets have been met. Only Discovered Materials can determine whether a submission satisfies the complete challenge criteria.
