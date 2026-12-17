"""Recalcul des débits et des rapports de débits appariés par bloc."""
import csv
from pathlib import Path
from statistics import median
import sys


def describe(values):
    return f"{median(values):.3f} [{min(values):.3f} – {max(values):.3f}]"


def main(file):
    groups = {}
    with file.open(newline="") as f:
        for row in csv.DictReader(f):
            key = row["version"], int(row["mpi"]), int(row["omp"])
            block = int(row["bloc"])
            times = groups.setdefault(key, {})
            t = float(row["secondes_max"])
            if block in times or t <= 0 or not abs(float(row["MLUPS"]) - 128 / t) < 1e-6:
                raise ValueError(row)
            times[block] = t
    if len(groups) != 5 or any(set(g) != set(range(1, 6)) for g in groups.values()):
        raise ValueError("Série incomplète")
    base = groups["aos", 1, 1]
    serial = groups["soa", 1, 1]
    print("version MPI OMP | secondes | MLUPS | rapport à AoS 1×1 | rapport à SoA 1×1")
    for (model, mpi, omp), times in groups.items():
        print(model, mpi, omp, "|", describe(times.values()), "|", describe([128 / t for t in times.values()]),
              "|", describe([base[b] / t for b, t in times.items()]),
              "|", describe([serial[b] / t for b, t in times.items()]))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
