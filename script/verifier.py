"""Comparer les champs FP32 en coordonnées globales, y compris les décompositions MPI."""
import argparse
import csv
from pathlib import Path
import struct
import numpy as np
from reference import REFERENCE, verify

HEADER = struct.Struct("<4I")
# Absolute tolerance in lattice units, one float32 epsilon at unit scale.
ATOL = float(np.finfo(np.float32).eps)


def fields(path):
    with path.open("rb") as f:
        header = f.read(HEADER.size)
    if len(header) != HEADER.size:
        raise ValueError(f"{path} : en-tête incomplet")
    magic, w, h, ny = HEADER.unpack(header)
    if magic != 0x12345 or not w or not h or not ny or h % ny:
        raise ValueError(f"{path} : en-tête invalide")
    n, extra = divmod(path.stat().st_size - HEADER.size, w * h * 8)
    if not n or extra:
        raise ValueError(f"{path} : fichier vide ou image tronquée")
    buf = np.memmap(path, dtype="<f4", mode="r", offset=HEADER.size, shape=(n, ny, w, h // ny, 2))
    # Each rank writes x first, then y. A row of ranks spans the global width.
    return buf.transpose(0, 2, 1, 3, 4).reshape(n, w, h, 2)


def compare(ref, candidate, csv_file=None, atol=ATOL):
    a, b = fields(ref), fields(candidate)
    if a.shape != b.shape:
        raise ValueError(f"Dimensions ou nombre d’images différents : {a.shape} / {b.shape}")
    rows = []
    for i, (x, y) in enumerate(zip(a, b)):
        if not (np.isfinite(x).all() and np.isfinite(y).all()):
            raise ValueError(f"Valeur non finie à l’image {i}")
        delta = np.abs(np.subtract(x, y, dtype=np.float64))
        dv, drho = delta.max(axis=(0, 1))
        rows.append((i, float(dv), float(drho), int(np.any(delta > atol, axis=2).sum())))
    if csv_file:
        writer = csv.writer(csv_file)
        writer.writerow(["image", "max_abs_v", "max_abs_rho", "cellules_hors_tolerance"])
        writer.writerows(rows)
    print(f"{len(rows)} images de {a.shape[1]} × {a.shape[2]} • "
          f"max |Δv| = {max(r[1] for r in rows):.10g} • max |Δρ| = {max(r[2] for r in rows):.10g}")
    for i, _, _, count in rows:
        if count:
            raise ValueError(f"Premier écart à l’image {i}, {count} cellules au-delà de {atol:g}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("resultat", type=Path)
    ap.add_argument("--csv", type=Path)
    args = ap.parse_args()
    verify(REFERENCE)
    if args.csv:
        if args.csv.resolve() in (REFERENCE.resolve(), args.resultat.resolve()):
            ap.error("Choisir un fichier CSV distinct des données brutes.")
        with args.csv.open("w", newline="") as output:
            compare(REFERENCE, args.resultat, output)
    else:
        compare(REFERENCE, args.resultat)
