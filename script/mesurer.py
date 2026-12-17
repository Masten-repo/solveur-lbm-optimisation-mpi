"""Rejeu local Open MPI, 5 blocs tournants sur huit cœurs physiques de l’ASUS."""
import csv
from datetime import datetime
import os
from pathlib import Path
import re
import shlex
import subprocess as sp
import tempfile

from reference import ROOT, REFERENCE, verify
from verifier import compare

CASES = [("aos", 1, 1), ("soa", 1, 1), ("soa", 1, 8), ("soa", 4, 2), ("soa", 8, 1)]


def power():
    if Path("/sys/class/power_supply/ADP0/online").read_text().strip() != "1":
        raise RuntimeError("Secteur requis pour reproduire la série ASUS")
    if Path("/sys/firmware/acpi/platform_profile").read_text().strip() != "performance":
        raise RuntimeError("Le profil de la plateforme a changé")


def command(args, log, cwd, env=None):
    with log.open("w") as out:
        print(shlex.join(map(str, args)), file=out, flush=True)
        sp.run(args, cwd=cwd, env=env, stdout=out, stderr=sp.STDOUT, check=True, timeout=180)
    return log.read_text()


def prepare_aos(folder):
    # Snapshot before SoA, with the artificial one-second delay already disabled.
    folder.mkdir()
    raw = sp.check_output(["git", "archive", "aefd439", "src", "include", "cmake", "CMakeLists.txt"], cwd=ROOT)
    sp.run(["tar", "-xf", "-"], cwd=folder, input=raw, check=True)
    main = folder / "src/bin/main.cpp"
    code = main.read_text()
    i = code.index("    if (rank == RANK_MASTER)", code.index("for (ssize_t i = 1; i <= ITERATIONS;"))
    # Disable per-step progress reports and export the original unrounded clock.
    code = code[:i] + code[code.index("    // Compute special actions", i):]
    code = code.replace('    fprintf(stderr, "FOM:', '    printf("seconds_max=%.9f\\n", elapsed_time);\n    fprintf(stderr, "FOM:')
    main.write_text(code)
    command(["cmake", "-S", ".", "-B", "b", "-DCMAKE_CXX_FLAGS=-O3 -march=native -std=gnu++17"],
            folder.parent / "aos-cmake.log", folder)
    command(["cmake", "--build", "b", "-j4", "-t", "top.lbm-exe"], folder.parent / "aos-build.log", folder)
    return folder / "b/top.lbm-exe"


def main():
    power()
    verify(REFERENCE)
    folder = ROOT / "build" / ("mesures-" + datetime.now().strftime("%Y%m%d-%H%M%S"))
    folder.mkdir()
    print(folder, flush=True)
    for name, args in [("machine", ["lscpu"]), ("compilateur", ["c++", "--version"]),
                       ("revision", ["git", "rev-parse", "HEAD"]), ("mpi", ["mpirun", "--version"]),
                       ("noyau", ["uname", "-a"])]:
        command(args, folder / (name + ".log"), ROOT)
    aos = prepare_aos(folder / "source")
    soa = ROOT / "build/top.lbm-exe"
    command(["sha256sum", aos, soa, ROOT / "build/lib/libtop.lbm-lib.so"], folder / "binaires.log", ROOT)
    txt = (ROOT / "config.txt").read_text()
    if not re.search(r"iterations\s*= 1000\n", txt) or "800" not in txt or "160" not in txt:
        raise ValueError("configuration attendue : 800 × 160 × 1 000")
    (folder / "controle.txt").write_text(txt)
    # The legacy main always opens a file. With interval > 1000 only frame
    # zero is written, before timing. Use the same input for both versions.
    (folder / "mesure.txt").write_text(re.sub(r"write_interval\s*= 50\n", "write_interval = 1001\n", txt))

    def run(case, log, config):
        model, ranks, threads = case
        env = dict(os.environ, OMP_NUM_THREADS=str(threads), OMP_PLACES="cores",
                   OMP_PROC_BIND="close", OMP_DYNAMIC="FALSE")
        return command(["mpirun", "-np", str(ranks), "--map-by", f"slot:PE={threads}",
                        "--bind-to", "core", "--report-bindings",
                        aos if model == "aos" else soa, config], folder / log, folder, env)

    # Check the measured executables against the matching 21 frames before timing.
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        ref = Path(tmp) / "prefix.raw"
        with REFERENCE.open("rb") as f:
            ref.write_bytes(f.read(16 + 21 * 800 * 160 * 8))
        for case in CASES:
            name = "controle-%s-%d-%d" % case
            run(case, name + ".log", "controle.txt")
            with (folder / (name + ".csv")).open("w", newline="") as stream:
                compare(ref, folder / "results.raw", stream)
    with (folder / "essais.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["bloc", "position", "version", "mpi", "omp", "secondes_max", "MLUPS", "journal"])
        for i in range(len(CASES)):
            for j, case in enumerate(CASES[i:] + CASES[:i]):
                power()
                log = f"bloc-{i+1}-{j+1}.log"
                text = run(case, log, "mesure.txt")
                power()
                t = float(re.search(r"seconds_max=([0-9.]+)", text)[1])
                throughput = 128.0 / t
                printed = float(re.search(r"FOM: +([0-9.]+)", text)[1])
                if abs(throughput - printed) > (0.0051 if case[0] == "aos" else 0.000001):
                    raise ValueError(log)
                if (folder / "results.raw").stat().st_size != 16 + 800 * 160 * 8:
                    raise ValueError("Sortie supplémentaire dans la fenêtre chronométrée")
                writer.writerow([i+1, j+1, *case, t, throughput, log])
                stream.flush()
                print(i+1, j+1, case, round(throughput, 3), flush=True)


if __name__ == "__main__":
    main()
