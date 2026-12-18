# Archives de profilage du projet initial

Les scripts de ce répertoire servaient à recueillir des profils avec `perf` pour le travail en binôme. Les [mesures CPU de décembre 2026](../resultats/README.md#comparaison-à-travail-fixé) utilisent les durées des rangs MPI et se reproduisent indépendamment de ces outils.

Pour examiner les cinq blocs de mesures sans relancer le solveur, exécuter depuis la racine du dépôt la commande suivante.

```bash
python3 script/bilan.py resultats/essais.csv
```

Le script historique `script/run.sh` de ce répertoire modifie le réglage système `perf_event_paranoid` avec `sudo`. Selon le mode choisi, il supprime aussi les anciennes traces `profiling/data/perf*` ou lance Hotspot avec des privilèges élevés. La compilation, les tests et la reproduction des figures ne nécessitent aucune de ces opérations.
