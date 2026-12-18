# Sillage de von Kármán avec MPI et OpenMP

[**Rapport scientifique (PDF)**](rapport/fiche.pdf) · [Code du solveur](src/) · [Données et mesures](resultats/) · [Compilation et tests](#reproduire-sur-linux) · [Sujet CHP203-TOP](https://dssgabriel.github.io/CHP203-TOP/project/)

Un fluide traverse un canal et contourne un cylindre. En aval, la zone de faible vitesse oscille de part et d’autre de l’axe du cylindre. **À grille fixée, quelle accélération obtient-on sur huit cœurs tout en reproduisant le sillage de référence ?**

Le solveur C++17 utilise la méthode de Boltzmann sur réseau (LBM). Chaque cellule porte neuf populations réparties selon les directions du modèle D2Q9. MPI partage le canal entre processus et OpenMP répartit les lignes de chaque sous-domaine entre threads.

![Norme de la vitesse au pas 20 000. Le sillage ondule en aval du cylindre blanc.](rapport/karman.png)

*Norme de la vitesse au pas 20 000 sur une grille de 800 × 160 cellules, à Re = 96. Le disque blanc représente le cylindre. Calcul avec quatre rangs MPI et deux threads par rang.* [Évolution et échelle des couleurs](rapport/sillage.png) · [Deux sondes dans le sillage](rapport/sondes.svg)

## Résultats sur AMD Ryzen 7 7735HS

**Validation sur 20 000 pas.** Les trois configurations passent les **401 contrôles du cours**. Les champs exportés sont identiques entre configurations après remise en ordre des sous-domaines. Par rapport à la référence, l’écart absolu maximal vaut 0 en densité et 1,49 × 10⁻⁸ en norme de vitesse, en unités du réseau. Sur l’ASUS, on a effectué un calcul complet en 1 × 4, un en 4 × 2 et un en 8 × 1 (rangs MPI × threads par rang). [Écarts et empreintes des champs](resultats/validation.csv)

**Performance sur 1 000 pas.** Sur la même grille, passer d’un à huit rangs MPI avec un thread par rang donne une **accélération médiane de ×6,478**, entre ×6,168 et ×6,523 sur cinq paires de calculs. Le débit est exprimé en millions de mises à jour de cellules par seconde (MLUPS).

| Rangs MPI × threads par rang | Temps médian (s) | Débit médian (MLUPS) | Minimum–maximum (MLUPS) | Accélération médiane |
|---|---:|---:|---:|---:|
| 1 × 1 | 8,136 | 15,733 | 15,719–15,766 | ×1 |
| 1 × 8 | 1,456 | 87,887 | 83,818–89,916 | ×5,589 |
| 4 × 2 | 1,285 | 99,617 | 91,912–104,085 | ×6,335 |
| 8 × 1 | 1,255 | 101,959 | 96,951–102,850 | ×6,478 |

Chaque ligne correspond à cinq essais du même solveur corrigé, sans écriture périodique dans la boucle chronométrée. Chaque accélération compare deux durées du même bloc.

Le 8 × 1 devance le 4 × 2 dans trois blocs sur cinq. Son avantage médian est de 2,02 %, avec des écarts allant de −4,06 % à +10,93 %. [Écarts par bloc](rapport/blocs.svg) · [Les 25 essais, version historique comprise](resultats/essais.csv) · [Protocole et dispersion](resultats/README.md#comparaison-à-travail-fixé)

## Pourquoi comparer chaque cellule ?

Au pas 50, l’ancien solveur et la référence affichent la même somme de contrôle. Pourtant, à un rang et un thread, 5 614 cellules près de l’entrée dépassent déjà le seuil d’écart absolu de 2⁻²³ choisi pour cette étude. La somme imprimée ne signale la première différence qu’au pas 150.

![Nombre de cellules hors tolérance par colonne au pas 50 et évolution sur les 1 000 premiers pas avant et après correction.](rapport/diagnostic.svg)

L’ancienne boucle de propagation omettait les populations venant des cellules fantômes. Sur le cas court à un rang, remplacer cette fonction suffit à retrouver les 21 sorties du solveur corrigé. Les deux essais par version donnent le même résultat. [Contrôle isolé de la propagation](resultats/README.md#contrôle-de-la-propagation-du-18-décembre)

La comparaison au cours porte sur la densité et la norme de la vitesse exportées en simple précision. La validation indépendante des conditions physiques de paroi et de sortie reste ouverte.

## Reproduire sur Linux

Il faut Git, CMake 3.25 ou plus récent, un compilateur C++17 avec OpenMP, Open MPI et Python 3.10 ou plus récent avec `venv`. Les tests rapides et le premier calcul fonctionnent hors ligne une fois les dépendances installées.

### Compiler et lancer les tests

```bash
git clone https://github.com/Masten-repo/solveur-lbm-optimisation-mpi.git
cd solveur-lbm-optimisation-mpi
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install numpy psutil rich tqdm
cmake -S . -B build -DPython3_EXECUTABLE="$(command -v python3)"
cmake --build build -j4
ctest --test-dir build --output-on-failure
```

Les [deux tests](tests/) vérifient le transport dans les neuf directions, les interfaces entre rangs, les sorties et le calcul du débit.

### Simuler les 1 000 premiers pas

Le [cas court](config.txt) s’exécute sur un cœur. Chaque lancement écrit dans un nouveau dossier sous `build/`.

```bash
dossier=$(mktemp -d "$PWD/build/karman-XXXXXXXX")
(
  cd "$dossier" || exit 1
  OMP_NUM_THREADS=1 mpirun -np 1 ../../build/top.lbm-exe ../../config.txt
)
./build/top.display --info "$dossier/results.raw" 0
```

La dernière commande doit afficher la taille de la grille et le nombre d’images, état initial compris.

```text
width  = 800
height = 160
frames = 21
```

### Comparer les 401 images au calcul du cours

Sur une machine à huit cœurs physiques, les commandes suivantes vérifient la référence, puis exécutent les trois configurations avec [config-reference.txt](config-reference.txt). Le premier téléchargement représente environ 411 Mo. Le [guide des scripts](script/) explique aussi comment tester un seul placement et interpréter les écarts.

```bash
python3 script/reference.py
python3 script/valider_mpi.py
```

## Explorer le dépôt

| Objectif | Fichiers utiles |
|---|---|
| Suivre un pas de temps, de la collision aux échanges MPI | [Architecture du solveur](src/README.md) et [boucle principale](src/bin/main.cpp) |
| Lire le rapport et redessiner les figures | [Guide du rapport](rapport/README.md), [source Typst](rapport/fiche.typ) et [script de tracé](rapport/schema.py) |
| Recalculer les accélérations à partir des durées brutes | [Mesures CPU](resultats/README.md#reproduction) et [script de calcul](script/bilan.py) |
| Comprendre les corrections apportées au projet de M1 | [Historique et contrôles](PROJET.md) |

## Origine du projet

Masten OUNNAS et Prince-Marcel MASSAMBA ont réalisé le projet initial en M1 CHPS à l’UVSQ, Université Paris-Saclay. Masten OUNNAS a repris le solveur en décembre 2026. Le [rapport du binôme](RAPPORT_TOP.pdf) est conservé pour l’historique. Ses facteurs ×18 et ×960 ont été retirés des conclusions après correction de la propagation et du décompte du travail global.
