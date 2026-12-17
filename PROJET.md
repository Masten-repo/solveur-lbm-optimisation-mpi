# Point de reprise LBM · 17 décembre 2026

Le projet reste centré sur le sillage de von Kármán du [cours CHP203-TOP](https://dssgabriel.github.io/CHP203-TOP/project/). La branche locale `reprise/validation-mpi` du dépôt `solveur-lbm-optimisation-mpi` part de `c3af033`. Le clone de travail du binôme est distinct et conserve ses modifications antérieures.

## État de la reprise

- Le [cas TOP-26](config-reference.txt) passe les 401 contrôles du cours pour chacun des trois calculs complets. Les tests de transport couvrent les coins et les neuf directions. Les débits corrigés utilisent le travail global et la durée du rang le plus lent. Le [bilan des essais](resultats/README.md) distingue les deux références de performance.
- Le [rapport Typst de décembre](rapport/fiche.pdf) et le [README](README.md) présentent les résultats corrigés. Le [guide du rapport](rapport/README.md) relie les six figures à leurs données. Le [PDF d’avril](RAPPORT_TOP.pdf) reste un document historique du binôme. Le facteur ×18 y est obsolète.
- Le clonage de cette branche ne dépend plus de la récupération de `ref_results.raw` par Git LFS. Le fichier du cours reste sur l’ASUS. Le script `script/reference.py` permet de le récupérer et de le vérifier ailleurs. Les tests rapides et la génération des figures fonctionnent hors ligne avec les dépendances installées.

## Prochaine étape

Relire ensemble le PDF et le README. Aucune publication GitHub n’a été effectuée pendant cette reprise. Après accord de Masten, intégrer la branche corrigée au dépôt existant en préservant l’URL, l’historique et l’attribution du travail en binôme. Vérifier à ce moment l’état de la branche distante et le rendu des liens. Conserver le cas et les paramètres du cours pour toute comparaison ultérieure.
