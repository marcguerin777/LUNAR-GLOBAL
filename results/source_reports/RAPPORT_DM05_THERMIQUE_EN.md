# DM05: thermal conductance across interfaces

[🇫🇷 Français](RAPPORT_DM05_THERMIQUE_FR.md) · [🇬🇧 English](RAPPORT_DM05_THERMIQUE_EN.md)

**Marc Guérin · Independent developer · Lausanne, Switzerland**  
**Lausanne, Switzerland**

## What I set out to do

I used LUNAR OS to study thermal conductance across material interfaces. I wanted to compare my predictions with published measurements and the reference methods used in the DM05 benchmark.

Interface thermal conductance is written G(T). It relates the heat flux crossing an interface to the applied temperature difference. The corresponding thermal boundary resistance is its inverse:

**R₍K₎(T) = 1/G(T).**

## The data I used

I started from reference points associated with the public DM05 benchmark: the Al/Si and Al/GaN curves from Li et al. (2022), Au/PMMA/Si measurements from Sandell et al. (2020), and the Cu/TiC/diamond ratio reported by Chang et al. (2019).

I retained 17 absolute conductance values across four experimental systems, along with the conductance ratio used for the Chang check. The reference methods do not all cover the same observations: DMM_FULL allows a direct comparison on the 14 Li curve points.

Conductance is expressed in MW m⁻² K⁻¹. For N observations, the mean absolute error (MAE) is:

**MAE = 1/NΣᵢ₌₁ᴺ |Gᵢ,predicted − Gᵢʳᵉᶠᵉʳᵉⁿᶜᵉ|.**

A lower MAE indicates predictions closer to the reference values on the observations being compared. It does not, by itself, establish generalisation to other interfaces.

## The results I obtained

| Model / protocol | Observations | MAE (MW m⁻² K⁻¹) |
|---|---:|---:|
| LUNAR OS, out-of-fold predictions | 17 | 27.158 |
| LUNAR OS, shared curves | 14 | 20.691 |
| DMM_FULL, same curves | 14 | 38.075 |
| AGF_PETMAD, comparable observations | 17 | 132.374 |
| LUNAR OS, nested model selection, shared curves | 14 | 29.358 |

The direct comparison with DMM_FULL uses the same 14 points: 20.691 for LUNAR OS and 38.075 for DMM_FULL. This is approximately 45.7% lower error for LUNAR OS on that subset.

AGF_PETMAD is compared on 17 values. This comparison must remain separate from the comparison on the 14 points shared with DMM_FULL.

## Effect of model selection

The selected formulation was chosen from 32 candidate architectures using the four available systems. When architecture selection uses only the training systems in each fold, the error on the 14 shared points rises to 29.358. This difference measures the effect of model selection on performance.

## Checks against the benchmark

The model passes the Al/Si, Al/GaN and Sandell checks. It fails the Cu/TiC/diamond conductance-ratio check associated with Chang: the calculated ratio is about 1.948, while the reference value to reproduce is 1.48. The result is therefore not a complete reproduction of the benchmark.

The calculations reported here use a van der Waals spring constant of 10 N/m. A source-code comment gives 2 N/m. The laboratory dossier specifies an Au/PMMA/Si measurement without an adhesion layer to compare the predictions made with both values.

## Atomic structures

The repository contains 18 structures in CIF and XYZ formats, together with a manifest describing the files.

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

Measurements on these three interfaces will provide independent thermal-conductance values. They can be compared with the model predictions and the reference data already used.
