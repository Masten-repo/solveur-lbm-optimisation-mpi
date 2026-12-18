#set document(
  title: "Sillage de von Kármán par la méthode de Boltzmann sur réseau",
  author: "Masten OUNNAS",
  description: "Sillage de von Kármán à Re = 96 sur 800 × 160 cellules. Comparaison des 401 sorties du solveur D2Q9 à la référence TOP-26 et mesures MPI/OpenMP sur AMD Ryzen 7 7735HS.",
  keywords: ("Boltzmann sur réseau", "LBM", "von Kármán", "D2Q9", "MPI", "OpenMP", "CHP203-TOP", "Ryzen 7 7735HS"),
)
#set page(paper: "a4", margin: (x: 20mm, top: 19mm, bottom: 21mm))
#set text(font: ("New Computer Modern", "Libertinus Serif"), size: 11pt, lang: "fr")
#show math.equation: set text(font: "New Computer Modern Math")
#show raw: set text(size: 0.88em)
#set par(justify: true, leading: 0.53em, spacing: 0.72em)
#set heading(numbering: "1.1")
#show heading.where(level: 1): set text(size: 15pt)
#show heading.where(level: 2): set text(size: 13pt)
#show heading.where(level: 3): set text(size: 11.5pt)
#show heading: set block(above: 13pt, below: 7pt)
#show heading: set par(justify: false)
#let section(body) = heading(level: 3, outlined: false, numbering: none, body)
#set table(inset: (x: 5pt, y: 3.2pt), stroke: none, align: (left, right, right, right))
#show table: set text(size: 10pt)
#show table: set par(justify: false, leading: 0.42em)
#show figure.caption: set text(size: 9.7pt)
#show figure.caption: set par(leading: 0.43em)
#set figure(gap: 5pt)
#show figure: set block(above: 9pt, below: 9pt)
#let tableau(t, legende) = figure(t, kind: table, supplement: [Tableau], caption: legende)

