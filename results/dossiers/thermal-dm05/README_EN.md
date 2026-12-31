# DM05 · Thermal conductance across solid interfaces

**Marc Guérin · Creator of LUNAR OS · Independent developer based in Lausanne**

## Objective

The **Predicting Heat Transport across Solid Interfaces** challenge asks for predictions of thermal conductance (G(T)) and interfacial resistance (R_K(T)=1/G(T)), without fitting a conductance separately for each specimen.

The public benchmark describes three groups of tests: Al(111)/Si(111) and Al(111)/GaN(0001) curves between 80 and 700 K; the effect of a 10 nm TiC layer on Cu/diamond; and the effect of Ti or Ni adhesion layers in Au/PMMA/Si.

## Data used

The retained analysis covers 17 absolute conductance values and four experimental systems. The data include 14 Li 2022 curve points, three Sandell points at 300 K and one Chang ratio with its reference. The quantity is expressed in MW m⁻² K⁻¹.

Eighteen atomic structures are retained in CIF and XYZ formats with a manifest.

## Comparative results

| Model / protocol | Observations | MAE (MW m⁻² K⁻¹) |
|---|---:|---:|
| LUNAR OS, out-of-fold predictions | 17 | 27.158 |
| LUNAR OS, shared Li curves | 14 | 20.691 |
| DMM_FULL, same Li curves | 14 | 38.075 |
| AGF_PETMAD | 17 | 132.374 |
| LUNAR OS, nested architecture selection, shared curves | 14 | 29.358 |

The direct comparison with DMM_FULL uses the same 14 curves: 20.691 versus 38.075, approximately 45.7% lower error for the selected model. This comparison excludes the three Sandell points, which DMM_FULL does not cover.

Model selection has a measurable effect: nested architecture selection raises MAE to 29.358 on the 14 shared curves. The selected formulation uses one global fitted parameter (eta=0.50), two declared spring constants and selection among 32 templates using the four public groups. The audit also notes an inconsistency to resolve: a source-code comment states 2 N/m for the vdW spring, while the executable calculation applies 10 N/m.

## Public benchmark checks

The selected model passes the Al/Si, Al/GaN and Sandell checks. It fails the Chang conductance-ratio check: the calculated ratio is about 1.948, while the benchmark calls for 1.48. The result must therefore not be presented as a complete solution of DM05.

## What Lean establishes

The `DM05_Thermal.lean` module contains 35 theorems. It formalises positivity under explicit assumptions, bounds, acoustic-transmission properties, equivalence between the kernel's exponential expression and `Real.tanh`, asymptotic limits of the anharmonic factor and series-conductance properties.

The strict DMM bound applies to `G_if_t18`, the formulation without a fitted parameter. It does not automatically extend to the fitted formulation used for the main result. The zero- and high-temperature limits concern the anharmonic factor, not the complete conductance function in every formulation.

The proofs concern the formalised expressions and their assumptions. They do not prove that real materials follow the model.

## Experimental validation sought

I am looking for a thermal-characterisation team with TDTR facilities to repeat measurements on the benchmark interfaces, particularly cases where the model failed or remains sensitive to parameter selection.

I propose depositing predictions before measurements, agreeing comparison criteria in advance and then testing additional interfaces held out from the current analysis.

## Documents

- [Technical report in French](../../source_reports/RAPPORT_DM05_THERMIQUE_FR.md)
- [Technical report in English](../../source_reports/RAPPORT_DM05_THERMIQUE_EN.md)
- [Analysis data](../../data/dm05_thermal_analysis.json)
- [CIF and XYZ structures](structures/)
- [DM01 and DM05 Lean code](../../reproducibility/formal-verification/README_EN.md)

## Challenge reference

[Discovered Materials · Predicting Heat Transport across Solid Interfaces](https://grandchallenges.discoveredmaterials.com/interfacial-heat-transport/)
