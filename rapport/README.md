# Sillage de von Kármán · Rapport de validation et de performance

**[Lire le rapport scientifique (PDF, 11 pages)](fiche.pdf)** · [Source Typst](fiche.typ) · [Données des expériences](../resultats/) · [Retour au dépôt](../README.md)

Le rapport de décembre 2026 explique comment vérifier qu’une simulation parallèle reproduit le calcul du cours, puis mesurer son accélération sur huit cœurs. Il suit le sillage d’un cylindre sur une grille de 800 × 160 cellules à Re = 96.

Pour vérifier un résultat, partir de la figure, retrouver le fichier associé dans le [tableau des sources](#origine-des-figures), puis suivre le [protocole de mesure](../resultats/README.md). Pour modifier le texte ou les équations, ouvrir [fiche.typ](fiche.typ). Les références bibliographiques se trouvent dans [references.bib](references.bib).

Masten OUNNAS a rédigé cette étude à partir du projet de M1 réalisé avec Prince-Marcel MASSAMBA. Le [rapport du binôme d’avril 2026](../RAPPORT_TOP.pdf) conserve les conclusions d’origine. Les résultats corrigés figurent dans le PDF de décembre.

## Parcours de lecture

Les pages indiquées sont celles imprimées au bas du document.

| Pages | Question |
|---|---|
| 2 | Que retenir de la validation et des mesures sur CPU ? |
| 3–4 | Comment le modèle D2Q9 représente-t-il l’écoulement et que montrent les deux sondes dans le sillage ? |
| 5–6 | Où l’ancienne version diverge-t-elle et comment vérifier les faces, les coins et les 401 sorties ? |
| 7–8 | Quel travail compte-t-on dans le débit et quelle part du gain mesure le parallélisme ? |
| 9 | Le placement 8 × 1 est-il toujours plus rapide que le 4 × 2 ? |
| 10 | Où trouver les mesures, les révisions et les références ? |

## Recompiler le PDF

Les graphiques sont fournis. Avec Typst installé, une seule commande depuis la racine du dépôt suffit.

```bash
typst compile rapport/fiche.typ rapport/fiche.pdf
```

La version archivée a été générée sous Python 3.12 avec le module `typst` 0.15.2 (moteur Typst 0.15.1). Pour reproduire également les figures dans un environnement isolé, utiliser les commandes suivantes depuis la racine.

```bash
python3 -m venv build/venv-rapport
build/venv-rapport/bin/python -m pip install numpy==2.5.5 matplotlib==3.11.2 typst==0.15.2
build/venv-rapport/bin/python rapport/schema.py
build/venv-rapport/bin/python -c 'import typst; typst.compile("rapport/fiche.typ", output="rapport/fiche.pdf", pdf_tags=False)'
```

## Origine des figures

[Le script de tracé](schema.py) utilise uniquement les fichiers du dossier [resultats](../resultats/). Après installation des dépendances, il fonctionne hors ligne. Il vérifie la cohérence des sondes avec les trois cartes et compare les 25 durées à celles des journaux.

| Figure | Entrée | Traitement |
|---|---|---|
| [Couverture](karman.png) et [cartes](sillage.png) | [sillage.npz](../resultats/sillage.npz) | Norme de la vitesse aux pas 4 000, 12 000 et 20 000. Échelle commune de 0 à 0,20 en unités du réseau. Le disque blanc est une annotation. |
| [Sondes](sondes.svg) | [sondes.csv](../resultats/sondes.csv) | Deux valeurs de la norme aux coordonnées (180, 60) et (180, 100), pour les 401 images du calcul 4 × 2. |
| [Diagnostic](diagnostic.svg) | [entree.csv](../resultats/entree.csv), `avant.csv` dans [validation.zip](../resultats/validation.zip) et `controle-soa-1-1.csv` dans [mesures.zip](../resultats/mesures.zip) | Nombre de cellules dont au moins un champ dépasse 2⁻²³ d’écart absolu. Un calcul par version, à un rang et un thread. |
| [Directions et halos](halos.svg) | [Test D2Q9](../tests/test_halos.cpp) | La population de direction 7 rejoint le rang 0 depuis le rang 3 en passant par le rang 2. Chaque tuile possède un seul voisin diagonal. |
| [Débits](debit-ryzen.svg) et [écarts par bloc](blocs.svg) | [essais.csv](../resultats/essais.csv) et [mesures.zip](../resultats/mesures.zip) | 128 millions de mises à jour divisés par la durée maximale des rangs en secondes. Les gains sont calculés dans chaque bloc. |

Pour relire la démonstration de la page 5, les [sommes et écarts par image](../resultats/propagation.csv) permettent de comparer la version initiale, la copie dont on a changé uniquement la propagation et le solveur corrigé. Le [contrôle du 18 décembre](../resultats/README.md#contrôle-de-la-propagation-du-18-décembre) est indépendant des chronométrages.

## Reconstituer les extraits à partir des fichiers bruts

Cette étape facultative concerne la campagne d’origine sur l’ASUS. [extraire.py](extraire.py) utilise le lecteur du [vérificateur](../script/verifier.py) et contrôle les empreintes des trois fichiers avant de régénérer `sillage.npz`, `sondes.csv` et `entree.csv`. Les coordonnées commencent à 1. Les cartes suivent l’ordre `[image, x, y]` et les sondes conservent neuf chiffres significatifs pour retrouver les valeurs FP32.

```bash
python3 rapport/extraire.py --calcul build/validation/4.2/results.raw --ancien build/avant/soa.raw
```

La référence du cours se trouve dans `ref_results.raw`, vérifiée par [reference.py](../script/reference.py). L’empreinte du calcul 4 × 2 figure dans [validation.csv](../resultats/validation.csv). Le témoin historique provient de `c3af033`, à un rang et un thread sur 1 000 pas. Son empreinte SHA-256 est `bf646f8073358524f9ac1eac4759223ec09a9de7919821713ddaa2e2cf57dbb6`. Le lecteur qui ne possède pas ces sorties peut redessiner toutes les figures depuis les extraits fournis.
