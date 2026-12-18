# Architecture du solveur D2Q9

[Retour au projet](../README.md) · [Équations et schémas dans le rapport](../rapport/fiche.pdf) · [Interfaces C++](../include/lbm/)

Le point d’entrée est [bin/main.cpp](bin/main.cpp). Le programme répartit le canal en sous-domaines MPI, appelés tuiles. Chaque rang possède deux tableaux de populations, `mesh` pour l’état courant et `temp` pour les valeurs après collision. Une couronne de cellules fantômes, le halo, donne accès aux valeurs situées juste au-delà de la tuile.

## Préparer le canal

1. [config.cpp](lbm/config.cpp) lit la configuration et calcule la viscosité et le coefficient de relaxation à partir du diamètre du cylindre, de la vitesse maximale et du nombre de Reynolds.
2. [communications.cpp](lbm/communications.cpp) détermine les dimensions et l’origine de chaque tuile. Sur 800 × 160 cellules avec huit rangs MPI, chaque rang possède 800 × 20 cellules intérieures.
3. [structures.cpp](lbm/structures.cpp) alloue neuf plans de populations par tableau. Dans [structures.hpp](../include/lbm/structures.hpp), `Mesh_get_cell` donne accès aux cellules contiguës en x pour une direction donnée.
4. [initialization.cpp](lbm/initialization.cpp) place le cylindre et l’entrée en coordonnées globales. La référence du cours démarre avec un fluide au repos, sauf à l’entrée.

## Suivre une population pendant un pas

| Étape dans la boucle de temps | Lecture et écriture |
|---|---|
| [`special_cells`](lbm/physics.cpp) | Sur le cylindre, les populations opposées sont permutées dans `mesh`. |
| [`collision`](lbm/physics.cpp) | Chaque cellule calcule la densité, la vitesse et les neuf populations après collision dans `temp`. OpenMP répartit les lignes. |
| [`lbm_comm_halo_exchange`](lbm/communications.cpp) | Les rangs échangent les colonnes de `temp`, puis les lignes complètes. Les extrémités de ces lignes transmettent aussi les valeurs des coins. |
| [`propagation`](lbm/physics.cpp) | Pour chaque destination intérieure, le solveur lit dans `temp` la population à sa position amont et écrit la nouvelle valeur dans `mesh`. |

![Directions D2Q9 et chemin de la population de direction 7 entre les rangs 3, 2 et 0.](../rapport/halos.svg)

Dans le [test des halos](../tests/test_halos.cpp), la population de direction 7 quitte la cellule (7, 6) du rang 3. Le rang 2 reçoit la colonne qui la contient, puis l’inclut dans la ligne envoyée au rang 0. La destination (6, 5) la lit dans le coin de son halo. Cette coupe en quatre tuiles exerce une communication diagonale que le découpage en bandes du canal complet ne sollicite pas.

## Lire les sorties et le temps mesuré

Les populations sont calculées en double précision. À chaque sortie, [`save_frame_all_domain`](lbm/communications.cpp) regroupe deux champs en simple précision sur le rang 0, la norme de la vitesse et la densité. Le [lecteur Python](../script/verifier.py) remet les bandes en ordre global avant de comparer les valeurs cellule par cellule. [`top.display`](bin/display.cpp) calcule aussi la somme globale utilisée par le [vérificateur du cours](lbm_viz/generator.py).

Dans [main.cpp](bin/main.cpp), une réduction `MPI_MAX` retient la durée du rang le plus lent. Le nombre de mises à jour est égal à la largeur globale multipliée par la hauteur globale et le nombre de pas. Les écritures périodiques contribuent au temps mesuré lorsqu’elles ont lieu dans la boucle. Le [protocole de mesure](../resultats/README.md#comparaison-à-travail-fixé) précise comment les essais de débit isolent la boucle de calcul.
