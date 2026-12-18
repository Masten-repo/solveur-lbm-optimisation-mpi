# Validation et débit des 17 et 18 décembre 2026

[Rapport de décembre](../rapport/fiche.pdf) · [Données des figures](../rapport/README.md) · [Retour au projet](../README.md)

Sur l’ASUS Ryzen 7 7735HS, le placement à huit rangs MPI et un thread par rang obtient le meilleur débit médian. Il arrive en tête dans trois blocs sur cinq. Quatre rangs à deux threads remportent les deux autres blocs. Les mesures portent sur le cas de von Kármán à Re = 96.

## Retrouver les données du rapport

| Question | Données à consulter | Vérification possible |
|---|---|---|
| Le sillage oscille-t-il ? | [Cartes de vitesse](sillage.npz) et [sondes](sondes.csv) | Comparer les vitesses de part et d’autre du cylindre aux 401 instants enregistrés. |
| Où commence l’erreur de l’ancien solveur ? | [Cellules en défaut par colonne](entree.csv) et [écarts par image](propagation.csv) | Retrouver le premier écart local et le premier échec du checksum. |
| Qu’apporte le changement de propagation ? | [Deux contrôles à un rang](propagation.zip) | Comparer les empreintes des trois variantes et examiner `propagation.diff`. |
| Les découpages MPI conservent-ils les champs ? | [Empreintes et écarts maximaux](validation.csv) et [journaux de validation](validation.zip) | Comparer la colonne `sha256_champs_ordre_global` pour les trois placements. |
| Comment retrouver l’accélération de ×6,478 ? | [Les 25 essais](essais.csv) et [journaux de mesure](mesures.zip) | Associer les temps à un et huit rangs par numéro de bloc et calculer la médiane des cinq rapports. |

## Machine et protocole

ASUS sur secteur, profil performance, Ryzen 7 7735HS, 8 cœurs physiques et 16 processeurs logiques, Linux Mint 22.2, noyau 6.14.0-29-generic. GCC 13.3, C++17, `-O3 -march=native -fopenmp`, Open MPI 4.1.6. Population en double précision, densité et norme de la vitesse sauvegardées en simple précision. Les deux séries utilisent 800 × 160 cellules, Re = 96, rayon 12 et vitesse d’entrée maximale 0,16.

L’[archive de validation](validation.zip) contient les contrôles numériques, le journal CTest et les paramètres de compilation. L’[archive des mesures](mesures.zip) contient les commandes de lancement, les placements, les versions, les paramètres, les cinq contrôles préalables, les 25 journaux chronométrés et le fichier de résultats. Les fichiers bruts volumineux restent sur l’ASUS.

## Équivalence avec le code du cours

