# DM01: data and verification material

[🇫🇷 Français](README_PACK_LABO_V16.md) · [🇬🇧 English](README_PACK_LABO_V16_EN.md)

This dossier contains the data, crystal structures, figures, scripts and reports related to the DM01 study across four cuprate families.

## Reports and code

- [Study summary in French](README.md)
- [Research summary in English](README_EN.md)
- [French laboratory report (original version)](reports/DM01_Cuprates_Pack_Labo_V16_FR.pdf)
- [English laboratory report (original version)](reports/DM01_Cuprates_Pack_Labo_V16_EN.pdf)
- [Lean documentation and build instructions](../../reproducibility/formal-verification/README_EN.md)
- [DM01 Lean source](../../reproducibility/formal-verification/lean/LunarProofs/DM01_Cuprates.lean)
- [DM05 Lean source](../../reproducibility/formal-verification/lean/LunarProofs/DM05_Thermal.lean)

## Data and structures

- **audit_data/** contains the 3DSC_MP dataset, numerical results and calculation logs.
- **structures_cif_xyz/** contains crystal structures in CIF and XYZ formats, bond lists and the manifest.
- **figures_3d/** contains structure views and result plots.
- **scripts/** contains the programs I used to calculate the results and prepare the supporting material.
- **SHA256_MANIFEST.txt** can be used to check file integrity.

## DM01 relationships and experiments

The relationship under study links the maximum critical temperature to the antiferromagnetic exchange energy J and the electronic hopping ratio t'/t:

**Maximum critical-temperature relationship: T₍c,max₎ = 2.50 × J × (t′/t).**

**Presland dome: T₍c₎(p) = T₍c,max₎ × max[0, 1 − 82.6 × (p − 0.16)²].**

The dependence of critical temperature on doping is described by the Presland dome:

The main test concerns a fifth cuprate family, independent of the four families used in the analysis, for example a thallium- or mercury-based compound. The dossier specifies crystal-structure characterisation by X-ray diffraction, measurement of J by INS or RIXS, and determination of t'/t by ARPES. The prediction is calculated before the superconducting properties are measured. The experimental maximum is then determined across a doping series using SQUID magnetometry and four-probe resistivity. Agreement requires a deviation no greater than 20% and no greater than 25 K.

The secondary check concerns the doping data in 3DSC_MP. Doping p is known for 33 of the 263 entries and is missing for **230 entries**: 37 LSCO, 70 YBCO, 70 BSCCO and 53 HBCCO. Hall-effect or thermopower measurements will complete these values and show whether the approximately 37% overprediction of the LSCO maximum is associated with the missing doping values or with a limitation of the Presland dome.

## The two stages of the analysis

The 17 December 2026 dossier archives my first analysis. It includes the 4.36 K score on eight HBCCO entries selected using a threshold that depends on the target. I am keeping this result to preserve the history of the initial submission, but it does not describe the whole family.

On 31 December, I removed that filter and reran LOFO validation across the four family maxima, obtaining an MAE of 6.24 K. The complementary experimental test concerns a fifth independent family, ideally thallium-based if samples are available. Measurements would cover phase, composition, oxygen content, resistivity and magnetic susceptibility. Thallium compounds require suitable facilities and dedicated safety procedures.