#align(center)[
  #v(17mm)
  #text(size: 14pt, weight: "bold")[Université de Versailles Saint-Quentin-en-Yvelines]
  #linebreak()
  #text(size: 12pt)[Université Paris-Saclay]
  #v(28mm)
  #block[
    #set par(leading: 0.48em)
    #text(size: 19pt, weight: "bold")[Sillage de von Kármán par la méthode #linebreak() de Boltzmann sur réseau]
  ]
  #v(4mm)
  #text(size: 14pt)[Validation du solveur D2Q9 et performances sur CPU #linebreak() avec MPI et OpenMP]
  #v(16mm)
  #image("karman.png", width: 154mm, alt: "Norme de la vitesse autour du cylindre au pas 20 000.")
  #v(17mm)
  #text(size: 14pt, weight: "bold")[Masten OUNNAS]
  #v(7mm)
  #text(size: 12pt)[Reprise individuelle du projet CHP203-TOP #linebreak()
  M1 Calcul haute performance, simulation]
  #v(1fr)
  #text(size: 12pt)[Décembre 2026]
  #v(6mm)
]
#pagebreak()
#set page(numbering: "1", number-align: center + bottom)
#counter(page).update(1)
#{
  set text(size: 11.5pt)
  set par(leading: 0.47em)
  show outline.entry.where(level: 1): it => {
    v(0.85em)
    strong(link(it.element.location(), [#it.prefix() #h(4pt) #it.body() #h(1fr) #it.page()]))
  }
  show outline.entry: set block(above: 0.59em, below: 0.59em)
  outline(title: [Table des matières], depth: 2, indent: 1.5em)
}

#pagebreak()
#heading(level: 1, numbering: none)[Résumé]
Comment accélérer la simulation d’un sillage de von Kármán tout en conservant les résultats du code du cours ? Pour comparer les temps, il faut d’abord vérifier que le découpage de la grille conserve les champs calculés, puis compter une seule fois les cellules du domaine global.

Sur la grille de 800 × 160 du projet CHP203-TOP, la comparaison cellule par cellule révèle un défaut près de l’entrée dès la première sortie après l’état initial, au pas 50. Après correction, les trois configurations MPI et OpenMP testées passent chacune les 401 contrôles du cours. Les champs exportés coïncident bit à bit entre configurations.

Sur l’ASUS équipé d’un Ryzen 7 7735HS, le débit médian du solveur corrigé passe de 15,733 à 101,959 millions de mises à jour de cellules par seconde entre un et huit rangs MPI, avec un thread par rang. Sur cinq paires de calculs de 1 000 pas, l’accélération médiane atteint 6,478 et varie de 6,168 à 6,523. La variante hybride à quatre rangs et deux threads par rang termine en tête dans deux des cinq blocs.
#v(4mm)
#text(size: 10pt)[Le projet initial a été réalisé en binôme par Masten OUNNAS et Prince-Marcel MASSAMBA. Ce document présente la reprise individuelle de décembre 2026. La couverture montre la norme de la vitesse calculée au pas 20 000, dont l’échelle figure page #context link(<champ>, str(counter(page).at(<champ>).first())).]

#pagebreak()
#heading(level: 1)[Modélisation du sillage]
#heading(level: 2)[Du canal au réseau D2Q9]
Un fluide traverse un canal plan de gauche à droite et contourne un cylindre. En aval, des tourbillons peuvent se détacher alternativement des deux côtés du cylindre et former une allée de von Kármán. Pour suivre ce phénomène, on observe la vitesse du fluide en deux points symétriques par rapport à l’axe du cylindre.

Le projet CHP203-TOP @cours demande de paralléliser ce calcul par la méthode de Boltzmann sur réseau (_lattice Boltzmann method_, LBM). La configuration et le fichier de résultats fournis ensemble dans TOP-26 @top fixent le cas de comparaison.

#tableau(table(columns: (1.3fr, 3.2fr), align: left, inset: (x: 5pt, y: 4pt),
  [*Canal*], [800 × 160 cellules intérieures. Les indices commencent à 1.],
  [*Cylindre*], [Centre $(100, 80)$, rayon $R=12$, diamètre $D=24$ cellules.],
  [*Entrée*], [Vitesse maximale prescrite $U=0","16$ et nombre de Reynolds $"Re"=96$.],
  [*Enregistrement*], [20 000 pas, une image tous les 50 pas et l’état initial, soit 401 images.],
))[Paramètres de `config-reference.txt`. Les longueurs et les vitesses sont exprimées en unités du réseau.]

Le nombre de Reynolds est défini ici avec la vitesse maximale du profil d’entrée et le diamètre du cylindre. Le programme en déduit la viscosité cinématique $nu = (U D) / "Re" = 0","04$, puis le temps de relaxation $tau = 3 nu + 1/2 = 0","62$. Le coefficient de relaxation vaut $omega = 1/tau approx 1","612903$. Le pas de temps et l’espacement du réseau valent chacun une unité.

#heading(level: 2)[Collision et propagation]
Dans le modèle D2Q9, chaque cellule du plan porte neuf populations $f_i$. Chacune représente la part de la densité associée à une vitesse discrète $bold(e)_i$. La direction $bold(e)_0$ correspond au repos. Les quatre directions axiales et les quatre diagonales rejoignent les huit voisins. Les moments des populations donnent la densité $rho$ et la vitesse $bold(u)$.
$ rho = sum_(i=0)^8 f_i, quad quad bold(u) = 1/rho sum_(i=0)^8 f_i bold(e)_i. $
Après le traitement du cylindre, la collision rapproche chaque population de son équilibre. En posant $p_i = bold(e)_i dot bold(u)$, le code évalue
$ f_i^"eq" = w_i rho (1 + 3p_i + 9/2 p_i^2 - 3/2 norm(bold(u))^2), quad
  f_i^star = f_i - omega (f_i - f_i^"eq"). $
