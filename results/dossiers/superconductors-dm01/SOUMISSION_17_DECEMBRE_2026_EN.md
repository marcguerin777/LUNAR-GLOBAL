# DM01: analysis dated 17 December 2026

[🇫🇷 Français](SOUMISSION_17_DECEMBRE_2026.md) · [🇬🇧 English](SOUMISSION_17_DECEMBRE_2026_EN.md)

This dossier records the results obtained on **17 December 2026** using the 3DSC_MP dataset made available for Discovered Materials Grand Challenge 01. The follow-up test dated 31 December, using a different protocol, is described in the [main DM01 dossier](README_EN.md).

## Dataset and initial approach

The dataset contains 263 entries: 70 LSCO, 70 YBCO, 70 BSCCO and 53 HBCCO. I used LUNAR OS's computational architecture to analyse LSCO, YBCO and BSCCO, then kept HBCCO aside for an initial test on a family not used to determine the relationship.

The relationship obtained for the maximum critical temperature was:

**T₍c,max₎ = A × J × (t′/t), with A = 2.50.**

I combined this relationship with the Presland dome to describe the variation with hole doping p:

**T₍c₎(p) = T₍c,max₎ [1 − 82.6 (p − 0.16)²],**

with negative values of the bracketed factor set to zero. J denotes the antiferromagnetic exchange scale and t′/t the ratio between two hopping amplitudes in the model.

## Results from 17 December

| Measurement | Result |
|---|---:|
| Mean error on the maxima of the three training families | 6.42 K |
| Error on the held-out HBCCO maximum | 2.90 K |
| MAE on 99 selected training entries | 12.61 K |
| Pearson correlation on these 99 entries | 0.946 |
| R² on these 99 entries | 0.728 |
| MAE on the 8 selected HBCCO entries | 4.36 K |

The mean absolute error (MAE) is calculated by taking the absolute difference between each prediction and its reference value, then averaging those differences. For HBCCO entries with unknown doping, I retained entries satisfying the threshold T₍c₎ ≥ 0.85 T₍c,max(family)₎. The initial report described this threshold as arbitrary. Because it depends on the target, the 4.36 K score does not describe all 53 HBCCO entries without filtering.

## Five physical aspects studied

In this first version, I worked on five blocks: the superconducting dome, antiferromagnetic Mott insulator, d₍x²−y²₎ symmetry, pseudogap T⁎(p), and strange metal. The [main DM01 dossier](README_EN.md) describes the equations, values and limits for each block.

## Computational checks

The serial log ends with the messages “DM01_CINQ_OBSERVABLES =OK”, “DM01_CUPRATES_CMD TOTAL ECHECS=0” and “K_EXIT_CODE=0”. The 45 named checks are distributed as follows: 7 for the first block, 7 for the second, 21 for the third, 3 for the fourth and 7 for the fifth.

The initial dossier documents a 7,553,130-byte binary, fixed-point arithmetic with resolution 2⁻²⁰, a dedicated language and compiler, and a comparison with an independent Python script. The binary, log and script checksums are listed in the main dossier.

## What the 31 December analysis adds

When revisiting the protocol, I found that the 85% filter used for the eight HBCCO points depended on the target value. I removed that filter on 31 December and used leave-one-family-out validation: each fold holds out an entire family and searches for the formula using the other three.

This follow-up gives an MAE of **6.24 K across the four family maxima**, compared with **33.68 K** for the simple reference on the same maxima. This test is more relevant to cross-family generalisation, but it still uses four family maxima; it is not a validation across 263 independent observations or an experimental test on a fifth family.

The 17 and 31 December figures are retained with their respective protocols and should not be conflated.
