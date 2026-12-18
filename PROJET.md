# Du projet de M1 à la validation du solveur LBM

[Rapport de décembre](rapport/fiche.pdf) · [Données et mesures](resultats/) · [Compilation et tests](README.md#reproduire-sur-linux)

Masten OUNNAS et Prince-Marcel MASSAMBA ont réalisé le projet [CHP203-TOP](https://dssgabriel.github.io/CHP203-TOP/project/) en M1 CHPS à l’UVSQ, Université Paris-Saclay. En décembre 2026, Masten OUNNAS a repris le même cas de von Kármán pour vérifier la solution numérique et mesurer le débit du solveur corrigé sur CPU.

## Quelle version consulter ?

| Document ou fichier | Rôle |
|---|---|
| [Rapport scientifique de décembre](rapport/fiche.pdf) | Modèle D2Q9, corrections, comparaison au cours et mesures MPI/OpenMP sur le Ryzen 7 7735HS. |
| [Guide du rapport](rapport/README.md) | Source Typst, bibliographie et données de chaque figure. |
| [Rapport du binôme d’avril](RAPPORT_TOP.pdf) | Étapes du projet initial. Les facteurs ×18 et ×960 de sa conclusion sont obsolètes. |
| [Ancienne version du solveur](https://github.com/Masten-repo/solveur-lbm-optimisation-mpi/tree/c3af033b393110c02ff14cf3d6b45f3b64d5fcb6) | Révision `c3af033` utilisée pour reproduire le défaut de propagation. |
| [Archives LaTeX](report/) et [anciens outils de profilage](profiling/) | Fichiers de travail du projet initial. Le journal [res.txt](res.txt) conserve des échecs de checksum antérieurs à la correction. |

## Pourquoi les conclusions ont changé

### La propagation omettait les populations des cellules fantômes

Au pas 50, le programme du cours et l’ancien solveur affichent le même checksum alors que 5 614 cellules dépassent le seuil de comparaison. Le défaut apparaît sur un seul rang, près de l’entrée du canal.

Le 18 décembre, sur l’ASUS Ryzen 7 7735HS, le [contrôle isolé de la propagation](resultats/README.md#contrôle-de-la-propagation-du-18-décembre) a comparé trois versions sur 800 × 160 cellules pendant 1 000 pas, à un rang et un thread. Remplacer la seule fonction `propagation` de `c3af033` suffit à reproduire les 21 sorties du solveur corrigé. Les deux exécutions par version donnent des fichiers identiques entre répétitions. [Écarts par image](resultats/propagation.csv) · [Journaux des deux essais](resultats/propagation.zip)

Les pages 5 et 6 du rapport distinguent ce contrôle du test de communication entre quatre tuiles. Ce dernier suit notamment une population de direction 7 qui passe du rang 3 au rang 0 par le rang 2. Le [contrôle complet de 20 000 pas](resultats/validation.csv) compare ensuite les deux champs exportés sur les 401 images du cours.

### Le compteur multipliait le travail global par le nombre de rangs

Un pas met à jour 128 000 cellules sur l’ensemble de la grille. L’ancienne formule comptait huit fois ce travail pour huit rangs MPI. Le facteur ×960 incluait de plus le délai artificiel du code de départ. Le rapport de décembre recalcule le débit à partir du nombre global de mises à jour et de la durée du rang le plus lent.

Les pages 7 et 8 prennent l’exemple du bloc 3 des [25 essais du 17 décembre](resultats/essais.csv). Sur cinq paires de calculs de 1 000 pas, passer d’un à huit rangs avec un thread par rang accélère le même solveur de ×6,478 en médiane (×6,168 à ×6,523). Le [protocole](resultats/README.md#comparaison-à-travail-fixé) précise ce que chaque comparaison permet de conclure.

## Repères pour reproduire l’étude

La branche `main` contient le solveur corrigé, les tests et les extraits nécessaires pour redessiner les six figures. Le clonage et les tests rapides sont indépendants de Git LFS. Le fichier volumineux du cours est récupéré à la demande par [reference.py](script/reference.py). Les données brutes et les contrôles du 18 décembre sont répertoriés dans le [bilan des expériences](resultats/README.md).
