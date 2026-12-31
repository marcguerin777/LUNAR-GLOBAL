# LUNAR OS

[🇫🇷 Français](README.md) · [🇬🇧 English](README_EN.md)

[Repository index](INDEX_EN.md) · [Index du dépôt](INDEX.md)

**LUNAR OS is an autonomous scientific-computing architecture designed to explore, compare and reduce search spaces.** It combines an execution environment, programming language, compiler and computational tools to identify relationships, evaluate hypotheses, select promising directions and discard options that do not meet a problem's constraints. The goal is to direct expensive calculations and experiments towards the paths that provide the most useful information.

I am developing this approach for problems in **materials science, energy, chemistry, biology and health**, as well as other fields where computational costs rise sharply with system complexity.

### An autonomous system

LUNAR OS currently occupies approximately **9.5 MB**. It has its own kernel, programming language and compiler. The system is self-hosted and currently runs under **QEMU on x86 architecture**. Its bare-metal execution trace is available in the [complete kernel serial log](results/dossiers/superconductors-dm01/audit_data/kernel_serial_log.txt). It documents the five DM01 observables and ends with `DM01_CINQ_OBSERVABLES =OK`, `TOTAL ECHECS=0` and `K_EXIT_CODE=0`. The verification dossier records **45 checks** across the five observables. This architecture is a computational foundation that is still being developed and expanded. I am seeking scientific and industrial partners to help develop it, apply it to new problems and compare its outputs against independent data and experiments.

## Two scientific applications

The DM01 and DM05 studies are not arbitrary examples: they come from two **open challenges** in the *Discovered Materials Grand Challenges* programme — Challenge 01 on cuprate superconductivity and Challenge 05 on heat transport across solid interfaces. These challenges set out specific scientific problems and publish their objectives, datasets or reference measurements, and evaluation criteria. I used them as test cases for LUNAR OS: applying its computational architecture to these problems and assessing the resulting outputs against the criteria made public by the organisers for evaluating submissions. This makes it possible to show what LUNAR OS produces, which results withstand comparison and what still needs improvement. It does not mean that either challenge has been officially won or that all of its criteria have been met.

## DM01: cuprate superconductivity

[Read the DM01 dossier](results/dossiers/superconductors-dm01/README_EN.md) · [Initial submission PDF (17 December, 17 pages, French)](results/dossiers/superconductors-dm01/reports/DM01_Soumission_17_Decembre_2026_FR.pdf) · [Laboratory pack PDF (English)](results/dossiers/superconductors-dm01/reports/DM01_Cuprates_Pack_Labo_V16_EN.pdf) · [Pack laboratoire PDF (français)](results/dossiers/superconductors-dm01/reports/DM01_Cuprates_Pack_Labo_V16_FR.pdf) · [Initial analysis in Markdown](results/dossiers/superconductors-dm01/SOUMISSION_17_DECEMBRE_2026_EN.md)

I started from the 3DSC_MP dataset made available for the open DM01 challenge. It contains 263 entries across four cuprate families: LSCO, YBCO, BSCCO and HBCCO. The challenge asks for a predictive theory that can explain multiple independent experimental observations within a consistent microscopic framework. Its published evaluation criteria include predictive accuracy, breadth of explanation and physical consistency.

**A candidate relationship identified by LUNAR OS.** From the 263 entries in 3DSC_MP, LUNAR OS's computational architecture brought out a quantitative relationship connecting the antiferromagnetic exchange scale J and electronic hopping ratio t′/t to the maximum critical temperature of cuprates. This is the central output of the DM01 application: an explicit mathematical expression derived from the data, turned into a quantitative hypothesis and tested in the 17 and 31 December analyses. It is a computational discovery and a candidate relationship; its validity as a general physical law still requires experimental confirmation:

**Maximum critical-temperature relationship: T₍c,max₎ = 2.50 × J × (t′/t).**

**Presland dome: T₍c₎(p) = T₍c,max₎ × max[0, 1 − 82.6 × (p − 0.16)²].**

