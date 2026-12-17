# Reprise LBM · 17 décembre 2026

Le travail local se trouve dans `~/solveur-lbm-optimisation-mpi`, branche `reprise/validation-mpi` issue de `c3af033`. Le clone du binôme `~/TOP-26-M1-CHPS` conserve des modifications locales antérieures. Le rapport historique reste disponible. Aucune publication GitHub effectuée lors de cette reprise.

**Étape terminée.** Le [cas TOP-26](config-reference.txt) passe le contrôle des 401 sorties du professeur et la comparaison des champs sur trois configurations. Les tests de transport couvrent les coins et les neuf directions. Les débits corrigés utilisent le travail global et la durée du rang le plus lent. Lire les [preuves et limites](resultats/README.md) et le [protocole](README.md) avant de poursuivre. Ne pas reprendre le ×18 de l’ancien rapport.

**Prochaine question scientifique.** La référence numérique du cours est reproduite. Pour étudier la fidélité physique, caractériser dans un cas séparé le profil de Poiseuille sans obstacle, les flux d’entrée et de sortie et le rebond aux parois. Conserver le mode compatible avec le fichier du professeur. Pour une nouvelle optimisation, profiler la collision et les échanges à 8 × 1 et 4 × 2, puis modifier un seul facteur à la fois. Toute variante doit d’abord repasser les tests numériques. Les résultats actuels ne permettent pas d’attribuer l’écart de débit à la DRAM ou au placement NUMA.
