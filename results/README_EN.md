# Research work

[🇫🇷 Français](README.md) · [🇬🇧 English](README_EN.md)

LUNAR OS is applied to scientific problems where reducing search spaces and identifying predictive relationships can guide computation and experimental testing.

## DM01: cuprate superconductivity

[Read the DM01 dossier](dossiers/superconductors-dm01/README_EN.md)

The 3DSC_MP dataset contains 263 entries across LSCO, YBCO, BSCCO and HBCCO. The relationship under study links the maximum critical temperature to J and t'/t. After the 31 December re-evaluation, leave-one-family-out validation across the four family maxima gives an MAE of 6.24 K, compared with 33.68 K for the simple reference. The dossier describes the fifth-family test using X-ray diffraction, INS or RIXS, ARPES, SQUID magnetometry and four-probe resistivity. The measured maximum must be no more than 20% and 25 K away from the prediction. A further 230 doping values are missing from the dataset.

## DM05: thermal transport across solid interfaces

[Read the DM05 dossier](dossiers/thermal-dm05/README_EN.md)

The current comparisons use published measurements from Li, Sandell and Chang. On the 14 points shared with DMM_FULL, the MAE is 20.691 compared with 38.075 MW m⁻² K⁻¹. The Chang ratio remains different from the reference, at 1.948 calculated versus 1.48 reported. The laboratory dossier sets out TDTR measurements on Al/SiC, Cu/AlN and Au/Cr/PMMA/Si, an Au/PMMA/Si measurement without an adhesion layer to compare spring constants of 2 and 10 N/m, and the 18 atomistic structures.

## Three additional results to test

The results on European soils, wheat under drought and combined-cycle power output are also open to testing with teams in environmental science, agronomy and energy.

## Mathematical verification

[Lean 4 documentation](reproducibility/formal-verification/README_EN.md) · [DM01 code](reproducibility/formal-verification/lean/LunarProofs/DM01_Cuprates.lean) · [DM05 code](reproducibility/formal-verification/lean/LunarProofs/DM05_Thermal.lean)

The two Lean modules contain 63 theorems formalising mathematical properties of the models. This verification complements the numerical analyses; it does not replace tests on real materials.

## Experimental work

The DM01 and DM05 dossiers describe the source data, the results obtained and the measurements planned for the next stage. Their protocols can be used by teams with access to the relevant samples and experimental facilities.