Les poids $w_i$ valent $4/9$ au repos, $1/9$ sur les axes et $1/36$ sur les diagonales. La propagation lit ensuite chaque population après collision à sa position d’origine.
$ f_i (bold(x), t+1) = f_i^star (bold(x) - bold(e)_i, t). $
Une cellule en bord de sous-domaine peut ainsi dépendre d’un voisin qui appartient à un autre rang MPI. Le calcul de la collision reste local. La propagation impose de transmettre les populations avant de les lire.

#section[État initial et bords physiques]
Le sujet décrit un profil établi dans le canal. Dans la première image du fichier du cours, la densité vaut 1 partout et la vitesse est nulle à partir de la deuxième colonne. Le code initialise le profil parabolique dans la première colonne et dans la colonne de cellules fantômes située à sa gauche. Pour une ligne $j$, la vitesse d’entrée vaut $4 U s (1-s)$ avec $s=(j-1)/159$.

Sur le cylindre, le code permute les populations de directions opposées avant la collision. La routine des cellules particulières parcourt uniquement l’intérieur. Aux bords physiques, les cellules fantômes du tableau après collision gardent donc leurs valeurs initiales. Nous conservons ce comportement pour reproduire le calcul du cours.

#pagebreak()
#heading(level: 2)[Évolution du sillage derrière le cylindre] <champ>
Les sorties du solveur contiennent la densité et la norme de la vitesse. Les trois cartes ci-dessous proviennent du même calcul de 20 000 pas sur l’ASUS, avec quatre rangs MPI et deux threads OpenMP par rang. La même échelle permet de suivre le développement du sillage.

#figure(image("sillage.png", width: 145mm, alt: "Aux pas 4 000, 12 000 et 20 000, le sillage d’abord étroit et centré se met à onduler en aval du cylindre."),
  caption: [Norme de la vitesse en unités du réseau. Le disque blanc masque les cellules de l’obstacle. Les deux points sur la dernière carte repèrent les sondes. Les champs proviennent de `resultats/sillage.npz`.])
Au pas 4 000, une région de faible vitesse s’étend dans le prolongement du cylindre. Au pas 12 000, elle ondule autour de l’axe $y=80$. Au pas 20 000, les zones rapides situées de part et d’autre du cylindre se prolongent alternativement vers le centre du canal.

#section[Les deux côtés du sillage évoluent-ils ensemble ?]
À l’abscisse $x=180$, on relève la norme de la vitesse à vingt cellules de l’axe, de chaque côté. La différence entre les deux séries indique de quel côté la vitesse est la plus élevée à cet endroit du canal.
#figure(image("sondes.svg", width: 150mm, alt: "Les vitesses en y égal à 60 et 100 oscillent ensuite en opposition."),
  caption: [Les 401 valeurs de chaque sonde sont extraites de `resultats/sondes.csv`. Une mesure tous les 50 pas, sans filtrage. Les segments relient les échantillons successifs.])
Entre les pas 12 000 et 20 000, la différence des deux normes, celle en $y=100$ moins celle en $y=60$, change douze fois de signe. Elle varie de −0,1227 à +0,1229 en unités du réseau. Ce relevé montre l’alternance au passage du sillage. La norme seule ne donne ni le sens de rotation du fluide ni sa vorticité.

#pagebreak()
#heading(level: 1)[Correction et validation du solveur]
#heading(level: 2)[Localisation du premier écart]
Pour réexaminer les optimisations du binôme @binome, on exécute la révision `c3af033` sur les 1 000 premiers pas avec un rang MPI et un thread. Ce choix permet de chercher une première cause d’erreur sans communication entre rangs.

#section[Deux contrôles sur les mêmes images]
Le vérificateur du cours additionne les densités et les normes de vitesse, puis compare les sommes imprimées. Les arrondis et les compensations entre cellules peuvent masquer une erreur. On compte donc aussi les cellules dont au moins une des deux valeurs exportées diffère de la référence de plus de $epsilon = 2^(-23) approx 1","19 times 10^(-7)$ en valeur absolue. Ce seuil, choisi pour la reprise, correspond à l’écart entre 1 et le nombre FP32 suivant.

