# Sillage de von Kármán par la méthode de Boltzmann sur réseau

Projet de M1 CHPS en binôme, UVSQ – Université Paris-Saclay. Reprise locale du solveur C++ D2Q9 du [projet CHP203-TOP](https://dssgabriel.github.io/CHP203-TOP/project/). Le travail porte sur la conservation des résultats du code de départ lors d’une optimisation hybride MPI et OpenMP.

**Les 401 sorties du cas de référence passent le contrôle du cours** sur l’ASUS Ryzen 7 7735HS, pour 1 rang × 4 threads, 4 × 2 et 8 × 1. La densité et la norme de la vitesse exportées en FP32 sont identiques entre ces trois configurations après remise en ordre des sous-domaines. Par rapport au fichier du cours, l’écart absolu maximal est nul pour la densité et de 1,49 × 10⁻⁸ pour la norme de la vitesse, en unités du réseau. Un calcul complet par configuration, sans estimation de dispersion temporelle. [Données et journaux](resultats/) · [Point de reprise](PROJET.md)

## Reproduire sur Linux

Il faut CMake 3.25 ou plus récent, un compilateur C++17 avec OpenMP, MPI et Python 3.10 ou plus récent. Les commandes ci-dessous utilisent Open MPI et Python avec NumPy, psutil, tqdm et rich. Sur l’ASUS, les quatre modules sont disponibles avec `/usr/bin/python3`. Dans un nouvel environnement Python, ils peuvent être installés avec `python3 -m pip install numpy psutil rich tqdm`.

Pour cloner une révision contenant ces outils sans dépendre de l’hébergement Git LFS du fork, préfixer la commande de clonage par `GIT_LFS_SKIP_SMUDGE=1`. Le téléchargement explicite ci-dessous contacte le dépôt du cours. Les tests rapides fonctionnent hors ligne.

```bash
cmake -S . -B build -DPython3_EXECUTABLE="$(command -v python3)"
cmake --build build -j4
ctest --test-dir build --output-on-failure
```

Le test [tests/test_mpi.py](tests/test_mpi.py) compare les champs sur des découpages horizontaux, verticaux et en quatre tuiles. Il couvre aussi les dimensions incompatibles, les sorties manquantes ou tronquées, les valeurs non finies, un écart invisible au checksum global, le mode sans sortie et le calcul des MLUPS.

### Retrouver la référence du professeur

```bash
python3 script/reference.py
```

Cette commande vérifie `ref_results.raw` à la racine. Si le fichier est absent ou contient le pointeur LFS attendu, elle récupère le [binaire du cours](https://github.com/dssgabriel/TOP-26/blob/14e72da37c895e63148754b36c3c5e7f7dcc0072/project/ref_results.raw), puis vérifie sa taille de 410 624 016 octets et son empreinte SHA-256 avant de le mettre en place. Elle refuse de remplacer un autre fichier. Voici son empreinte de référence.

```text
1699edbaf1963351d485751094f6dd5891023fa2110b9435352336f187af8221
```

L’[exemple du site](https://dssgabriel.github.io/CHP203-TOP/project/#configuration-file) illustre la syntaxe. Le [fichier du dépôt enseignant](https://github.com/dssgabriel/TOP-26/blob/14e72da37c895e63148754b36c3c5e7f7dcc0072/project/config.txt) fixe les paramètres du calcul vérifié. Les deux configurations locales utilisent une grille de 800 × 160, un obstacle centré en (100, 80) de rayon 12, Re = 96 et une vitesse maximale d’entrée de 0,16.

| Fichier | Pas | Intervalle | Sorties avec l’état initial | Usage |
|---|---:|---:|---:|---|
| [config-reference.txt](config-reference.txt) | 20 000 | 50 | 401 | Comparaison complète au cours |
| [config.txt](config.txt) | 1 000 | 50 | 21 | Contrôle court sur les 21 premières images |

### Vérifier les 20 000 pas

Exemple sur huit cœurs physiques. L’exécution crée un répertoire neuf sous `build/`.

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

Pour rejouer les trois configurations avec les mêmes contrôles et les journaux, lancer `python3 script/valider_mpi.py`. Le script conserve le premier fichier brut et vérifie l’égalité des empreintes des champs en ordre global avant d’écarter les copies équivalentes. Utiliser `--garder-tout` pour garder les trois fichiers.

Le checksum du cours additionne les valeurs des deux champs et imprime une somme arrondie. Des différences locales peuvent se compenser. Le contrôle complémentaire exige également le bon nombre d’images, des valeurs finies et un écart absolu inférieur ou égal à 2⁻²³ par valeur, la précision relative du format FP32 à l’échelle de l’unité. C’est un seuil local de régression choisi durant la reprise. Le test entre variantes MPI sur petites grilles exige une égalité exacte.

## Du pas D2Q9 au découpage MPI

Chaque cellule porte neuf populations. Les champs sont stockés dans neuf plans contigus (SoA). La [collision](src/lbm/physics.cpp) utilise la densité, la vitesse et la relaxation du modèle de départ. Après collision, les [échanges MPI](src/lbm/communications.cpp) transmettent les colonnes intérieures puis les lignes complètes, incluant les coins déjà mis à jour. Les voisins absents sont représentés par `MPI_PROC_NULL`. Chaque cellule intérieure lit ensuite les neuf populations aux positions amont, y compris dans les halos.

Le solveur choisit le nombre de bandes en y par le PGCD entre la hauteur et le nombre de rangs. Les facteurs restants divisent la largeur. Un découpage impossible en tuiles égales est refusé. L’initialisation utilise les coordonnées globales pour éviter de recréer une entrée à chaque coupe en x.

**Portée physique.** La référence commence avec un fluide au repos sauf à l’entrée. La routine des cellules particulières parcourt l’intérieur et applique le rebond sur l’obstacle. Les bords physiques de la grille après collision gardent leurs valeurs initialisées. Cela reproduit le code fourni. Les conditions de paroi et de sortie décrites dans le sujet restent à contrôler indépendamment, de même que les neuf populations en double précision. Un accord des deux grandeurs exportées ne démontre pas à lui seul ces propriétés.

## Débit sur CPU

La boucle de [main.cpp](src/bin/main.cpp) utilise le temps maximal des rangs. Le débit en millions de mises à jour de cellules par seconde vaut `largeur × hauteur × pas / (10⁶ × temps_max)`. Les dimensions sont globales. La simulation ne multiplie donc plus le travail par le nombre de rangs. Les sorties périodiques et leur vidage sont inclus quand ils ont lieu dans la fenêtre. Omettre `output_filename` désactive les écritures.

Voir [le bilan des essais sur l’ASUS](resultats/README.md) pour le protocole et les résultats. Le [rapport initial du binôme](RAPPORT_TOP.pdf) est conservé comme document historique. Le facteur ×18 qui y figure dépend d’un compteur de travail incorrect et de versions ayant échoué au contrôle numérique. Il est retiré des conclusions de cette reprise.
