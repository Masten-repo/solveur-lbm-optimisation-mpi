"""Reconstituer les petits extraits du rapport à partir des calculs du 17 décembre."""
import argparse
import csv
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "script"))
from reference import REFERENCE, digest, verify
from verifier import ATOL, fields

RESULTS = ROOT / "resultats"
OLD_SHA = "bf646f8073358524f9ac1eac4759223ec09a9de7919821713ddaa2e2cf57dbb6"


def extract(run, old):
    with (RESULTS / "validation.csv").open(newline="") as stream:
        hashes = {(row["rangs_mpi"], row["threads_omp"]): row["sha256_raw"]
                  for row in csv.DictReader(stream)}
    if digest(run) != hashes["4", "2"] or digest(old) != OLD_SHA:
        raise ValueError("Les fichiers ne correspondent pas aux calculs archivés.")
    verify(REFERENCE)
    # Format du vérificateur : image, x, y, champ. Les indices physiques débutent à 1.
    frames = fields(run)
    steps = np.array([4000, 12000, 20000])
    speed = frames[steps // 50, :, :, 0]
    probes = frames[:, 180 - 1, [60 - 1, 100 - 1], 0]
    delta = np.abs(fields(old)[1].astype(float) - fields(REFERENCE)[1])
    counts = (delta > ATOL).any(axis=2).sum(axis=1)
    np.savez_compressed(RESULTS / "sillage.npz", pas=steps, vitesse=speed)
    np.savetxt(RESULTS / "sondes.csv", np.column_stack((np.arange(len(probes))*50, probes)),
               fmt=("%d", "%.9g", "%.9g"), delimiter=",", comments="",
               header="pas,v_180_60,v_180_100")
    np.savetxt(RESULTS / "entree.csv", np.column_stack((np.arange(1, len(counts)+1), counts)),
               fmt="%d", delimiter=",", comments="", header="x,cellules_hors_tolerance_pas_50")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--calcul", type=Path, default=ROOT / "build/validation/4.2/results.raw")
    parser.add_argument("--ancien", type=Path, default=ROOT / "build/avant/soa.raw")
    args = parser.parse_args()
    extract(args.calcul, args.ancien)
