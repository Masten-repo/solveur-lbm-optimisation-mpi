# Vérifier le solveur et reproduire les mesures

[Compilation sous Linux](../README.md#reproduire-sur-linux) · [Tests hors ligne](../tests/) · [Données de décembre](../resultats/)

Exécuter les commandes depuis la racine du dépôt. La notation **4 × 2** signifie quatre rangs MPI et deux threads OpenMP par rang.

## Choisir une commande

| Objectif | Commande | Données produites ou lues |
|---|---|---|
| Recalculer les débits sans simulation | [`python3 script/bilan.py resultats/essais.csv`](bilan.py) | Lit les 25 essais avec la bibliothèque standard de Python et affiche les médianes et les extrêmes. |
| Récupérer la référence du cours | [`python3 script/reference.py`](reference.py) | Vérifie ou télécharge `ref_results.raw` à la racine. |
| Comparer un calcul complet à la référence | [`python3 script/verifier.py chemin/results.raw`](verifier.py) | Compare les deux champs en coordonnées globales. L’option `--csv` enregistre les écarts par image. |
| Vérifier les trois placements du rapport | [`python3 script/valider_mpi.py`](valider_mpi.py) | Crée un répertoire `build/validation-…/` avec les journaux, les écarts et les empreintes. |
| Isoler le défaut historique de propagation | [`python3 script/controle_propagation.py`](controle_propagation.py) | Recompile trois variantes à partir des révisions `c3af033` et `e0d2bab` et compare les 21 premières images. |
| Refaire les cinq blocs sur l’ASUS | [`python3 script/mesurer.py`](mesurer.py) | Vérifie l’alimentation secteur et le profil de performance de la machine, puis enregistre les durées dans `build/mesures-…/`. |

Les deux dernières commandes demandent la référence et un historique Git qui contient les révisions étudiées. La campagne utilise aussi la révision `aefd439` pour la version AoS. Le [bilan des essais](../resultats/README.md) détaille les comparaisons. Les scripts shell du projet initial sont conservés pour l’historique.

## Retrouver la référence TOP-26

```bash
python3 script/reference.py
```

L’[exemple du sujet](https://dssgabriel.github.io/CHP203-TOP/project/#configuration-file) illustre la syntaxe. Les paramètres du calcul proviennent du [fichier enseignant](https://github.com/dssgabriel/TOP-26/blob/14e72da37c895e63148754b36c3c5e7f7dcc0072/project/config.txt) associé au [binaire de référence](https://github.com/dssgabriel/TOP-26/blob/14e72da37c895e63148754b36c3c5e7f7dcc0072/project/ref_results.raw). Le script vérifie les 410 624 016 octets et l’empreinte SHA-256 du fichier. Il accepte de remplacer le pointeur Git LFS attendu et préserve tout autre fichier divergent.

```text
1699edbaf1963351d485751094f6dd5891023fa2110b9435352336f187af8221
```

| Configuration | Pas | Intervalle | Images, état initial inclus |
|---|---:|---:|---:|
| [config.txt](../config.txt) | 1 000 | 50 | 21 |
| [config-reference.txt](../config-reference.txt) | 20 000 | 50 | 401 |

Les deux cas utilisent une grille de 800 × 160 cellules, un cylindre centré en (100, 80) de rayon 12, un nombre de Reynolds de 96 et une vitesse maximale d’entrée de 0,16. La comparaison complète exige les 401 images.

## Valider un calcul de 20 000 pas

Cet exemple utilise Open MPI sur huit cœurs physiques. Le solveur écrit dans un nouveau dossier pour conserver les résultats précédents.

```bash
dossier=$(mktemp -d "$PWD/build/calcul-XXXXXXXX")
(
  cd "$dossier" || exit 1
  OMP_NUM_THREADS=2 OMP_DYNAMIC=false OMP_PLACES=cores OMP_PROC_BIND=close \
    mpirun -np 4 --map-by slot:PE=2 --bind-to core ../../build/top.lbm-exe ../../config-reference.txt
)
PYTHONPATH=src python3 -m lbm_viz --check ref_results.raw "$dossier/results.raw" --display-bin-path ./build/top.display -j 4
python3 script/verifier.py "$dossier/results.raw" --csv "$dossier/comparaison.csv"
```

Le premier contrôle affiche `ok` si les sommes imprimées coïncident à chaque image. Le second contrôle rejette les séries incomplètes et les valeurs non finies. Il exige un écart absolu inférieur ou égal à 2⁻²³ pour chaque densité et chaque norme de vitesse. Ce seuil, choisi pour la reprise, correspond à l’écart entre 1 et le nombre FP32 suivant. Vérifier la colonne `cellules_hors_tolerance` du CSV pour repérer les images en défaut.

## Comparer les trois placements

Après compilation et récupération de la référence, lancer `python3 script/valider_mpi.py` pour exécuter successivement les configurations 4 × 2, 8 × 1 et 1 × 4. Le fichier `equivalence.txt` contient les empreintes des champs remis en ordre global. Elles doivent être identiques entre placements. Par défaut, le script conserve le premier fichier brut et écarte les copies équivalentes. Utiliser `--garder-tout` pour garder les trois fichiers.
