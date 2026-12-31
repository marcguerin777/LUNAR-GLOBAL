# Vérification mathématique avec Lean 4

[🇫🇷 Français](README.md) · [🇬🇧 English](README_EN.md)

J'ai utilisé Lean pour formaliser et vérifier des propriétés mathématiques des deux modèles présentés dans les dossiers DM01 et DM05.

## Les fichiers

- [Module principal](lean/LunarProofs.lean), qui importe les deux modules.
- [Code DM01 : cuprates](lean/LunarProofs/DM01_Cuprates.lean), avec 28 théorèmes.
- [Code DM05 : transport thermique](lean/LunarProofs/DM05_Thermal.lean), avec 35 théorèmes.
- [Vérification des dépendances axiomatiques](lean/VerifyAxioms.lean).
- [Configuration du projet](lean/lakefile.toml) et [version de Lean](lean/lean-toolchain).

## Compiler les preuves

Depuis la racine du dépôt, exécuter :

\`\`\`bash
cd results/reproducibility/formal-verification/lean
lake build LunarProofs
lake env lean VerifyAxioms.lean
\`\`\`

Le projet utilise Lean 4.14.0 et Mathlib v4.14.0. Le workflow GitHub Actions exécute ces commandes et vérifie que les deux modules contiennent bien 28 et 35 théorèmes.

## Ce que ces preuves vérifient

Les théorèmes portent sur les expressions mathématiques écrites dans les modules et sur les hypothèses qui y sont précisées. Pour DM01, ils couvrent notamment le super-échange, le gap de Mott, le dôme de Presland et la symétrie d'onde d. Pour DM05, ils portent entre autres sur la positivité de certaines expressions de conductance, des bornes de transmission et des propriétés du facteur anharmonique.

Les deux modules regroupent **63 théorèmes** : 28 pour DM01 et 35 pour DM05. Ils vérifient les propriétés mathématiques formalisées sous les hypothèses indiquées ; cette vérification ne constitue pas une validation expérimentale des matériaux.
