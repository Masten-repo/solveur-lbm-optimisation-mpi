# Tests du solveur MPI et OpenMP

Après la [compilation](../README.md#reproduire-sur-linux), exécuter les deux tests depuis la racine du dépôt. Ils utilisent de petites grilles et fonctionnent sans le fichier de référence TOP-26.

```bash
ctest --test-dir build --output-on-failure
```

| Test CTest | Ce qu’il vérifie | Résultat attendu |
|---|---|---|
| [`halos-d2q9`](test_halos.cpp) | Une grille de 12 × 10 cellules répartie en quatre tuiles. Chaque population porte un identifiant unique pour retrouver sa provenance après l’échange et la propagation. | Zéro erreur sur 1 080 valeurs, coins compris. |
| [`lbm-mpi`](test_mpi.py) | Treize images par calcul sur des grilles de largeur 48, découpées en x, en y ou sur les deux axes. La référence est le calcul à un rang et un thread sur la même grille. | Égalité exacte des deux champs exportés et décompte correct des mises à jour. |

Le second test vérifie aussi le mode sans écriture et le rejet d’un découpage impossible. Des fichiers synthétiques permettent de détecter les séries incomplètes, les valeurs non finies et une modification locale qui conserve la somme globale.

Pour examiner un seul test, utiliser par exemple `ctest --test-dir build -R halos-d2q9 -V`. Si seul `halos-d2q9` apparaît dans `ctest --test-dir build -N`, vérifier que CMake a trouvé l’interpréteur Python indiqué lors de la configuration.

Ces tests comparent les variantes du même solveur. La [validation sur 20 000 pas](../script/README.md) compare séparément le résultat au calcul fourni par le cours.
