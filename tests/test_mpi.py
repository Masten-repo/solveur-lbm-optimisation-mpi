"""Small end-to-end non-regression checks. No external reference or network needed."""
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "script"))
from verifier import compare, fields

BIN = Path(os.environ.get("LBM_BUILD", ROOT / "build")).resolve()


def run(cwd, ranks, threads, height, output=True, width=48):
    (cwd / "config.txt").write_text(
        f"iterations = 48\nwidth = {width}\nheight = {height}\n"
        "obstacle_x = 24\nobstacle_y = 11\nobstacle_r = 3\nreynolds = 30\n"
        "inflow_max_velocity = 0.1\nwrite_interval = 4\n"
        + ("output_filename = mesh.raw\n" if output else "")
    )
    env = dict(os.environ, OMP_NUM_THREADS=str(threads), OMP_DYNAMIC="FALSE",
               OMPI_MCA_rmaps_base_oversubscribe="1")
    return subprocess.run(
        [os.environ.get("MPIEXEC", "mpirun"), "-np", str(ranks), BIN / "top.lbm-exe", "config.txt"],
        cwd=cwd, env=env, text=True, capture_output=True, timeout=60
    )


class ParallelTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name)

    def test_partitions(self):
        # A non-centred obstacle crosses x and/or y interfaces. Diagonals
        # are exercised by the 2 x 2 partition, including the last column.
        for height, ranks, threads, tiles in [
            (24, 2, 2, "1 x 2"), (23, 2, 1, "2 x 1"), (22, 4, 1, "2 x 2"),
            (24, 1, 4, "1 x 1")
        ]:
            with self.subTest(tiles=tiles):
                base = run(self.work, 1, 1, height)
                self.assertEqual(base.returncode, 0, base.stderr)
                ref = (self.work / "mesh.raw").replace(self.work / "ref.raw")
                res = run(self.work, ranks, threads, height)
                self.assertEqual(res.returncode, 0, res.stderr)
                self.assertIn(f"MPI tiles: {tiles}", res.stdout)
                self.assertEqual(fields(ref).shape, (13, 48, height, 2))
                compare(ref, self.work / "mesh.raw", atol=0)
                secs = float(re.search(r"seconds_max=([0-9.]+)", res.stdout)[1])
                mlups = float(re.search(r"FOM: +([0-9.]+)", res.stderr)[1])
                self.assertAlmostEqual(mlups * secs * 1e6, 48 * height * 48, delta=1)

    def test_no_file(self):
        res = run(self.work, 2, 1, 24, output=False)
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("output=off", res.stdout)
        self.assertFalse((self.work / "mesh.raw").exists())

    def test_unequal_partition(self):
        res = run(self.work, 2, 1, 23, width=47)
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("Cannot divide", res.stderr)

    def test_bad_output(self):
        ref = self.work / "ref.raw"
        output = self.work / "mesh.raw"
        header = struct.pack("<4I", 0x12345, 2, 2, 1)
        frame = struct.pack("<ff", 0, 1) * 4
        ref.write_bytes(header + 2 * frame)
        # Shorter but well-formed file, incomplete frame, NaN and a
        # different spatial field giving the same global checksum.
        for payload in (frame, (frame * 2)[:-1], struct.pack("<f", float("nan")) + (frame * 2)[4:],
                        struct.pack("<ff", 0.5, 0.5) + (frame * 2)[8:]):
            output.write_bytes(header + payload)
            with self.assertRaises(ValueError):
                compare(ref, output)
        for payload in (frame, (frame * 2)[:-1]):
            output.write_bytes(header + payload)
            cmd = [sys.executable, "-m", "lbm_viz", "--check", ref, output,
                   "--display-bin-path", BIN / "top.display"]
            res = subprocess.run(cmd, env=dict(os.environ, PYTHONPATH=str(ROOT / "src")),
                                 capture_output=True, text=True, timeout=20)
            self.assertNotEqual(res.returncode, 0)
            self.assertNotIn("ModuleNotFoundError", res.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