#figure(image("diagnostic.svg", width: 162mm, alt: "Au pas 50 les erreurs restent près de l’entrée. Le nombre de cellules touchées atteint 98 898 au pas 1 000 avant correction et reste nul après."),
  caption: [ASUS Ryzen 7 7735HS, un calcul par version à un rang et un thread. À gauche, nombre de cellules en défaut par colonne sur les 50 premières. À droite, nombre total de cellules en défaut à chaque sortie. Données de `entree.csv`, `avant.csv` et `controle-soa-1-1.csv`.])
Au pas 50, les sommes valent environ 128 937,308 pour la référence et 128 937,245 pour l’ancien solveur. Les deux affichent `1F7A9 - 128937`. Pourtant, 5 614 cellules dépassent le seuil, toutes entre les colonnes 1 et 36, bien avant le cylindre qui commence en $x=88$. L’écart maximal atteint $2","681 times 10^(-3)$ en norme de vitesse et $1","452 times 10^(-3)$ en densité.

Sur les 21 images, le contrôle local détecte 20 échecs. Le checksum en détecte 18, le premier au pas 150. Seul l’état initial satisfait les deux contrôles.

#heading(level: 2)[Propagation depuis les cellules fantômes]
Pour la population qui se déplace vers la droite, la colonne 1 doit lire la valeur de la colonne 0. L’ancienne boucle ne parcourait que les sources intérieures. Elle omettait donc cet apport depuis la colonne fantôme. La boucle corrigée parcourt les destinations intérieures et lit les populations à leur position amont, y compris dans la couronne de cellules fantômes appelée halo.

#section[La correction de la propagation suffit-elle à un rang ?]
Le 18 décembre, sur le même ASUS, on remplace uniquement la fonction `propagation` dans une copie de l’ancien solveur. Au pas 1 000, le nombre de cellules hors tolérance passe de 98 898 à zéro. Sur les 21 sorties, cette copie produit un fichier identique à celui du solveur entièrement corrigé. Les deux essais par version donnent les mêmes champs (`resultats/propagation.csv`). Ce résultat à un rang ne teste pas les échanges MPI.

#pagebreak()
#heading(level: 2)[Échanges MPI aux faces et aux coins]
Le solveur stocke les populations en double précision dans neuf plans, un par direction (_structure of arrays_, SoA). Les abscisses sont contiguës dans chaque plan. Pour $P$ rangs et une hauteur $H$, le code crée $P_y = "pgcd"(P,H)$ bandes et $P_x = P/P_y$ colonnes de tuiles. Il vérifie que $P_x$ divise la largeur. Avec huit rangs, le canal de 800 × 160 se partage en huit bandes de 800 × 20.

L’ancien échange de lignes omettait la dernière colonne intérieure. Celui des colonnes commençait à la ligne fantôme 0. La correction utilise des types dérivés MPI et `MPI_Sendrecv`. Seules les tuiles dont la première colonne intérieure a pour abscisse globale 1 initialisent l’entrée.
#figure(image("halos.svg", width: 158mm, alt: "Dans le test à quatre tuiles, la population du rang 3 rejoint le coin du halo du rang 0 par le rang 2."),
  caption: [Sur la grille de 12 × 10 du test, le rang 3 envoie sa colonne gauche au rang 2. Celui-ci transmet ensuite sa ligne complète au rang 0. La population de direction 7 va de la cellule $(7, 6)$ au coin du halo, puis à la cellule $(6, 5)$. Les numéros du halo indiquent les rangs d’origine. Le blanc marque les bords physiques.])

