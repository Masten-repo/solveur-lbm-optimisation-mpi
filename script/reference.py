"""Récupérer la référence authentifiée du projet TOP-26 sans écraser un résultat local."""
from hashlib import sha256
from pathlib import Path
import tempfile
from urllib.request import urlopen

REVISION = "14e72da37c895e63148754b36c3c5e7f7dcc0072"
URL = f"https://media.githubusercontent.com/media/dssgabriel/TOP-26/{REVISION}/project/ref_results.raw"
SHA256 = "1699edbaf1963351d485751094f6dd5891023fa2110b9435352336f187af8221"
SIZE = 410_624_016
ROOT = Path(__file__).resolve().parents[1]
REFERENCE = ROOT / "ref_results.raw"
POINTER = f"version https://git-lfs.github.com/spec/v1\noid sha256:{SHA256}\nsize {SIZE}\n".encode()


def digest(path):
    h = sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def verify(path):
    if path.stat().st_size != SIZE or digest(path) != SHA256:
        raise ValueError(f"{path} ne correspond pas à la référence TOP-26.")


def fetch():
    if REFERENCE.exists():
        if REFERENCE.stat().st_size != len(POINTER) or REFERENCE.read_bytes() != POINTER:
            verify(REFERENCE)
            return
    print(f"Téléchargement de {URL}")
    with tempfile.TemporaryDirectory(dir=ROOT) as folder:
        tmp = Path(folder) / "reference.part"
        with urlopen(URL, timeout=90) as response, tmp.open("wb") as out:
            for chunk in iter(lambda: response.read(1024 * 1024), b""):
                out.write(chunk)
        verify(tmp)
        tmp.replace(REFERENCE)


if __name__ == "__main__":
    fetch()
    print(f"Référence vérifiée • {SIZE} octets • SHA-256 {SHA256}")
