# Mathematical verification with Lean 4

[🇫🇷 Français](README.md) · [🇬🇧 English](README_EN.md)

I used Lean to formalise and verify mathematical properties of the two models presented in the DM01 and DM05 studies.

## Source files

- [Main module](lean/LunarProofs.lean), which imports both modules.
- [DM01 code: cuprates](lean/LunarProofs/DM01_Cuprates.lean), with 28 theorems.
- [DM05 code: thermal transport](lean/LunarProofs/DM05_Thermal.lean), with 35 theorems.
- [Axiom dependency inspection](lean/VerifyAxioms.lean).
- [Project configuration](lean/lakefile.toml) and [Lean version](lean/lean-toolchain).

## Build the proofs

From the repository root, run:

\`\`\`bash
cd results/reproducibility/formal-verification/lean
lake build LunarProofs
lake env lean VerifyAxioms.lean
\`\`\`

The project uses Lean 4.14.0 and Mathlib v4.14.0. The GitHub Actions workflow runs these commands and checks that the two modules contain 28 and 35 theorems.

## What these proofs verify

The theorems concern the mathematical expressions written in the modules and the assumptions stated there. For DM01, they include properties of super-exchange, the Mott gap, the Presland dome and d-wave symmetry. For DM05, they cover positivity properties of selected conductance expressions, transmission bounds and properties of the anharmonic factor.

The two modules contain **63 theorems**: 28 for DM01 and 35 for DM05. They verify the formalised mathematical properties under the stated assumptions; this is not experimental validation of the materials.