Pour envoyer une ligne de la grille principale, l’ancienne boucle appelait 7 191 fois `MPI_Send`, soit neuf envois par cellule sur 799 colonnes. Le nouveau type MPI décrit en un seul message les neuf plans sur 802 colonnes, extrémités comprises. Ce décompte porte sur les appels du programme. Il ne mesure ni les paquets échangés par la bibliothèque ni le temps gagné.
#section[Comment vérifier les directions diagonales ?]
Le découpage en bandes du calcul long ne sollicite aucun rang voisin en diagonale. Un test dédié divise donc 12 × 10 cellules en quatre tuiles de 6 × 5. Chaque population reçoit un entier unique codant sa position globale et sa direction. Après un échange et une propagation, le test retrouve les 1 080 valeurs attendues, y compris dans les quatre coins, avec deux threads par rang. D’autres tests comparent treize images sur des grilles coupées en $x$, en $y$ ou selon les deux axes.

#heading(level: 2)[Comparaison des 401 sorties à TOP-26]
Le contrôle vérifie la taille des fichiers et rejette les valeurs non finies. Il réassemble chaque bande dans l’ordre global avant de comparer les valeurs FP32. Sur une image, il examine $800 times 160 times 2$ nombres. Sur une exécution complète, il en examine 102 656 000.
#tableau(table(columns: (1.22fr, 1fr, 1fr, 1.05fr, 1.15fr), align: (left, right, right, right, right),
 table.header([*MPI × threads*], [*Tuile*], [*Checksums*], [*Écart de $rho$*], [*Écart de $norm(bold(u))$*]),
 [1 × 4], [800 × 160], [401 / 401], [0], [$1","49 times 10^(-8)$],
 [4 × 2], [800 × 40], [401 / 401], [0], [$1","49 times 10^(-8)$],
 [8 × 1], [800 × 20], [401 / 401], [0], [$1","49 times 10^(-8)$],
))[ASUS Ryzen 7 7735HS, un calcul de 20 000 pas par ligne. Écarts absolus maximaux sur toutes les cellules et les 401 sorties, en unités du réseau. Voir `resultats/validation.csv`.]
Les trois séries réordonnées ont la même empreinte SHA-256. Les champs exportés sont donc identiques entre configurations. L’écart maximal sur la norme de la vitesse par rapport au cours vaut $epsilon/8$. Cet accord porte sur deux grandeurs en simple précision. Il laisse ouverte la vérification des neuf populations en double précision à chaque pas et des conditions physiques de sortie et de paroi.

#pagebreak()
#heading(level: 1)[Mesure des performances sur CPU]
#heading(level: 2)[Plateforme et configurations comparées]
La campagne de mesure du 17 décembre 2026 a été effectuée sur un seul ordinateur portable ASUS TUF Gaming A16, branché sur secteur avec le profil de puissance « performance ». La grille reste fixée à 800 × 160 cellules et le nombre de Reynolds à 96.

#tableau(table(columns: (1.05fr, 3.9fr), align: left, inset: (x: 5pt, y: 4.5pt),
  [*Processeur*], [AMD Ryzen 7 7735HS, Zen 3+, 8 cœurs, 16 processeurs logiques, un domaine NUMA. Fréquence maximale annoncée de 4,83 GHz. AVX2 et FMA disponibles.],
  [*Mémoire*], [32 Kio de L1 données et 512 Kio de L2 par cœur, 16 Mio de L3 partagé. Deux modules DDR5 de 8 Gio à 4 800 MT/s.],
  [*Système*], [Linux Mint 22.2, noyau `6.14.0-29-generic`, pages de 4 Kio.],
  [*Compilation*], [GCC 13.3.0, C++17, `-O3 -march=native -fopenmp` et Open MPI 4.1.6.],
  [*Placement*], [Un thread par cœur physique utilisé. `OMP_PLACES=cores`, `OMP_PROC_BIND=close` et `OMP_DYNAMIC=false`.],
))[Les options de compilation et les placements sont conservés dans `resultats/mesures.zip`. La fréquence annoncée est une caractéristique du processeur. La fréquence effective peut varier pendant les essais.]

