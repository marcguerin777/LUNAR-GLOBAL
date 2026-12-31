# DM05: thermal conductance across solid interfaces

[🇫🇷 Français](README.md) · [🇬🇧 English](README_EN.md)

**Marc Guérin · Independent developer · Lausanne, Switzerland**

 
## In this dossier

1. [Model and results](#model-and-results)
2. [Data and results](#data-and-results-already-obtained)
3. [What the Lean 4 proofs establish](#what-the-lean-4-proofs-establish)
4. [The 18 atomistic configurations](#the-18-supplied-atomistic-configurations)
5. [Laboratory measurements](#measurements-set-out-in-the-laboratory-dossier)
6. [References and files](#references-and-files)


## Model and results

**Complete experimental dossier (4 pages, French):** [Open the DM05 PDF](reports/DM05_Dossier_Laboratoire_FR.pdf)

**The open DM05 challenge and the LUNAR OS result:** Discovered Materials asks for a computational framework that predicts thermal conductance G(T) and interfacial resistance across several solid interfaces without fitting a separate conductance to each specimen, and demonstrates transferable improvement over AMM and DMM models. Its public criteria address predictive accuracy, reproducibility and generalisation, including beyond the visible reference data. To test LUNAR OS against this problem, its architecture explored 32 candidate templates and selected analytical model **t = 23**, combining an acoustic contribution, a temperature-dependent anharmonic correction and an electronic channel. Compared with the documented experimental references below, the model passes three of four checks and fails the Chang check. This shows what LUNAR OS has produced and where it still needs to improve; it is not a complete reproduction of the benchmark.

DM05 concerns the prediction of interfacial thermal conductance (G(T)), expressed in MW·m⁻²·K⁻¹, and the corresponding thermal boundary resistance:

$$
R_K(T)=\frac{1}{G(T)}.
$$

The selected model is analytical template **t = 23**. It extends the parameter-free **t = 18** template with a temperature-dependent anharmonic factor and an electronic channel. Both expressions are formalised in the Lean 4 module `DM05_Thermal.lean`.

$$
G_{t18}(T)=C_0 M_{\mathrm{red}}T^3
J_{\mathrm{phys}}\!\left(\frac{\theta_c}{T},x_k,N_Q\right)
\tau_{\mathrm{ac}}
$$

$$
G_{t23}(T)=G_{t18}(T)
\left[1+\beta\tanh\!\left(\frac{T}{\theta_c}\right)\right]
+G_{\mathrm{el}}.
$$

The acoustic transmission factor and Prasher spring filter are:

$$
\tau_{\mathrm{ac}}=
\frac{4Z_AZ_B}{(Z_A+Z_B)^2},
\qquad
W_P(x,x_k)=\frac{x_k^2}{x^2+x_k^2}.
$$

The anharmonic factor is $F_{\mathrm{anh}}(T)=1+\beta\tanh(T/\theta_c)$. The global parameter selected in the analysis is \(\beta=0.50\). The \(\tanh\) term is used as a temperature-increasing anharmonic correction. Its interpretation as an inelastic contribution, including multi-phonon scattering, is a physical hypothesis to be tested against measurements; Lean does not by itself prove that microscopic mechanism.

In the calculations reported here, the contact spring constant is 100 N/m and the van der Waals spring constant is 10 N/m. A source-code comment gives 2 N/m for the latter, but the executable uses 10 N/m. The results in this dossier therefore correspond to 10 N/m. The laboratory protocol includes an Au/PMMA/Si measurement without an adhesion layer to compare the two predictions.

## Data and results already obtained

The analysis uses 17 absolute conductance values from four experimental systems: 14 Al/Si and Al/GaN curve points from Li et al. (2022), three Sandell et al. (2020) points at 300 K, and the Cu/TiC/diamond ratio from Chang et al. (2019). The reference data in all three studies come from TDTR measurements.

| Comparison | Observations | MAE (MW·m⁻²·K⁻¹) |
|---|---:|---:|
| LUNAR OS, out-of-fold predictions | 17 | 27.158 |
| LUNAR OS, shared Li curves | 14 | 20.691 |
| DMM_FULL, same Li curves | 14 | 38.075 |
| LUNAR OS, Sandell points | 3 | 57.339 |
| LUNAR OS, nested model selection, shared curves | 14 | 29.358 |

The direct LUNAR OS / DMM_FULL comparison uses the same 14 Li points: 20.691 versus 38.075, approximately 45.7% lower MAE for LUNAR OS on that subset. DMM_FULL does not cover the three Sandell points, so its result must not be compared with the 17-point LUNAR OS MAE.

The selected model passes the Al/Si, Al/GaN and Sandell checks, or three of four checks. It fails the Chang check: the calculated ratio is **1.9478**, compared with **1.48** in the reference. DM05 is therefore not a complete reproduction of the benchmark.

Model selection matters. Among 32 candidate templates, the selected model uses one global fitted parameter \(\beta=0.50\), the documented interfacial constants and the four public groups. With nested selection limited to the training systems in each fold, the MAE on the 14 shared points is 29.358.

## What Lean 4 verifies: and what it does not

The `DM05_Thermal.lean` module contains **35 theorems**. It formalises, among other properties:

- positivity of selected conductance expressions under explicit assumptions;
- bounds and symmetry properties of acoustic transmission;
- the Prasher interfacial-stiffness filter;
- the exact identity between \((e^{2u}-1)/(e^{2u}+1)\) and \(\tanh(u)\);
- monotonicity and asymptotic limits of the anharmonic factor;
- properties of conductance in series.

The strict DMM bound applies to the **t = 18** template, which has no fitted parameter. It does not automatically extend to **t = 23**, which adds the anharmonic factor and electronic channel. The theorems verify the formalised expressions and assumptions; they do not certify the real microscopic mechanism or agreement with measurements on new materials.

## The 18 supplied atomistic configurations

The manifest `structures/dm05_structures_bonds_manifest.json` describes **18 atomistic configurations**, each exported in CIF and XYZ formats. For each configuration, it records the chemical formula, atom count, cell dimensions and interfacial bond statistics.

| System | Included configurations | Atoms per configuration |
|---|---|---:|
| Al/GaN | `al_gan_a_interface`, `al_gan_flip_interface`, `al_gan_shift_interface` | 7,012 |
| Al/Si(111) | `al_si111_sharp_interface`, `al_si111_shift_interface`, `al_si111_twin_interface` | 2,016 |
| Au/Ni/PMMA/Si | `au_ni_pmma_si_1_interface`, `au_ni_pmma_si_2_interface` | 2,341 |
| Au/PMMA/Si | `au_pmma_si_1_interface`, `au_pmma_si_2_interface` | 2,161 |
| Au/Ti/PMMA/Si | `au_ti_pmma_si_1_interface`, `au_ti_pmma_si_2_interface` | 2,289 |
| Cu/diamond | `cu_dia_a_interface`, `cu_dia_far_interface` | 3,024 |
| Cu/TiC | `cu_tic_a_interface`, `cu_tic_flip_interface` | 2,496 |
| TiC/diamond | `tic_dia_a_interface`, `tic_dia_flip_interface` | 3,792 |

These 18 configurations are atomistic geometries supplied for inspection and further work. The repository does not currently provide a validated interatomic-potential set or ready-to-run LAMMPS input files. Molecular-dynamics work therefore requires selecting and justifying the potentials, checking compositions and interfaces, and documenting relaxation and simulation conditions. The presence of CIF/XYZ files does not mean that these simulations or validations have already been performed.

## Measurements set out in the laboratory dossier

The results above use published measurements for Al/Si and Al/GaN from Li et al., for Au/PMMA/Si from Sandell et al., and the Cu/TiC/diamond comparison reported by Chang et al. The laboratory dossier then describes three interfaces that were not included in the calibration data:

1. **Al/SiC**, aluminium on silicon carbide.
2. **Cu/AlN**, copper on aluminium nitride.
3. **Au/Cr/PMMA/Si**, gold and chromium layers on PMMA and silicon.

These three stacks are to be measured by TDTR from **100 to 700 K**, in 100 K steps. The protocol also specifies sample preparation and measurement conditions: a 785 to 800 nm pump-probe laser, an 80 MHz repetition rate, 1 to 10 MHz modulation, vacuum deposition below \(10^{-8}\) Torr, a metal transducer of \(80\pm2\) nm, interfacial RMS roughness below 0.5 nm, AFM and HRTEM inspection, and a cryostat covering 100 to 700 K with \(\pm0.5\) K stability. Steady-state heating must remain below 5 K. The dossier also describes signal processing and uncertainty propagation. FDTR is listed as an alternative measurement method.

To distinguish between the two van der Waals spring constants, the protocol specifies a separate measurement on **Au/PMMA/Si without an adhesion layer**. The predictions listed in the dossier are:

$$
\begin{aligned}
k_{\mathrm{vdW}} &= 2\ \mathrm{N/m}
&\Longrightarrow&& G &= 14.9\ \mathrm{MW\,m^{-2}\,K^{-1}},\\
k_{\mathrm{vdW}} &= 10\ \mathrm{N/m}
&\Longrightarrow&& G &= 58.3\ \mathrm{MW\,m^{-2}\,K^{-1}}.
\end{aligned}
$$

The measurement will allow these two values to be compared for that sample.

The protocol also sets the rejection criteria for the three new interfaces. The model is rejected if its MAE exceeds the DMM_FULL reference, about **38 MW·m⁻²·K⁻¹**, or if the relative error over 300 to 700 K exceeds **±25%**, outside the TDTR measurement uncertainty, usually between ±10 and ±15%.

The 18 CIF and XYZ structures supplied with the dossier describe the atomistic systems already collected. Their formulas, atom counts, cell parameters and interfacial distances are listed in the table and manifest. They can be used for structural checks and simulations with suitable interatomic potentials. They are separate from the three new stacks specified for TDTR measurements.

## References and files

**Analysis dated 31 December 2026:** [complete data and results in JSON format](../../data/dm05_thermal_analysis.json) · [DM05 dossier](README_EN.md) · [Experimental dossier PDF (4 pages, French)](reports/DM05_Dossier_Laboratoire_FR.pdf)

- [Technical report in French](../../source_reports/RAPPORT_DM05_THERMIQUE_FR.md)
- [Technical report in English](../../source_reports/RAPPORT_DM05_THERMIQUE_EN.md)
- [Analysis data](../../data/dm05_thermal_analysis.json)
- [Manifest of the 18 atomistic configurations](structures/dm05_structures_bonds_manifest.json)
- [CIF and XYZ structures](structures/)
- [DM05 Lean module](../../reproducibility/formal-verification/lean/LunarProofs/DM05_Thermal.lean)
- [Lean documentation and build instructions](../../reproducibility/formal-verification/README_EN.md)

[Challenge reference: Discovered Materials · Predicting Heat Transport across Solid Interfaces](https://grandchallenges.discoveredmaterials.com/interfacial-heat-transport/)
