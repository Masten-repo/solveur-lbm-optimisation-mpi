"""Isoler le changement de propagation sur les 21 premières sorties de TOP-26."""
import csv
import os
from pathlib import Path
import shlex
import subprocess as sp
from tempfile import mkdtemp

import numpy as np

from reference import REFERENCE, ROOT, digest, verify
from verifier import ATOL, fields

AVANT = "c3af033b393110c02ff14cf3d6b45f3b64d5fcb6"
APRES = "e0d2bab5908417cb6adc15bfcb0bdab11ba345ff"


def git(*args):
    return sp.check_output(["git", *args], cwd=ROOT)


def calcul(dossier, variante, revision):
    essai = dossier / variante
    essai.mkdir()
    archive = git("archive", revision, "src", "include", "cmake", "CMakeLists.txt")
    sp.run(["tar", "-xf", "-"], cwd=essai, input=archive, check=True)
    if variante == "propagation":
        # Dans les deux révisions, propagation est la dernière fonction du fichier.
        path = essai / "src/lbm/physics.cpp"
        ancien = path.read_text()
        nouveau = git("show", APRES + ":src/lbm/physics.cpp").decode()
        debut = "void propagation("
        code = ("#include <algorithm>\n" + ancien[:ancien.index(debut)]
                + nouveau[nouveau.index(debut):])
        path.write_text(code)
        # L'ancien fichier n'a pas de retour à la ligne final.
        diff = sp.run(["git", "diff", "--no-index", "avant/src/lbm/physics.cpp",
                       "propagation/src/lbm/physics.cpp"], cwd=dossier, stdout=sp.PIPE)
        if diff.returncode != 1:
            raise RuntimeError("Différence de propagation absente ou illisible")
        (dossier / "propagation.diff").write_bytes(diff.stdout)

    env = dict(os.environ, OMP_NUM_THREADS="1", OMP_DYNAMIC="FALSE")
    with (dossier / f"{variante}.log").open("w") as log:
        print(revision, "OMP_NUM_THREADS=1 OMP_DYNAMIC=FALSE", file=log)
        for cmd in (["cmake", "-S", ".", "-B", "b"],
                    ["cmake", "--build", "b", "-j4", "-t", "top.lbm-exe", "top.display"],
                    ["mpirun", "-np", "1", "b/top.lbm-exe", "../config.txt"]):
            print(shlex.join(cmd), file=log, flush=True)
            sp.run(cmd, cwd=essai, env=env, stdout=log, stderr=sp.STDOUT, check=True, timeout=180)
    return essai / "results.raw"


def main():
    verify(REFERENCE)
    (ROOT / "build").mkdir(exist_ok=True)
    dossier = Path(mkdtemp(dir=ROOT / "build", prefix="propagation-"))
    print(dossier, flush=True)
    (dossier / "config.txt").write_bytes(git("show", APRES + ":config.txt"))
    fichiers = {"reference": REFERENCE}
    for nom, revision in [("avant", AVANT), ("propagation", AVANT), ("apres", APRES)]:
        fichiers[nom] = calcul(dossier, nom, revision)
    (dossier / "empreintes.txt").write_text("".join(
        f"{digest(f)}  {nom}\n" for nom, f in fichiers.items()))
    images = {nom: fields(f) for nom, f in fichiers.items()}
    for nom, champ in images.items():
        n = 401 if nom == "reference" else 21
        if champ.shape != (n, 800, 160, 2) or not np.isfinite(champ[:21]).all():
            raise ValueError(f"Série invalide pour {nom}")
    display = dossier / "apres/b/top.display"
    erreurs = dict.fromkeys(fichiers, 0)
    with (dossier / "propagation.csv").open("w", newline="") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(["pas", "version", "somme", "checksum", "max_abs_v", "max_abs_rho",
                         "cellules_hors_tolerance"])
        for i in range(21):
            for nom, champ in images.items():
                # top.display additionne les deux FP32 puis accumule en double.
                valeurs = champ[i, :, :, 0] + champ[i, :, :, 1]
                somme = np.cumsum(valeurs.ravel(), dtype=np.float64)[-1]
                checksum = sp.check_output([display, "--checksum", fichiers[nom], str(i)],
                                           text=True).strip()
                delta = np.abs(np.subtract(champ[i], images["reference"][i], dtype=np.float64))
                if nom == "reference":
                    temoin = checksum
                if checksum != temoin or np.any(delta > ATOL):
                    erreurs[nom] += 1
                writer.writerow([50*i, nom, f"{somme:.9f}", checksum, *delta.max(axis=(0, 1)),
                                 np.any(delta > ATOL, axis=2).sum()])
    print("Images en échec au checksum ou au contrôle local", erreurs)
    if not erreurs["avant"] or erreurs["propagation"] or erreurs["apres"]:
        raise ValueError("Le résultat du contrôle de propagation a changé")
    if digest(fichiers["propagation"]) != digest(fichiers["apres"]):
        raise ValueError("Les fichiers de la variante isolée et du solveur corrigé diffèrent")
    print("Les deux fichiers corrigés sont identiques.")


if __name__ == "__main__":
    main()