#section[Deux versions, cinq configurations]
La première version, issue de `aefd439`, regroupe les neuf populations de chaque cellule dans une structure (_array of structures_, AoS). On l’exécute sur un cœur, avec le délai artificiel déjà retiré et l’affichage de la progression désactivé. Elle sert de référence historique contrôlée.

La version corrigée (`e0d2bab`) sépare les populations en neuf plans. Elle calcule le carré de la norme de la vitesse une fois par cellule et répartit les lignes entre threads OpenMP avec un ordonnancement statique. On la mesure sur un cœur, puis sur huit cœurs avec un, quatre ou huit rangs MPI. Pour chacune des cinq configurations, les 21 images d’un calcul de contrôle de 1 000 pas respectent le seuil de comparaison au cours.

#heading(level: 2)[Travail global et fenêtre de mesure]
Un pas de temps met à jour les 128 000 cellules du domaine, quel que soit le découpage. Après une barrière, chaque rang mesure sa durée avec `MPI_Wtime`. Une réduction `MPI_MAX` retient la durée la plus longue. Le débit en millions de mises à jour de cellules par seconde (MLUPS) vaut
$ Q = (N_x N_y N_"pas") / (10^6 max_r T_r) = 128 / (max_r T_r) quad "pour 1 000 pas, avec" T_r "en secondes". $
L’ancienne formule multipliait encore le nombre global de cellules par le nombre de rangs. Avec huit rangs, elle comptait huit fois le même travail. De plus, la version concernée ne reproduisait pas les champs de référence. Ces deux constats invalident les facteurs ×18 et ×960 de la conclusion du premier rapport. Le second intégrait en outre le délai artificiel du code de départ.

Chaque lancement initialise le domaine et écrit l’état initial avant le chronomètre. L’intervalle d’écriture est fixé à 1 001 pas. La boucle mesurée comprend le traitement du cylindre, les collisions, les communications et la propagation, sans écriture périodique ni pas de chauffe supplémentaire.

#section[Du journal au débit]
Dans le bloc 3, avec huit rangs MPI et un thread par rang, `bloc-3-3.log` donne 1,255401022 s. Pour les 128 millions de mises à jour de la grille, on retrouve donc
$ Q = frac(128, "1,255401022") approx "101,959" space "MLUPS". $
Cette valeur décrit la boucle de 1 000 pas. Le calcul de validation de 20 000 pas inclut les écritures des champs et répond à une autre question.

#pagebreak()
#heading(level: 2)[Débits et accélérations à taille fixée]
Les cinq configurations passent une fois dans chacun des cinq blocs. L’ordre de passage tourne d’un bloc au suivant pour que chaque configuration occupe une fois chaque position. Les 25 essais correspondent à 25 lancements distincts. Pour chaque configuration, on donne la médiane et l’étendue des cinq mesures.

#figure(image("debit-ryzen.svg", width: 163mm, alt: "Sur un cœur, la SoA corrigée dépasse l’AoS. Sur huit cœurs, les intervalles du 4 par 2 et du 8 par 1 se recouvrent."),
 caption: [Débits sur l’ASUS Ryzen 7 7735HS. Les cercles indiquent les cinq essais, décalés verticalement dans l’ordre des blocs. Le losange marque la médiane et le segment relie les extrêmes. Chaque panneau a sa propre échelle horizontale.])