La révision locale `e438554` utilise le solveur de `e0d2bab`. La comparaison porte sur la [référence TOP-26](https://github.com/dssgabriel/TOP-26/tree/14e72da37c895e63148754b36c3c5e7f7dcc0072/project), dont l’empreinte est contrôlée par [reference.py](../script/reference.py). Les fichiers du vérificateur de la révision `aefd439` ont les mêmes empreintes Git que ceux du cours. Les contrôles ont été exécutés avec ce vérificateur d’origine puis avec le vérificateur local, qui rejette aussi les séries incomplètes.

- **Avant correction**, sur `c3af033`, à un rang et un thread, une exécution de 1 000 pas donne 18 échecs de checksum sur 21 images, avec les 21 premières images du cours comme référence. Le premier écart de champ dépasse la tolérance dès le pas 50. Le checksum ne détecte une différence qu’au pas 150. Voir `avant.csv` et `avant.log` dans l’archive.
- **Après correction**, un calcul de 20 000 pas pour chacun des trois placements, à raison d’une sortie tous les 50 pas, donne 401 contrôles réussis sur 401 par placement, état initial inclus. Les écarts absolus maximaux sur toutes les cellules et toutes les sorties valent 0 en densité et 1,49 × 10⁻⁸ en norme de vitesse. Aucun écart ne dépasse 2⁻²³. Ces valeurs sont des maxima sur les champs, sans répétition chronométrique. [Empreintes et écarts](validation.csv)
- **Entre placements**, les 401 paires de champs sont identiques bit à bit une fois remises en ordre global. L’en-tête et le découpage des fichiers dépendent du nombre de bandes en y. Le fichier `build/validation/4.2/results.raw` conserve les champs communs. La reconstruction des deux autres ordres a été vérifiée par SHA-256 avant de dédupliquer les sorties. Dans `validation.zip`, chaque sous-dossier porte le nom `rangs.threads` et contient les écarts par image, les journaux et l’empreinte brute.
- **Test D2Q9 indépendant** sur 12 × 10 cellules réparties en 2 × 2 tuiles avec deux threads par rang. Un motif déterministe permet de vérifier chaque provenance après un échange et une propagation. Les 1 080 valeurs sont correctes lors du contrôle. Ce test isole les transferts, y compris les diagonales. Il ne valide pas à lui seul la collision ou le modèle de paroi.

## Du défaut d’entrée au sillage corrigé

Sur l’ASUS, le [décompte par colonne](entree.csv) au pas 50 de l’ancien calcul 1 × 1 situe les 5 614 cellules hors tolérance entre x = 1 et x = 36. La première colonne du cylindre est en x = 88. La [figure de diagnostic](../rapport/diagnostic.svg) compare les 21 images de cette exécution au contrôle court de la version corrigée en 1 × 1, conservé dans `mesures.zip` sous `controle-soa-1-1.csv`.

Les [trois cartes du sillage](sillage.npz) et les [401 relevés par sonde](sondes.csv) viennent d’un seul calcul corrigé en 4 × 2, sur 800 × 160 cellules. Entre les pas 12 000 et 20 000, la différence de norme de vitesse entre (180, 100) et (180, 60) change douze fois de signe. Elle varie de −0,1227 à +0,1229 en unités du réseau. Ce sont les extrêmes temporels d’une série échantillonnée tous les 50 pas. Les [instructions d’extraction](../rapport/README.md) précisent les empreintes des fichiers bruts.

## Contrôle de la propagation du 18 décembre

Sur l’ASUS Ryzen 7 7735HS, le [script de contrôle](../script/controle_propagation.py) extrait les sources dans un répertoire temporaire sous `build/`. Il lance le cas du cours sur 800 × 160 cellules pendant 1 000 pas, avec un rang et un thread. Il compare les 21 images, état initial compris, aux 21 premières images du fichier de référence. Deux exécutions par version ont donné des fichiers identiques d’une exécution à l’autre. Ce contrôle n’entre pas dans la série des 25 mesures de performance du 17 décembre.

| Version | Checksums en échec | Images hors tolérance | Cellules hors tolérance au pas 1 000 |
|---|---:|---:|---:|
| `c3af033` initiale | 18 sur 21 | 20 sur 21 | 98 898 |
| `c3af033` avec la seule propagation de `e0d2bab` | 0 sur 21 | 0 sur 21 | 0 |
| `e0d2bab` corrigée | 0 sur 21 | 0 sur 21 | 0 |

Au pas 50, les sommes des valeurs de densité et de norme de vitesse valent environ 128 937,308 pour le fichier du cours et 128 937,245 pour l’ancien code. Les deux produisent `1F7A9 - 128937`. Le contrôle complémentaire détecte déjà 5 614 cellules hors tolérance. L’ancien solveur n’utilisait pas les populations issues des cellules fantômes. Le remplacement de sa seule fonction `propagation` suffit à reproduire le fichier du solveur corrigé sur ce test à un rang. L’écart maximal à la référence du cours sur ces 21 sorties reste de 7,28 × 10⁻¹² en norme de vitesse et de 0 en densité, en unités du réseau.

[Comparaison par image](propagation.csv) · [Journaux, empreintes et différence de code](propagation.zip). La colonne `somme` reproduit l’accumulation de `top.display` avant affichage. La colonne `checksum` enregistre le texte réellement comparé. Les contrôles bruts du 18 décembre sont dans `build/propagation-vmxgvx2t/` et `build/propagation-kg4a5luv/` sur l’ASUS. Pour rejouer une série, utiliser `python3 script/controle_propagation.py` après récupération de la référence et avec les deux révisions dans l’historique Git.

## Comparaison à travail fixé

Chaque exécutable a d’abord effectué un calcul de contrôle de 1 000 pas avec 21 sorties confrontées à la référence. Ensuite, cinq blocs ont fait tourner l’ordre des cinq configurations. Chaque essai démarre un nouveau processus, initialise le domaine et écrit l’état initial avant le chronomètre. L’intervalle d’écriture est de 1 001 pas pour 1 000 pas mesurés. Les communications, le traitement des cellules particulières, les collisions et la propagation sont inclus. Aucune sortie périodique ni ligne de progression dans la fenêtre. Aucun pas de chauffe supplémentaire dans chaque lancement.

Le temps est le maximum des durées locales. Le débit est égal à 128 millions de mises à jour divisés par ce temps. Les commandes fixent un thread OpenMP par cœur avec `OMP_PLACES=cores`, `OMP_PROC_BIND=close` et `OMP_DYNAMIC=false`. Les fichiers `affinite-*.log` proviennent de contrôles séparés de dix pas après la série. La série principale conserve les placements rapportés par MPI.

| Version | MPI × threads | Temps en s | Débit en MLUPS | Rapport à SoA 1 × 1 |
|---|---:|---:|---:|---:|
| AoS du cours, délai retiré | 1 × 1 | 11,039 [10,930–11,328] | 11,595 [11,299–11,710] | — |
| SoA corrigée | 1 × 1 | 8,136 [8,119–8,143] | 15,733 [15,719–15,766] | 1 |
| SoA corrigée | 1 × 8 | 1,456 [1,424–1,527] | 87,887 [83,818–89,916] | 5,589 [5,332–5,715] |
| SoA corrigée | 4 × 2 | 1,285 [1,230–1,393] | 99,617 [91,912–104,085] | 6,335 [5,840–6,616] |
| SoA corrigée | 8 × 1 | 1,255 [1,245–1,320] | 101,959 [96,951–102,850] | 6,478 [6,168–6,523] |

Médiane et [minimum–maximum] sur cinq essais par ligne. Les rapports sont calculés bloc par bloc avant de prendre la médiane. Le 8 × 1 gagne trois des cinq blocs. L’écart relatif au 4 × 2 est de +2,02 % en médiane, entre −4,06 % et +10,93 %. [Les 25 essais](essais.csv)

**Deux références distinctes.** À un cœur, la nouvelle version obtient ×1,358 [1,344–1,392] face à l’ancienne AoS `aefd439` sans délai artificiel. Le rapport total entre le 8 × 1 corrigé et cette AoS à un cœur vaut ×8,758 [8,377–8,994]. Il cumule changements de code et parallélisme. Le gain de parallélisme du seul solveur corrigé vaut ×6,478. Aucune de ces comparaisons n’isole l’effet du seul changement de disposition mémoire. Le compteur erroné et les écarts aux champs du cours invalident le ×18 du rapport historique. Le ×960 de sa conclusion incluait aussi le délai artificiel du code initial.

## Reproduction

Depuis la racine du dépôt, Python suffit pour recalculer la synthèse à partir du CSV.

```bash
python3 script/bilan.py resultats/essais.csv
```

Dans le bloc 3, les lignes `soa` à 1 × 1 et 8 × 1 renvoient à `bloc-3-5.log` et `bloc-3-3.log` dans [mesures.zip](mesures.zip). Les durées de 8,132742197 s et 1,255401022 s donnent un rapport de 6,478 après arrondi. Cette paire correspond à la médiane des cinq rapports. Le [guide des figures](../rapport/README.md#origine-des-figures) décrit comment redessiner les graphiques à partir des mêmes données.

Pour refaire la campagne sur l’ASUS, suivre les [instructions de compilation](../README.md#reproduire-sur-linux), récupérer la [référence TOP-26](../script/README.md#retrouver-la-référence-top-26) puis lancer `python3 script/mesurer.py` sur secteur avec le profil de performance actif. Le script extrait la révision `aefd439` dans un nouveau dossier, désactive l’affichage par pas et imprime la durée avec neuf décimales. Le calcul historique AoS se limite à un rang. Les journaux du 17 décembre restent dans `build/mesures-20261217-230545/` sur l’ASUS.
