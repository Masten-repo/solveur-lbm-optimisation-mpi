"""Recréer les figures du rapport avec les seules données versionnées."""
from pathlib import Path
from zipfile import ZipFile
from io import BytesIO
import csv
import re

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle
from matplotlib.ticker import FuncFormatter
import numpy as np

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "resultats"
INK, BLUE, RUST, LIGHT = "#192537", "#00697b", "#af491f", "#d4dde2"
plt.rcParams.update({
    "font.family": "DejaVu Serif", "font.size": 9, "text.color": INK,
    "axes.labelcolor": INK, "axes.edgecolor": INK, "axes.linewidth": .65,
    "axes.spines.right": False, "axes.spines.top": False, "axes.titleweight": "bold",
    "axes.titlesize": 9, "axes.axisbelow": True, "grid.color": LIGHT, "grid.linewidth": .6,
    "xtick.color": INK, "ytick.color": INK, "xtick.major.size": 2.5, "ytick.major.size": 2.5,
    "xtick.labelsize": 8, "ytick.labelsize": 8, "legend.frameon": False,
    "legend.fontsize": 8.5, "svg.fonttype": "path", "svg.hashsalt": "karman",
})


def entier(x, _=None):
    return f"{x:,.0f}".replace(",", " ")


def decimal(x, _=None):
    return f"{x:.2f}".replace(".", ",")


def save(fig, filename):
    meta = {"Date": None} if filename.endswith(".svg") else {}
    fig.savefig(HERE / filename, dpi=300, bbox_inches="tight", pad_inches=.06, metadata=meta)
    plt.close(fig)
    if filename.endswith(".svg"):
        path = HERE / filename
        path.write_text(re.sub(r"[ \t]+\n", "\n", path.read_text()))


