# LUNAR OS

## Two contributions to the Discovered Materials Grand Challenges

**Marc Guérin · Independent developer · Lausanne, Switzerland**

LUNAR OS is a scientific computing system I develop to build, execute and verify mathematical models applied to materials.

This repository is now dedicated exclusively to two studies: **DM01, cuprate superconductivity**, and **DM05, thermal transport across solid interfaces**. The data, calculations, reproduction scripts, atomic structures, results and Lean proofs retained here relate only to these two challenges.

The dossiers are published for researchers, laboratories and industrial teams to review, reproduce and test independently. They do not claim that Discovered Materials has officially declared either challenge solved.

## DM01 · A unified approach to cuprates

[Open the DM01 dossier](results/dossiers/superconductors-dm01/README_EN.md)

The 17 December 2026 dossier presents the scaling law:

```
Tc_max = 2.50 × J × (t'/t)
```

combined with the Presland dome. It documents five computational blocks: the superconducting dome, the antiferromagnetic Mott insulator, d-wave symmetry, the pseudogap and strange-metal transport.

The 3DSC_MP dataset used in the study contains 263 entries across LSCO, YBCO, BSCCO and HBCCO.

Two evaluations must be read separately:

| Evaluation | Reported result | Meaning |
|---|---:|---|
| 17 December submission, selected HBCCO subset | 4.36 K MAE on 8 entries | Entries with unknown doping are retained using the 85%-of-family-maximum threshold. The report acknowledges that this filter depends on the target. |
| 17 December submission, HBCCO family maximum | 2.90 K error | Prediction of the family maximum held out from symbolic-regression search. |
| 31 December audit, leave-one-family-out validation | 6.24 K MAE | One complete family is held out in each fold, without the 85% filter. The same functional form is selected in all four folds. |
| Simple reference in the LOFO audit | 33.68 K MAE | Reference evaluated on the same four family maxima. |

The 4.36 K result therefore describes the selected HBCCO subset near the family maximum; it is not a prediction on all 53 HBCCO entries without filtering. The 6.24 K LOFO result covers four family maxima, not 263 independent observations. Both results are retained because they answer different questions.

The kernel log records 45 checks associated with the five observables, distributed as 7, 7, 21, 3 and 7. It ends with `DM01_CINQ_OBSERVABLES =OK` and `TOTAL ECHECS=0`. The 17 December report documents deterministic fixed-point arithmetic at resolution (2^{-20}), a 7,553,130-byte binary and an independent comparison with the companion Python script. The archived script uses Python 3.9 or later and NumPy.

The 28 DM01 Lean theorems formalise mathematical properties of the model. They do not replace measurements on real materials or evaluation of the challenge by its organiser.

## DM05 · Thermal conductance across interfaces

[Open the DM05 dossier](results/dossiers/thermal-dm05/README_EN.md)

The work addresses the Discovered Materials Grand Challenge 05 benchmarks: Al/Si and Al/GaN conductance curves, Cu/TiC/diamond heat transfer and the effect of Ti or Ni adhesion layers in Au/PMMA/Si.

On the 14 curve points shared with DMM_FULL, the reported LUNAR OS mean absolute error is 20.691 MW m⁻² K⁻¹, compared with 38.075 for DMM_FULL. This comparison must remain limited to those 14 points. The selected model passes three of the four documented benchmark checks; the Chang conductance-ratio check fails. When architecture selection is nested within the folds, the error on those 14 points rises to 29.358.

The dossier contains the analysis data, 18 atomic structures in CIF and XYZ formats, their manifests and the 35 DM05 Lean theorems.

## Lean 4 formal verification

The public Lean scope is limited to two modules:

| Module | Theorems |
|---|---:|
| DM01 cuprates | 28 |
| DM05 thermal | 35 |
| **Published total** | **63** |

The proofs concern mathematical properties expressed in the two modules under their stated assumptions. They do not certify experimental validity, data quality or full compliance with the challenge rules.

[Lean code, build instructions and proof scope](results/reproducibility/formal-verification/README_EN.md)

## What I am looking for

I am seeking discussions with teams able to review the methods, reproduce the calculations and organise independent validation.

For **DM01**, I am particularly looking for a condensed-matter physics laboratory able to test the prediction on a cuprate family excluded from fitting, especially a thallium-based family, after characterising phase and composition.

For **DM05**, I am looking for thermal-characterisation teams with TDTR facilities, able to repeat measurements on documented interfaces and, where possible, interfaces held out from the current analysis.

I would like predictions to be deposited before measurements, reference methods and comparison criteria agreed in advance, and negative findings published alongside confirmations.

## Links

- [DM01 and DM05 research dossiers](results/README_EN.md)
- [Lean 4 formal proofs](results/reproducibility/formal-verification/README_EN.md)
- [Official DM01 challenge](https://grandchallenges.discoveredmaterials.com/cuprate-superconductivity/)
- [Official DM05 challenge](https://grandchallenges.discoveredmaterials.com/interfacial-heat-transport/)

*The public challenge pages describe objectives and criteria broader than the calculations presented in this repository. Only Discovered Materials can determine whether a submission meets all official criteria.*
