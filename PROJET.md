# Point de reprise LBM · 18 décembre 2026

Le projet reste centré sur le sillage de von Kármán du [cours CHP203-TOP](https://dssgabriel.github.io/CHP203-TOP/project/). La version corrigée de ce [dépôt](https://github.com/Masten-repo/solveur-lbm-optimisation-mpi) intègre le travail de la branche locale `reprise/validation-mpi`. La [révision d’origine](https://github.com/Masten-repo/solveur-lbm-optimisation-mpi/tree/c3af033b393110c02ff14cf3d6b45f3b64d5fcb6) reste accessible dans l’historique.

## État de la reprise

- Le [cas TOP-26](config-reference.txt) passe les 401 contrôles du cours pour chacun des trois calculs complets. Les tests de transport couvrent les coins et les neuf directions. Les débits corrigés utilisent le travail global et la durée du rang le plus lent. Le [bilan des essais](resultats/README.md) distingue les deux références de performance.
- Le [rapport Typst de décembre](rapport/fiche.pdf) et le [README](README.md) présentent les résultats corrigés. Le [guide du rapport](rapport/README.md) relie les six figures à leurs données. Le [PDF d’avril](RAPPORT_TOP.pdf) reste un document historique du binôme. Les facteurs ×18 et ×960 de sa conclusion sont obsolètes.
- Le clonage de la branche `main` ne dépend plus de la récupération de `ref_results.raw` par Git LFS. Le fichier du cours reste sur l’ASUS. Le script `script/reference.py` permet de le récupérer et de le vérifier ailleurs. Les tests rapides et la génération des figures fonctionnent hors ligne avec les dépendances installées.

## Relecture du 18 décembre

Sur l’ASUS Ryzen 7 7735HS, le [contrôle isolé de la propagation](resultats/README.md#contrôle-de-la-propagation-du-18-décembre) reprend le cas du cours sur 800 × 160 cellules à un rang et un thread. Les deux essais de chaque version sur 1 000 pas donnent des fichiers identiques entre répétitions. Remplacer la seule propagation dans `c3af033` suffit à reproduire les 21 sorties du solveur corrigé. Les [sommes et écarts](resultats/propagation.csv) expliquent pourquoi la somme imprimée coïncide au pas 50 quand 5 614 cellules ont déjà dépassé le seuil. [Journaux des deux essais](resultats/propagation.zip)

Le résumé commence en haut de sa page dédiée, page 2 après le sommaire. Les pages 5 et 6 du rapport distinguent ce contrôle à un rang du test D2Q9 réparti entre quatre rangs. Le schéma suit la direction 7 du rang 3 au rang 0 par le rang 2. Les pages 7 et 8 reprennent les durées du bloc 3 des [25 essais du 17 décembre](resultats/essais.csv) pour retrouver le débit et l’accélération médiane. Aucune nouvelle mesure de performance le 18 décembre. Les sources du solveur et le rapport du binôme sont inchangés.

## Reproduire les résultats

Suivre les [instructions de compilation et de validation](README.md#reproduire-sur-linux) à partir de `main`. Pour retrouver les conclusions du rapport, comparer les [sommes au pas 50](resultats/propagation.csv) en page 5 et recalculer l’accélération du [bloc 3](resultats/essais.csv) en page 8. Conserver le cas et les paramètres du cours pour toute comparaison ultérieure.