#tableau(table(columns: (1.07fr, 1fr, 1.15fr, 1.17fr), align: (left, right, right, right), inset: (x: 4pt, y: 4pt),
 table.header([*Version* #linebreak() *MPI × threads*], [*Temps* #linebreak() *(s)*], [*Débit* #linebreak() *(MLUPS)*], [*Accélération* #linebreak() *face à SoA 1 × 1*]),
 [AoS 1 × 1], [11,039 #linebreak() 10,930–11,328], [11,595 #linebreak() 11,299–11,710], [—],
 [SoA 1 × 1], [8,136 #linebreak() 8,119–8,143], [15,733 #linebreak() 15,719–15,766], [1],
 [SoA 1 × 8], [1,456 #linebreak() 1,424–1,527], [87,887 #linebreak() 83,818–89,916], [5,589 #linebreak() 5,332–5,715],
 [SoA 4 × 2], [1,285 #linebreak() 1,230–1,393], [99,617 #linebreak() 91,912–104,085], [6,335 #linebreak() 5,840–6,616],
 [SoA 8 × 1], [1,255 #linebreak() 1,245–1,320], [101,959 #linebreak() 96,951–102,850], [6,478 #linebreak() 6,168–6,523],
))[Pour chaque colonne, la première ligne donne la médiane et la seconde le minimum et le maximum. Les accélérations sont calculées au sein de chaque bloc avant de prendre leur médiane. Les durées et l’ordre des essais figurent dans `resultats/essais.csv`.]

#section[Que gagne-t-on sur un seul cœur ?]
À un rang et un thread, le rapport des débits de la SoA corrigée et de l’AoS vaut 1,358 en médiane (1,344–1,392). Plusieurs différences interviennent dans cette comparaison, notamment la disposition en mémoire, le calcul de l’équilibre et le parcours de propagation. Pour attribuer une fraction du gain à la disposition seule, il faudrait mesurer deux versions qui ne diffèrent que sur ce point.

#section[Que gagne-t-on en mobilisant huit cœurs ?]
Dans le bloc 3, le calcul sur un cœur prend 8,132742197 s. En divisant cette durée par celle du 8 × 1 (1,255401022 s), on obtient une accélération de 6,478. Sur les cinq blocs, elle varie de 6,168 à 6,523. La paire du bloc 3 donne la médiane des cinq rapports. Le quotient des deux temps médians donnerait 6,481 et perdrait l’appariement par bloc.

Face à l’AoS historique sur un cœur, le 8 × 1 atteint une accélération médiane de 8,758 (8,377–8,994). Ce chiffre cumule les modifications du solveur et la mobilisation de huit cœurs. Il peut ainsi dépasser huit sans que l’accélération parallèle du solveur corrigé dépasse le nombre de cœurs.

#pagebreak()
#heading(level: 2)[Huit rangs MPI ou quatre rangs hybrides ?]
À huit cœurs, les deux débits médians les plus élevés sont proches. Pour savoir si le même placement gagne à chaque essai, on compare les mesures du même bloc. Le gain relatif en pourcentage du placement à huit rangs par rapport au placement hybride s’écrit
$ g_b = 100 (Q_(8 times 1,b) / Q_(4 times 2,b) - 1). $
Une valeur positive indique que les huit rangs ont terminé plus vite. Une valeur négative indique un avantage pour les quatre rangs de deux threads.

#figure(image("blocs.svg", width: 155mm, alt: "L’hybride gagne les blocs 1 et 4. Les huit rangs MPI gagnent les blocs 2, 3 et 5."),
 caption: [Écart de débit pour les cinq paires de calculs de 1 000 pas sur l’ASUS. Les deux configurations utilisent huit cœurs physiques et le même solveur SoA. Les valeurs sont calculées à partir des durées à neuf décimales de `resultats/essais.csv`.])

Le placement 8 × 1 gagne trois blocs sur cinq. L’écart relatif médian vaut +2,02 %, avec des extrêmes de −4,06 % et +10,93 %. Le bloc 3 illustre l’importance de l’appariement. Le 8 × 1 y atteint 101,959 MLUPS, sa valeur médiane, tandis que le 4 × 2 y donne son débit le plus faible, 91,912 MLUPS. C’est dans ce bloc que l’écart est maximal.

#section[Comment interpréter cette variabilité ?]
Chaque rang du 8 × 1 traite vingt lignes et chaque rang du 4 × 2 en traite quarante, réparties entre deux threads. Le passage de quatre à huit bandes augmente le nombre d’interfaces intérieures de trois à sept. Il change aussi le nombre de threads à synchroniser au sein de chaque rang. Les mesures couvrent la boucle complète. Elles ne séparent pas le coût de ces mécanismes et ne permettent pas d’attribuer l’écart à la mémoire ou à la topologie NUMA.

#heading(level: 1)[Conclusion]
Sur le cas de von Kármán du cours, la lecture des populations depuis les cellules fantômes suffit à éliminer les écarts hors tolérance à un rang sur 1 000 pas. Le test des neuf directions vérifie séparément les échanges aux interfaces. La comparaison des 401 sorties confirme l’accord avec la référence pour la densité et la norme de la vitesse dans les trois configurations testées.

Pour cette grille sur le Ryzen 7 7735HS, je retiens huit rangs à un thread comme référence de débit et quatre rangs à deux threads comme variante hybride. Sur cinq blocs, le passage d’un à huit cœurs sur le même code corrigé donne une accélération médiane de 6,478 (6,168–6,523). L’écart entre les deux meilleures configurations change de signe selon le bloc. Cette série ne suffit donc pas à établir une supériorité systématique de l’une sur l’autre.

#pagebreak()
#heading(level: 1, numbering: none)[Données et reproduction]
#section[Versions du calcul]
Le #link("https://github.com/Masten-repo/solveur-lbm-optimisation-mpi")[dépôt du projet] @depot conserve le rapport d’avril sous le nom `RAPPORT_TOP.pdf`. La reprise est préparée sur la branche `reprise/validation-mpi`. Les mesures du 17 décembre 2026 sont complétées le 18 par un contrôle isolé de la propagation. La révision mesurée `e438554` contient le solveur corrigé de `e0d2bab`. La référence du cours correspond à la révision `14e72da` de TOP-26.

#tableau(table(columns: (1.24fr, 2.45fr), align: left, inset: (x: 4pt, y: 5pt),
  table.header([*Dans `resultats/`*], [*Contenu et usage*]),
  [`validation.zip`], [Avant correction, `avant.csv` et `avant.log`. Après correction, un dossier par configuration avec les deux contrôles du checksum et les écarts par image. Le journal `tests.log` contient les tests de propagation et de partition.],
  [`propagation.csv` et `propagation.zip`], [Sommes et cellules en défaut sur les 21 premières images. L’archive contient les journaux des deux contrôles et la différence de code entre les versions.],
  [`validation.csv`], [Empreintes SHA-256 des fichiers bruts et des champs réordonnés. Écarts maximaux à la référence sur chaque calcul complet.],
  [`sillage.npz` et `sondes.csv`], [Trois cartes et deux séries temporelles extraites du calcul 4 × 2. Le fichier `entree.csv` donne le nombre de cellules en défaut par colonne sur la première image après l’état initial de l’ancien calcul.],
  [`mesures.zip`], [Environnement, commandes, placements, contrôles courts et 25 journaux de chronométrage. Les noms `bloc-i-j.log` indiquent le bloc et la position du lancement.],
  [`essais.csv`], [Une ligne par essai, avec la durée du rang le plus lent, le débit et le nom du journal correspondant.],
))[Les fichiers nécessaires pour refaire les graphiques sont fournis avec le rapport. Les sorties complètes de 410 624 016 octets chacune peuvent être régénérées en suivant le README du dépôt.]

#section[Relire la campagne sans relancer le calcul]
Depuis la racine du dépôt, `python3 script/bilan.py resultats/essais.csv` recalcule les médianes et les étendues. La commande `python3 rapport/schema.py` vérifie les durées des 25 journaux et redessine les figures avec NumPy @numpy et Matplotlib @mpl. Le README de `rapport/` décrit l’extraction des sondes et la compilation avec Typst.

#heading(level: 1, numbering: none)[Références bibliographiques]
#set text(size: 10pt)
#set par(leading: 0.43em, justify: false)
#bibliography("references.bib", title: none, style: "ieee")