Here, J is the energy scale associated with magnetic exchange between neighbouring spins. The ratio t′/t compares the second-neighbour hopping amplitude with the first-neighbour amplitude. The result is expressed in kelvin when J is given in millielectronvolts.

I combine this scaling law with the empirical Presland dome, which describes how critical temperature changes with hole doping p, the number of holes per copper atom.

The top of the dome is near p = 0.16. Outside the region where the bracketed term is positive, the critical temperature is set to zero.

To test this relationship, the DM01 dossier sets out measurements on a fifth cuprate family, independent of the four families in the dataset. The protocol covers X-ray diffraction, measurement of J by INS or RIXS, determination of t'/t by ARPES, then a doping series measured by SQUID magnetometry and four-probe resistivity. The difference between the measured and calculated maximum must not exceed either 20% or 25 K. The dossier also calls for the **230 missing doping values among the 263 entries** to be completed. [DM01 dossier and protocol](results/dossiers/superconductors-dm01/README_EN.md).

### First analysis, 17 December 2026

[Open the complete 17 December PDF report (17 pages, French)](results/dossiers/superconductors-dm01/reports/DM01_Soumission_17_Decembre_2026_FR.pdf) · [Read the Markdown report](results/dossiers/superconductors-dm01/SOUMISSION_17_DECEMBRE_2026_EN.md) · [Version française](results/dossiers/superconductors-dm01/SOUMISSION_17_DECEMBRE_2026.md)

On 17 December, I searched for the relationship using LSCO, YBCO and BSCCO, then kept HBCCO aside to see whether it could be recovered on a family that had not been used to build the formula.

The initial report gives a **6.42 K** mean error on the maxima of the three fitting families and a **2.90 K** error on the held-out HBCCO family maximum. It also reports a **4.36 K MAE on eight HBCCO entries**. That last figure is tied to a selection rule: where doping was unknown, only entries with a critical temperature at least 85% of their family maximum were retained. This threshold depends on the target value, so the 4.36 K result does not describe all 53 HBCCO entries without filtering.

### Re-running the test, 31 December 2026

