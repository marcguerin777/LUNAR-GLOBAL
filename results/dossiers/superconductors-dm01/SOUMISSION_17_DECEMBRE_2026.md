# DM01 : analyse du 17 décembre 2026

[🇫🇷 Français](SOUMISSION_17_DECEMBRE_2026.md) · [🇬🇧 English](SOUMISSION_17_DECEMBRE_2026_EN.md)

Ce dossier présente les résultats obtenus le **17 décembre 2026** à partir du jeu 3DSC_MP mis à disposition dans le cadre du Discovered Materials Grand Challenge 01. Le test repris le 31 décembre, avec un protocole différent, est détaillé dans le [dossier DM01 principal](README.md).

## Les données et la première démarche

Le jeu rassemble 263 entrées : 70 LSCO, 70 YBCO, 70 BSCCO et 53 HBCCO. J'ai utilisé l'architecture de calcul de LUNAR OS pour analyser LSCO, YBCO et BSCCO, puis gardé HBCCO à part pour un premier test sur une famille qui n'avait pas servi à déterminer la relation.

La relation obtenue pour le maximum de température critique est :

**T₍c,max₎ = A J (t′)/(t), A = 2,50.**

J'ai associé cette relation au dôme de Presland pour décrire la variation avec le dopage en trous p :

**T₍c₎(p) = T₍c,max₎ [1 − 82,6(p − 0,16)²],**

en ramenant à zéro les valeurs négatives du facteur entre crochets. J désigne l'échelle d'échange antiferromagnétique et t′/t le rapport entre deux amplitudes de saut du modèle.

## Les résultats du 17 décembre

| Mesure | Résultat |
|---|---:|
| Erreur moyenne sur les maxima des trois familles d'entraînement | 6,42 K |
| Erreur sur le maximum HBCCO tenu à l'écart | 2,90 K |
| MAE sur 99 entrées d'entraînement sélectionnées | 12,61 K |
| Corrélation de Pearson sur ces 99 entrées | 0,946 |
| R² sur ces 99 entrées | 0,728 |
| MAE sur les 8 entrées HBCCO sélectionnées | 4,36 K |

La MAE est l'erreur absolue moyenne : pour chaque observation, on prend la différence entre la prédiction et la valeur de référence, on la rend positive, puis on calcule la moyenne de ces écarts. Pour les entrées HBCCO dont le dopage était inconnu, j'avais retenu celles qui respectaient le seuil T₍c₎ ≥ 0,85 T₍c,max(famille)₎. Le rapport initial indiquait que ce seuil était arbitraire. Comme il dépend de la cible, le score de 4,36 K ne décrit pas les 53 entrées HBCCO sans filtre.

## Cinq aspects physiques étudiés

Dans cette première version, j'ai travaillé sur cinq blocs : le dôme supraconducteur, l'isolant de Mott antiferromagnétique, la symétrie d₍x²−y²₎, le pseudogap T⁎(p) et le métal étrange. J'explique les équations, les valeurs obtenues et les limites de chaque bloc dans le [dossier DM01 principal](README.md).

## Vérifications du calcul

Le journal série se termine par les messages « DM01_CINQ_OBSERVABLES =OK », « DM01_CUPRATES_CMD TOTAL ECHECS=0 » et « K_EXIT_CODE=0 ». Les 45 contrôles nommés se répartissent ainsi : 7 pour le premier bloc, 7 pour le deuxième, 21 pour le troisième, 3 pour le quatrième et 7 pour le cinquième.

Le dossier initial documente un binaire de 7 553 130 octets, une arithmétique en virgule fixe de résolution 2⁻²⁰, un langage et un compilateur dédiés, ainsi qu'une comparaison avec un script Python indépendant. Les empreintes du binaire, du journal et du script sont indiquées dans le dossier principal.

## Ce que l'analyse du 31 décembre apporte

En reprenant le protocole, j'ai vu que le filtre de 85 % utilisé pour les huit points HBCCO dépendait de la valeur cible. Je ne voulais pas laisser ce score seul donner l'impression qu'il représentait toute la famille. Le 31 décembre, j'ai donc retiré ce filtre et fait une validation *leave-one-family-out* : à chaque pli, une famille entière est laissée de côté et la formule est recherchée sur les trois autres.

Cette reprise donne une MAE de **6,24 K sur les quatre maxima de famille**, contre **33,68 K** pour la référence simple calculée sur les mêmes maxima. Ce résultat est plus adapté à la question de la généralisation entre familles, mais il repose toujours sur quatre maxima ; il ne constitue ni une validation sur 263 observations indépendantes, ni un test expérimental sur une cinquième famille.

Je garde donc les chiffres du 17 et du 31 décembre dans le dépôt, avec leur protocole respectif. Ils racontent les deux étapes du travail et ne doivent pas être confondus.
