# Soumission DM01 du 17 décembre 2026

Ce document récapitule les éléments vérifiables du dossier PDF initial transmis le 17 décembre 2026. Le PDF source original doit être conservé avec sa date et son empreinte lors de son ajout au dépôt.

## Résultat sur le benchmark 3DSC_MP

Le jeu comporte 263 entrées : 70 LSCO, 70 YBCO, 70 BSCCO et 53 HBCCO. L'ajustement de la loi symbolique est fait sur LSCO, YBCO et BSCCO ; HBCCO est laissée hors de la recherche.

La loi retenue est (T_{c,max}=2{,}50,J,(t'/t)), associée au dôme de Presland. Le dossier rapporte 6,42 K d'erreur moyenne sur les trois maxima d'entraînement, 2,90 K sur le maximum HBCCO tenu à l'écart et 4,36 K sur huit entrées HBCCO sélectionnées.

**Limite explicitement déclarée dans le PDF :** les huit entrées HBCCO sont sélectionnées avec (T_c ge 0{,}85 T_{c,max}^{famille}) lorsque le dopage est inconnu. Le seuil est déclaré arbitraire. L'audit ultérieur l'identifie comme filtre dépendant de la cible. Le score de 4,36 K doit être lu comme un résultat sur le sous-ensemble sélectionné, pas sur toute la famille HBCCO sans filtre.

## Les cinq blocs d'observables

Le rapport documente le dôme supraconducteur, l'isolant de Mott antiferromagnétique, la symétrie (d_{x^2-y^2}), le pseudogap (T^*(p)) et le métal étrange. Les valeurs, hypothèses, limites physiques et méthodes sont détaillées dans le [dossier DM01 principal](README.md).

## Vérifications du noyau

Le journal série se termine par `DM01_CINQ_OBSERVABLES =OK`, `DM01_CUPRATES_CMD TOTAL ECHECS=0` et `K_EXIT_CODE=0`. Les 45 contrôles nommés associés aux cinq observables se répartissent ainsi : 7 pour l'observable 1, 7 pour l'observable 2, 21 pour l'observable 3, 3 pour l'observable 4 et 7 pour l'observable 5.

Le dossier initial annonce un binaire de 7 553 130 octets, une arithmétique en virgule fixe de résolution (2^{-20}), un langage et un compilateur dédiés, et une comparaison avec un script Python indépendant. Les empreintes du binaire, du journal et du script sont consignées dans le dossier principal.

## Relation avec l'audit du 31 décembre

La soumission du 17 décembre et l'audit sans filtre du 31 décembre ne mesurent pas le même régime. Le premier chiffre de 4,36 K concerne huit entrées HBCCO filtrées ; le second chiffre de 6,24 K correspond à une validation LOFO sur quatre maxima de famille sans le filtre de 85 %. Le dépôt conserve les deux et précise leurs limites respectives.