def wake():
    with np.load(DATA / "sillage.npz") as data:
        steps, speed = data["pas"], data["vitesse"]
    t, low, high = np.loadtxt(DATA / "sondes.csv", delimiter=",", skiprows=1, unpack=True)
    if speed.shape != (3, 800, 160) or not np.array_equal(t, np.arange(401)*50):
        raise ValueError("Série de champs incomplète")
    np.testing.assert_array_equal(speed[:, 179, [59, 99]],
                                  np.column_stack((low, high))[steps//50].astype("f4"))
    fig, axes = plt.subplots(3, 1, figsize=(6.6, 4.65))
    fig.subplots_adjust(hspace=.1, left=.08, right=.9, bottom=.11, top=.99)
    for i, (ax, step, field) in enumerate(zip(axes, steps, speed)):
        im = ax.imshow(field.T, origin="lower", extent=(.5, 800.5, .5, 160.5),
                       cmap="magma", vmin=0, vmax=.20, interpolation="nearest")
        ax.add_patch(Circle((100, 80), 12, fc="white", ec=INK, lw=.5))
        ax.text(.98, .86, f"Pas {entier(step)}", color="white", ha="right",
                va="center", transform=ax.transAxes)
        ax.set(yticks=[1, 80, 160], ylabel="y", xticks=[1, 100, 200, 300, 400, 500, 600, 700, 800])
        if i < 2:
            ax.tick_params(axis="x", bottom=False, labelbottom=False)
    axes[-1].set_xlabel("x (cellules)")
    axes[-1].scatter([180, 180], [60, 100], s=15, c=INK, edgecolor="white", linewidth=.9)
    cax = fig.add_axes([.92, axes[-1].get_position().y0, .016,
                        axes[0].get_position().y1 - axes[-1].get_position().y0])
    cb = fig.colorbar(im, cax=cax, ticks=np.arange(0, .21, .04), format=FuncFormatter(decimal))
    cb.set_label("Norme de la vitesse (unités du réseau)")
    save(fig, "sillage.png")

    # La page de garde et l'aperçu du dépôt gardent le rapport d'aspect du domaine.
    fig, ax = plt.subplots(figsize=(8, 1.6))
    fig.subplots_adjust(0, 0, 1, 1)
    ax.imshow(speed[-1].T, origin="lower", extent=(.5, 800.5, .5, 160.5),
              cmap="magma", vmin=0, vmax=.20, interpolation="nearest")
    ax.add_patch(Circle((100, 80), 12, fc="white", ec=INK, lw=.5))
    ax.set_axis_off()
    fig.savefig(HERE / "karman.png", dpi=200)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(6.5, 1.58))
    ax.plot(t, low, color=BLUE, lw=1.35, label="y = 60")
    ax.plot(t, high, color=RUST, lw=1.25, ls="--", label="y = 100")
    ax.set(xlim=(0, 20000), ylim=(-.004, .18), xticks=np.arange(0, 20001, 4000),
           yticks=np.arange(0, .17, .04), xlabel="Pas de temps", ylabel="Norme de la vitesse")
    ax.xaxis.set_major_formatter(FuncFormatter(entier))
    ax.yaxis.set_major_formatter(FuncFormatter(decimal))
    ax.grid(axis="y")
    ax.legend(loc="upper left", ncol=2, borderaxespad=.1)
    save(fig, "sondes.svg")
    diff = (high - low)[t >= 12000]
    print("Sondes, de 12 000 à 20 000", min(diff), max(diff),
          "changements de signe", np.sum(diff[1:] * diff[:-1] < 0))


def halos():
    fig, axes = plt.subplots(1, 3, figsize=(7, 1.94))
    fig.subplots_adjust(wspace=.16, left=.01, right=.99)
    stencil = axes[0]
    stencil.set_title("Directions D2Q9")
    stencil.set(xlim=(-1.5, 1.5), ylim=(-1.5, 1.5), aspect="equal")
    stencil.set_axis_off()
    for i, (x, y) in enumerate([(0, 0), (1, 0), (0, 1), (-1, 0), (0, -1),
                                 (1, 1), (-1, 1), (-1, -1), (1, -1)]):
        if i:
            stencil.annotate("", (.93*x, .93*y), (.12*x, .12*y),
                             arrowprops=dict(arrowstyle="-|>", color=BLUE if i < 5 else RUST, lw=1.3))
        stencil.text(1.13*x, 1.13*y, str(i), ha="center", va="center", fontsize=9)
    # Le test a deux tuiles dans chaque direction. Le rang 0 a un seul
    # voisin diagonal. La valeur de (7, 6) passe par le halo du rang 2.
    tiles, local = axes[1:]
    tiles.set_title("Découpage 2 × 2")
    tiles.set(xlim=(0, 12), ylim=(0, 10), aspect="equal")
    tiles.set_axis_off()
    for rank in range(4):
        x, y = 6 * (rank % 2), 5 * (rank // 2)
        tiles.add_patch(plt.Rectangle((x, y), 6, 5, fc="#e2eaed", ec="white", lw=2))
        tiles.text(x + 3, y + 2.5, str(rank), ha="center", va="center", weight="bold")
    for start, end, color in [((8.2, 7.5), (3.8, 7.5), BLUE), ((3, 6.7), (3, 3.3), RUST)]:
        tiles.annotate("", end, start, arrowprops=dict(arrowstyle="-|>", color=color, lw=1.6))

    local.set_title("Halo du rang 0")
    local.set(xlim=(0, 8), ylim=(0, 7), aspect="equal")
    local.set_axis_off()
    for x in range(8):
        for y in range(7):
            color = "#e2eaed"
            if x == 0 or y == 0:
                color = "white"  # Bords physiques
            elif (x, y) == (7, 6):
                color = INK
            elif x == 7:
                color = BLUE
            elif y == 6:
                color = RUST
            local.add_patch(plt.Rectangle((x, y), 1, 1, fc=color, ec="white", lw=1))
    local.add_patch(plt.Rectangle((0, 0), 8, 7, fill=False, ec=INK, lw=.7, clip_on=False))
    local.text(4, 3.5, "6 × 5", ha="center", va="center")
    for x, y, label in [(7.5, 3.5, "1"), (3.5, 6.5, "2"), (7.5, 6.5, "3")]:
        local.text(x, y, label, fontsize=8, color="white", ha="center", va="center")
    local.annotate("", (6.28, 5.28), (7.22, 6.22),
                   arrowprops=dict(arrowstyle="-|>", color=INK, lw=1.25, shrinkA=0, shrinkB=0))
    save(fig, "halos.svg")


def errors():
    x, column = np.loadtxt(DATA / "entree.csv", delimiter=",", skiprows=1, unpack=True)
    with ZipFile(DATA / "validation.zip") as validation, ZipFile(DATA / "mesures.zip") as runs:
        old = np.loadtxt(BytesIO(validation.read("avant.csv")), delimiter=",", skiprows=1)
        new = np.loadtxt(BytesIO(runs.read("controle-soa-1-1.csv")), delimiter=",", skiprows=1)
        failures = re.findall(rb"incorrect for frame (\d+)", validation.read("avant.log"))
    if old[1, 3] != sum(column) or np.any(new[:, 3]) or len(failures) != 18:
        raise ValueError("Vérifier le contrôle court")
    print("Pas 50", sum(column), "cellules hors tolérance jusqu’à x =", x[column > 0].max())
    fig, (a, b) = plt.subplots(1, 2, figsize=(6.8, 2.1), gridspec_kw={"width_ratios": [1, 1.45]})
    fig.subplots_adjust(wspace=.47)
    a.bar(x[:50], column[:50], width=1, color=RUST)
    a.set(xlim=(.5, 50.5), ylim=(0, 175), xticks=[1, 10, 20, 30, 40, 50],
          yticks=[0, 40, 80, 120, 160], ylabel="Cellules hors tolérance", xlabel="Colonne x")
    a.set_title("Au pas 50, avant correction", loc="left")
    a.grid(axis="y")
    b.plot(old[:, 0]*50, old[:, 3], ".-", color=RUST, label="Avant", lw=1.4)
    b.plot(new[:, 0]*50, new[:, 3], color=BLUE, marker=".", lw=1.4, label="Après")
    b.set(xlim=(-10, 1010), ylim=(-5000, 105000), xticks=[0, 200, 400, 600, 800, 1000],
          yticks=np.arange(0, 100001, 25000), xlabel="Pas de temps")
    b.yaxis.set_major_formatter(FuncFormatter(entier))
    b.set_title("Sur les 128 000 cellules", loc="left")
    b.grid(axis="y")
    b.legend(loc="upper left", borderaxespad=0, ncol=2)
    first = int(failures[0])
    b.annotate("Premier échec du\nchecksum au pas 150", xy=(50*first, old[first, 3]),
               xytext=(410, 14500), fontsize=7.6, arrowprops=dict(arrowstyle="->", color=INK, lw=.8))
    save(fig, "diagnostic.svg")


def performance():
    with (DATA / "essais.csv").open(newline="") as stream:
        samples = list(csv.DictReader(stream))
    series = {}
    with ZipFile(DATA / "mesures.zip") as runs:
        for row in samples:
            text = runs.read(row["journal"]).decode()
            time = float(re.search(r"seconds_max=([\d.]+)", text)[1])
            key = row["version"], int(row["mpi"]), int(row["omp"])
            block = int(row["bloc"])
            if abs(128/time - float(row["MLUPS"])) > 1e-6 or float(row["secondes_max"]) != time:
                raise ValueError(row)
            series.setdefault(key, {})[block] = 128/time
    blocks = range(1, 6)
    if len(samples) != 25 or any(set(values) != set(blocks) for values in series.values()):
        raise ValueError("Les cinq blocs doivent être complets")
    values = {k: np.array([v[b] for b in blocks]) for k, v in series.items()}
    fig, axes = plt.subplots(1, 2, figsize=(6.9, 2.15), gridspec_kw={"width_ratios": [1, 1.35]})
    fig.subplots_adjust(wspace=.45)
    for ax, title, keys, limits, ticks in [
        (axes[0], "Un cœur", [("aos", 1, 1), ("soa", 1, 1)], (10.5, 16.5), [11, 12, 13, 14, 15, 16]),
        (axes[1], "Huit cœurs", [("soa", 1, 8), ("soa", 4, 2), ("soa", 8, 1)], (82, 106), [84, 88, 92, 96, 100, 104])
    ]:
        ax.set_title(title, loc="left")
        labels = []
        for j, key in enumerate(keys):
            v = values[key]
            labels.append(("AoS" if key[0] == "aos" else "SoA") + f"  {key[1]} × {key[2]}")
            ax.plot([v.min(), v.max()], [j, j], color=INK, lw=1.3, zorder=2)
            ax.scatter(v, j + np.array([-.32, -.21, -.10, .12, .23]), facecolor="white", edgecolor=BLUE, s=22, zorder=3)
            ax.scatter(np.median(v), j, c=INK, marker="D", s=22, zorder=4)
        ax.set(ylim=(len(keys)-.55, -.45), yticks=range(len(keys)), yticklabels=labels,
               xlim=limits, xticks=ticks, xlabel="Débit (MLUPS)")
        ax.tick_params(axis="y", length=0)
        ax.grid(axis="x")
    save(fig, "debit-ryzen.svg")

    delta = 100 * (values["soa", 8, 1]/values["soa", 4, 2] - 1)
    print("8 × 1 par rapport à 4 × 2 (%)", delta, "médiane", np.median(delta))
    fig, ax = plt.subplots(figsize=(6.35, 1.90))
    ax.axvline(0, color=INK, lw=.9)
    ax.barh(list(blocks), delta, height=.54, color=[BLUE if v > 0 else RUST for v in delta])
    for i, v in enumerate(delta, 1):
        ax.text(v + np.sign(v)*.23, i, f"{v:+.2f} %".replace(".", ",").replace("-", "−"),
                va="center", ha="left" if v > 0 else "right", fontsize=8.5)
    ax.set(yticks=list(blocks), yticklabels=[f"Bloc {b}" for b in blocks], ylim=(5.6, .35),
           xlim=(-7.2, 14.5), xticks=range(-6, 15, 2), xlabel="Écart de débit du 8 × 1 par rapport au 4 × 2 (%)")
    ax.grid(axis="x")
    ax.tick_params(axis="y", length=0)
    ax.spines["left"].set_visible(False)
    save(fig, "blocs.svg")


if __name__ == "__main__":
    wake()
    halos()
    errors()
    performance()
