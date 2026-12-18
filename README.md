# Sillage de von Kármán par la méthode de Boltzmann sur réseau

**[Rapport de la reprise (PDF)](rapport/fiche.pdf)** · [Source Typst et figures](rapport/) · [Données et journaux](resultats/) · [Sujet CHP203-TOP](https://dssgabriel.github.io/CHP203-TOP/project/)

Ce solveur C++17 simule un fluide qui contourne un cylindre dans un canal. Il utilise un réseau D2Q9, MPI pour répartir le domaine et OpenMP pour traiter les lignes de chaque sous-domaine. La question du projet est de savoir combien de temps on gagne sur CPU en conservant les résultats du calcul fourni en cours.

![Norme de la vitesse au pas 20 000, avec une alternance de zones rapides et lentes derrière le cylindre.](rapport/karman.png)

*Calcul sur 800 × 160 cellules à Re = 96, au pas 20 000, avec quatre rangs MPI et deux threads par rang. Le blanc représente le cylindre. [Évolution du champ et échelle des couleurs](rapport/sillage.png) · [Deux sondes de vitesse dans le sillage](rapport/sondes.svg)*

## Résultats de la reprise

Sur l’ASUS Ryzen 7 7735HS, **les 401 sorties passent le checksum du cours** pour chacun des trois calculs complets, en 1 × 4, 4 × 2 et 8 × 1. La notation indique le nombre de rangs MPI puis le nombre de threads OpenMP par rang.

- **Accord avec le cours.** Sur 20 000 pas, l’écart absolu maximal vaut 0 en densité et 1,49 × 10⁻⁸ en norme de vitesse, en unités du réseau. Les champs FP32 réordonnés sont identiques bit à bit entre configurations. Un calcul complet par configuration. [Écarts et empreintes](resultats/validation.csv)
- **Gain du parallélisme.** À taille fixée, le solveur corrigé passe de 15,733 à 101,959 millions de mises à jour de cellules par seconde (MLUPS) entre 1 × 1 et 8 × 1. L’accélération médiane calculée par paire est de **×6,478**, entre ×6,168 et ×6,523 sur cinq blocs. [Les 25 essais](resultats/essais.csv)

| Version | MPI × threads | Médiane (MLUPS) | Minimum–maximum | Accélération médiane face à SoA 1 × 1 |
|---|---:|---:|---:|---:|
| AoS historique sans délai | 1 × 1 | 11,595 | 11,299–11,710 | — |
| SoA corrigée | 1 × 1 | 15,733 | 15,719–15,766 | 1 |
| SoA corrigée | 1 × 8 | 87,887 | 83,818–89,916 | ×5,589 |
| SoA corrigée | 4 × 2 | 99,617 | 91,912–104,085 | ×6,335 |
| SoA corrigée | 8 × 1 | 101,959 | 96,951–102,850 | ×6,478 |

Chaque ligne résume cinq calculs de 1 000 pas sur la même grille, sans sortie périodique dans la boucle chronométrée. Chaque configuration a d’abord passé un contrôle sur les 21 premières images du cours. Le temps retenu est celui du rang le plus lent.

Dans le bloc 3, la SoA prend 8,132742197 s sur un cœur et 1,255401022 s avec huit rangs MPI. Le quotient donne ×6,478, la médiane des cinq accélérations.

![Écart de débit du 8 × 1 face au 4 × 2. Les huit rangs gagnent les blocs 2, 3 et 5.](rapport/blocs.svg)

Face au 4 × 2, le 8 × 1 l’emporte dans trois blocs sur cinq. L’écart relatif de débit va de −4,06 % à +10,93 %, avec une médiane de +2,02 %. Les deux configurations restent intéressantes sur cette machine. [Débits individuels](rapport/debit-ryzen.svg) · [Protocole et dispersion](resultats/README.md)

## Ce qui a changé

Le projet initial a été réalisé en M1 CHPS à l’UVSQ, Université Paris-Saclay, par Masten OUNNAS et Prince-Marcel MASSAMBA. Masten OUNNAS a repris le solveur en décembre 2026. Le [rapport du binôme](RAPPORT_TOP.pdf) reste disponible pour l’historique. **Les facteurs ×18 et ×960 de sa conclusion sont retirés.** La révision `c3af033` comptait plusieurs fois le travail global et échouait au contrôle numérique. Le ×960 incluait en plus un délai artificiel dans le calcul de départ.

![Dans la version initiale, les erreurs au pas 50 se concentrent près de l’entrée. Le contrôle par cellule détecte les écarts avant le checksum.](rapport/diagnostic.svg)

À un rang et un thread, le vérificateur affiche `1F7A9 - 128937` au pas 50 pour la référence et pour l’ancienne version. Pourtant, sur 5 614 cellules des 36 premières colonnes, l’écart absolu dépasse déjà 2⁻²³ en densité ou en norme de vitesse. Le checksum ne signale son premier échec qu’au pas 150. [Journaux de validation](resultats/validation.zip)

**D’où venait l’erreur à un rang ?** En remplaçant seulement la fonction `propagation` dans une copie de l’ancien code, on retrouve exactement les 21 sorties du solveur corrigé. Les deux exécutions de chaque version donnent le même résultat. Les [comparaisons par image](resultats/propagation.csv) et le [protocole du contrôle](resultats/README.md#contrôle-de-la-propagation-du-18-décembre) permettent de le vérifier.

- La [propagation](src/lbm/physics.cpp) lit les populations à leur position amont, y compris dans les cellules fantômes. L’[initialisation](src/lbm/initialization.cpp) place l’entrée dans le repère global.
- Les [échanges MPI](src/lbm/communications.cpp) transmettent les neuf plans de populations par colonnes, puis par lignes complètes pour acheminer aussi les coins. Le [test de propagation](tests/test_halos.cpp) vérifie les 1 080 provenances sur une grille de 12 × 10 découpée en quatre tuiles.
- Le [calcul du débit](src/bin/main.cpp) utilise `largeur × hauteur × pas / (10⁶ × temps_max)`. Un pas met à jour 128 000 cellules sur l’ensemble des rangs.

La validation porte sur les deux champs exportés par le code du cours. Celui-ci initialise le fluide au repos sauf à l’entrée. Il applique le rebond sur le cylindre et conserve les valeurs initialisées dans les cellules fantômes des bords physiques du tableau après collision. L’accord avec ce calcul laisse ouverte la validation physique indépendante des parois et de la sortie.

## Reproduire sur Linux

Il faut CMake 3.25 ou plus récent, un compilateur C++17 avec OpenMP, MPI et Python 3.10 ou plus récent. Les commandes ci-dessous utilisent Open MPI et Python avec NumPy, psutil, tqdm et rich. Sur l’ASUS, les quatre modules sont disponibles avec `/usr/bin/python3`. Dans un nouvel environnement Python, ils peuvent être installés avec `python3 -m pip install numpy psutil rich tqdm`.

La version corrigée se clone sans téléchargement Git LFS. Les tests rapides fonctionnent hors ligne. La comparaison avec TOP-26 demande le fichier de référence du cours, récupérable à la demande avec `script/reference.py`.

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

### Recalculer les résultats et les graphiques

Depuis la racine du dépôt, ces commandes relisent les données archivées. Elles ne demandent ni compilation C++ ni fichier de référence volumineux. Les graphiques nécessitent NumPy et Matplotlib.

```bash
python3 script/bilan.py resultats/essais.csv
python3 rapport/schema.py
```

Le [guide du rapport](rapport/README.md) décrit la compilation Typst et la provenance des figures. Pour refaire les mesures sur l’ASUS, suivre le [protocole des cinq blocs](resultats/README.md#reproduction).
