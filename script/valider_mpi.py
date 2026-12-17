"""Rejouer les trois configurations complètes et vérifier les champs dans l’ordre global."""
from argparse import ArgumentParser
from datetime import datetime
import hashlib
import os
from pathlib import Path
import shlex
import subprocess
import sys

from reference import REFERENCE, ROOT, digest, verify
from verifier import compare, fields


def global_hash(path):
    stream = hashlib.sha256()
    for frame in fields(path):
        stream.update(frame.tobytes())
    return stream.hexdigest()


def run(command, cwd, env, log):
    with (cwd / log).open("w") as out:
        print(shlex.join(map(str, command)), file=out, flush=True)
        subprocess.run(command, cwd=cwd, env=env, stdout=out, stderr=subprocess.STDOUT, check=True)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--garder-tout", action="store_true", help="Conserver les trois fichiers raw")
    args = parser.parse_args()
    verify(REFERENCE)
    folder = ROOT / "build" / ("validation-" + datetime.now().strftime("%Y%m%d-%H%M%S"))
    folder.mkdir()
    print(folder, flush=True)
    first_hash = None
    with (folder / "equivalence.txt").open("w") as log:
        for ranks, threads in [(4, 2), (8, 1), (1, 4)]:
            work = folder / f"{ranks}.{threads}"
            work.mkdir()
            env = dict(os.environ, OMP_NUM_THREADS=str(threads), OMP_PLACES="cores", OMP_PROC_BIND="close",
                       OMP_DYNAMIC="FALSE", PYTHONPATH=str(ROOT / "src"))
            run(["mpirun", "-np", str(ranks), "--map-by", f"slot:PE={threads}", "--bind-to", "core",
                 ROOT / "build/top.lbm-exe", ROOT / "config-reference.txt"], work, env, "run.log")
            result = work / "results.raw"
            run([sys.executable, "-m", "lbm_viz", "--check", REFERENCE, result, "--display-bin-path",
                 ROOT / "build/top.display", "-j", "4"], work, env, "verification.log")
            with (work / "comparaison.csv").open("w", newline="") as stream:
                compare(REFERENCE, result, stream)
            (work / "empreinte.txt").write_text(f"{digest(result)}  results.raw\n")
            fingerprint = global_hash(result)
            print(work.name, len(fields(result)), fingerprint, file=log, flush=True)
            if first_hash is None:
                first_hash = fingerprint
            elif fingerprint != first_hash:
                raise ValueError(f"{work.name} : champs différents entre configurations MPI")
            elif not args.garder_tout:
                # Only discard duplicate fields generated in this new run.
                result.unlink()


if __name__ == "__main__":
    main()