[Open the DM01 results and audit dated 31 December](results/dossiers/superconductors-dm01/README_EN.md#re-running-the-test-31-december-2026) · [Read the complete V16 re-evaluation PDF (31 December, 6 pages, French)](results/dossiers/superconductors-dm01/reports/DM01_Reevaluation_V16_31_Decembre_2026_FR.pdf) · [Laboratory pack PDF (English)](results/dossiers/superconductors-dm01/reports/DM01_Cuprates_Pack_Labo_V16_EN.pdf) · [Reproducible audit data](results/dossiers/superconductors-dm01/audit_data/v16_audit_results.json)

I then wanted to see whether the relationship could be recovered when an entire family was excluded from the search. I removed the 85% filter and reran the evaluation using *leave-one-family-out* (LOFO) cross-validation. At each fold, one family is held out, the relationship is searched using the other three, and the resulting formula is used to predict the held-out family maximum.

| Held-out family | Predicted maximum | Measured maximum | Absolute error |
|---|---:|---:|---:|
| LSCO | 63.29 K | 45.20 K | 18.09 K |
| YBCO | 95.62 K | 93.90 K | 1.72 K |
| BSCCO | 105.00 K | 107.25 K | 2.25 K |
| HBCCO | 130.00 K | 132.90 K | 2.90 K |

Across these four maxima, the LOFO MAE is **6.24 K**, compared with **33.68 K** for the simple reference evaluated on the same families. This represents an approximately **81.5% reduction in mean error** in this evaluation. The J(t′/t) form was retained in all four folds; the selected coefficient was 2.55 in two folds and 2.50 in the other two. The audit also reports an exact permutation test of p = 0.0417 and a BH q-value of 0.0486.

This is an encouraging result for cross-family generalisation. It is based, however, on four family maxima; testing on an independent fifth experimental family remains the decisive next step.

The two dates mark two stages of the same work. On **17 December**, I documented the first analysis using the challenge dataset. On **31 December**, I reran the evaluation without the target-dependent filter and tested transfer from one family to another. The 4.36 K and 6.24 K scores refer to different sets of observations and should be read with their respective protocols.

The initial dossier also covers five computational blocks: the superconducting dome, antiferromagnetic Mott insulator, d-wave symmetry, pseudogap and strange-metal transport. The kernel log records 45 checks across these five blocks and indicates that all recorded checks completed without failure.

## DM05: thermal transport across solid interfaces

[Read the DM05 dossier](results/dossiers/thermal-dm05/README_EN.md) · [DM05 experimental laboratory PDF (4 pages, French)](results/dossiers/thermal-dm05/reports/DM05_Dossier_Laboratoire_FR.pdf) · [DM05 analysis dated 31 December 2026 — data and results](results/data/dm05_thermal_analysis.json)

The open DM05 challenge asks for a computational framework that predicts thermal conductance G(T) and interfacial resistance without fitting a separate conductance to each specimen, while providing transferable improvement over AMM and DMM models. Its published criteria address predictive accuracy, reproducibility and generalisation to other interfaces. I used this problem and its experimental references to put LUNAR OS to the test.

For DM05, LUNAR OS explored 32 candidate templates and selected analytical model **t = 23**. It combines an acoustic contribution, a temperature-dependent anharmonic correction and an electronic channel:

**G₂₃(T) = G₁₈(T) × [1 + 0.50 × tanh(T/θc)] + Gₑₗ.**

For DM05, thermal conductance across an interface, written G(T), describes heat transfer through the interface. The corresponding thermal boundary resistance is its inverse:

**R₍K₎(T) = 1/G(T).**

I used 17 conductance values from four experimental systems: 14 points from the Li (2022) curves, three Sandell (2020) points at 300 K, and the conductance ratio associated with Chang (2019). The values are expressed in MW m⁻² K⁻¹.

To compare predictions with measurements, I use the mean absolute error (MAE):

**MAE = 1/N Σᵢ₌₁ᴺ |Gᵢ,predicted − Gᵢ,measured|.**

On the **14 points shared** with DMM_FULL, the MAE from LUNAR OS is **20.691**, compared with **38.075 MW m⁻² K⁻¹** for DMM_FULL. This is approximately **45.7% lower error** on the same observations. Across all 17 values in the analysis, the out-of-fold MAE is 27.158. When architecture selection is repeated inside the folds, the MAE on the 14 shared points is 29.358.

The DM05 results use published measurements from Li, Sandell and Chang. The Chang ratio remains different from the reference, at 1.948 calculated versus 1.48 reported. The laboratory dossier then sets out three TDTR measurements on interfaces absent from the calibration data: Al/SiC, Cu/AlN and Au/Cr/PMMA/Si. It also specifies an Au/PMMA/Si measurement without an adhesion layer to compare spring constants of 2 and 10 N/m. The 18 supplied atomistic structures are listed in the DM05 dossier. [DM05 dossier and protocol](results/dossiers/thermal-dm05/README_EN.md).

## Outputs produced by LUNAR OS

Across these two challenges, LUNAR OS generated identifiable outputs: for DM01, a candidate mathematical relationship linking J and t′/t to maximum T₍c₎, followed by predictions and audits on 17 and 31 December; for DM05, an analytical model selected from 32 candidate templates, its numerical predictions and a quantified comparison with published references. The architecture therefore does more than describe a method: it generates explicit relationships and models, tests them against available criteria and makes both the results and the remaining limitations visible.

## Mathematical verification

[Lean documentation and build instructions](results/reproducibility/formal-verification/README_EN.md) · [DM01 code](results/reproducibility/formal-verification/lean/LunarProofs/DM01_Cuprates.lean) · [DM05 code](results/reproducibility/formal-verification/lean/LunarProofs/DM05_Thermal.lean)

I have formalised **28 theorems for DM01** and **35 for DM05**, 63 in total. Lean checks proofs of the mathematical properties written in these files, under their stated assumptions. This verifies the logical consistency of the expressions and proofs. Testing the models against real materials remains a separate experimental step.

## Three additional results to test

The same methods have produced three further relationships in other fields. I am looking for partners to test them against independent data and appropriate experiments.

### European soil carbon

Using LUCAS Topsoil data, I obtained a two-variable nonlinear formula based on fine-earth bulk density and latitude to estimate soil organic carbon stock. This is the only one of these three results that I have already replicated on a second independent dataset. The reported gains over linear regression are **3.21 and 4.58 points**.

I am looking for soil-science teams with field measurements to test this relationship across additional regions and soil types, particularly for organic-carbon mapping and carbon-stock monitoring.

### Wheat under drought and elevated CO₂

I developed a four-operation closed-form equation that uses only days after sowing and elevated CO₂ level to estimate soil-water retention during drought. The reported gain over Ridge is **8.59 points**.

I am looking for an agronomy team with lysimeter facilities to test this relationship under different soil-moisture, crop-development and CO₂ conditions.

### Combined-cycle power generation

I also obtained a closed-form analytical relationship for estimating the electric power output of a combined-cycle gas-and-steam power plant. The reported score is **93.61%**, compared with **93.14% for linear regression**.

The value of this result is an explicit and interpretable relationship between operating conditions and power output. A collaboration with a plant operator, equipment supplier or energy-systems team could test it against industrial time series and assess its potential for performance monitoring, drift detection and operational optimisation. Comparison with more advanced models would help determine when a compact analytical expression offers practical value.

## Four known relationships recovered by the engine

To check that the engine is not simply selecting arbitrary correlations, I also used reference cases where the expected relationships are already known. Across four separate datasets, LUNAR OS recovered:

1. **ChEMBL:** the logarithmic relationship between pChEMBL activity and inhibitory concentration IC₅₀.
2. **LINCS:** standard relationships used in gene-expression signatures.
3. **GDSC2:** statistical z-score normalisation of anticancer drug sensitivity.
4. **Concrete:** the classical relationship between mechanical strength, water/cement ratio and curing time.

These are positive controls. They show that the engine can recover established mathematical structures in data before being applied to less documented relationships. This is an important calibration step when evaluating the search for new relationships.

## Collaboration and experimental validation

I invite **research teams, laboratories and companies** with experimental facilities or independent datasets to examine and test the DM01 and DM05 results.

For DM01, I am looking for a superconductivity team with samples from a fifth cuprate family not included in the analysis. For DM05, I am looking for a team with thermal-characterisation facilities, particularly TDTR, to test the predictions on additional interfaces.

I am also open to collaborations on the three additional directions: soil carbon, wheat under water stress and combined-cycle power generation. More broadly, a company or laboratory can bring forward its own problem in **materials, chemistry, biology, health or energy**. Where a problem involves many possible configurations, costly simulations or difficult-to-use datasets, we can assess together how LUNAR OS could reduce the search space and identify testable directions.

## References

- [DM01 challenge: Cuprate superconductivity](https://grandchallenges.discoveredmaterials.com/cuprate-superconductivity/)
- [DM05 challenge: Interfacial heat transport](https://grandchallenges.discoveredmaterials.com/interfacial-heat-transport/)
- [Discovered Materials Grand Challenge rules](https://grandchallenges.discoveredmaterials.com/official-rules)

## Contact

I welcome enquiries from **laboratories, industry partners and research teams** interested in bringing forward their own challenges in **materials science, chemistry, biology, health or energy**. We can explore together how my computational engine, LUNAR OS, could be used to investigate these problems, compare possible directions and identify results for experimental testing.

To discuss a project, propose a use case or explore a collaboration:

- **Email:** [marcemmanuelguerin777@gmail.com](mailto:marcemmanuelguerin777@gmail.com)
- **LinkedIn:** [Marc-Emmanuel Guerin](https://www.linkedin.com/in/marc-emmanuel-guerin-0181971a7/)
