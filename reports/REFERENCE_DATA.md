# Données de référence externes collectées (PubChem)

Date : 2026-12-30T17:41:29.397040+00:00
Source : PubChem PUG REST (NCBI — Public Domain)
Composés collectés : 10
Répertoire temporaire : /tmp/lunar_ref_qc8otubs

## Principes
- Valeurs de référence OFFICIELLES : propriétés moleculaires PubChem
  (formule, masse moleculaire, SMILES, XLogP, nom IUPAC).
- Traçabilité : CID, URL de requête, SHA-256 de chaque réponse.
- Validation stricte par domaine via PubChemValidator.

## Limites honnêtes (rappel mission)
- PubChem fournit des propriétés MOLECULAIRES de référence, PAS les
  propriétés de matériaux en vrac (band gap, conductivité, etc.). Les
  critères métiers de type `band_gap_value`, `energy_gain`,
  `plasma_stability` restent NON couverts tant qu'une source structurée
  de ces valeurs n'est pas identifiée et collectée.
- Cette collecte documente des valeurs de référence chimiques réelles,
  pas une validation complète des critères métiers.

## Domaine 02 — Puces et semi-conducteurs

- ✅ **silicon** (CID 5461123) — Élément semi-conducteur de référence
  - Formule : Si | Masse : 28.085 g/mol | XLogP : None
  - SMILES : None
  - SHA-256 : `89ef72543117a9a2…` | URL : https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/name/silicon/property/MolecularFormula,MolecularWeight,CanonicalSMILES,IsomericSMILES,XLogP,IUPACName/JSON

- ✅ **germanium** (CID 6326954) — Semi-conducteur de référence
  - Formule : Ge | Masse : 72.63 g/mol | XLogP : None
  - SMILES : None
  - SHA-256 : `d9ce67a960c94b33…` | URL : https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/name/germanium/property/MolecularFormula,MolecularWeight,CanonicalSMILES,IsomericSMILES,XLogP,IUPACName/JSON

- ✅ **gallium arsenide** (CID 14770) — Semi-conducteur III-V de référence
  - Formule : AsGa | Masse : 144.645 g/mol | XLogP : None
  - SMILES : None
  - SHA-256 : `1ac1fa533ee75c7d…` | URL : https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/name/gallium%20arsenide/property/MolecularFormula,MolecularWeight,CanonicalSMILES,IsomericSMILES,XLogP,IUPACName/JSON


Validation stricte (PubChemValidator) : ✅ **passed** — 3 composés, failed=[]


## Domaine 03 — Batteries

- ✅ **lithium** (CID 3028194) — Métal d'anode de référence
  - Formule : Li | Masse : 7.0 g/mol | XLogP : None
  - SMILES : None
  - SHA-256 : `de334e0d293d434f…` | URL : https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/name/lithium/property/MolecularFormula,MolecularWeight,CanonicalSMILES,IsomericSMILES,XLogP,IUPACName/JSON

- ✅ **graphite** (CID 5462310) — Matériau d'anode de référence
  - Formule : C | Masse : 12.011 g/mol | XLogP : 0.6
  - SMILES : None
  - SHA-256 : `c333803067345102…` | URL : https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/name/graphite/property/MolecularFormula,MolecularWeight,CanonicalSMILES,IsomericSMILES,XLogP,IUPACName/JSON

- ✅ **lithium iron phosphate** (CID 15320824) — Matériau de cathode LiFePO4 de référence
  - Formule : FeLiO4P | Masse : 157.8 g/mol | XLogP : None
  - SMILES : None
  - SHA-256 : `f25545c2d7c2e1b6…` | URL : https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/name/lithium%20iron%20phosphate/property/MolecularFormula,MolecularWeight,CanonicalSMILES,IsomericSMILES,XLogP,IUPACName/JSON


Validation stricte (PubChemValidator) : ✅ **passed** — 3 composés, failed=[]


## Domaine 10 — Biologie moléculaire et protéines

- ✅ **caffeine** (CID 2519) — Molécule organique de référence
  - Formule : C8H10N4O2 | Masse : 194.19 g/mol | XLogP : -0.1
  - SMILES : None
  - SHA-256 : `69036d601f574eb5…` | URL : https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/name/caffeine/property/MolecularFormula,MolecularWeight,CanonicalSMILES,IsomericSMILES,XLogP,IUPACName/JSON

- ✅ **glucose** (CID 5793) — Sucre de référence
  - Formule : C6H12O6 | Masse : 180.16 g/mol | XLogP : -2.6
  - SMILES : None
  - SHA-256 : `c42e51c91ed94be9…` | URL : https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/name/glucose/property/MolecularFormula,MolecularWeight,CanonicalSMILES,IsomericSMILES,XLogP,IUPACName/JSON


Validation stricte (PubChemValidator) : ✅ **passed** — 2 composés, failed=[]


## Domaine 24 — Nouveaux matériaux résistants

- ✅ **titanium dioxide** (CID 26042) — Matériau céramique de référence
  - Formule : O2Ti | Masse : 79.866 g/mol | XLogP : None
  - SMILES : None
  - SHA-256 : `f546ca9c436bd326…` | URL : https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/name/titanium%20dioxide/property/MolecularFormula,MolecularWeight,CanonicalSMILES,IsomericSMILES,XLogP,IUPACName/JSON

- ✅ **silicon carbide** (CID 9863) — Matériau céramique haute performance de référence
  - Formule : CSi | Masse : 40.096 g/mol | XLogP : None
  - SMILES : None
  - SHA-256 : `058579ccf56d754c…` | URL : https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/name/silicon%20carbide/property/MolecularFormula,MolecularWeight,CanonicalSMILES,IsomericSMILES,XLogP,IUPACName/JSON


Validation stricte (PubChemValidator) : ✅ **passed** — 2 composés, failed=[]


