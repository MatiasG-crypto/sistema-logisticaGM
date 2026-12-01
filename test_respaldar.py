import hashlib
import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
AQUI = Path(__file__).resolve().parent
REAL = AQUI / "logistica.db"


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else None


class TestRespaldar(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.addCleanup(self.t.cleanup)
        self.dir = Path(self.t.name)
        self.db = self.dir / "origen.db"
        self.out = self.dir / "respaldos"
        self.sha_real = sha(REAL)
        self.tenia_dir = (AQUI / "respaldos").exists()
        c = sqlite3.connect(self.db)
        c.execute("CREATE TABLE t(x)")
        c.executemany("INSERT INTO t VALUES(?)", [(1,), (2,), (3,)])
        c.commit()
        c.close()

    def tearDown(self):
        self.assertEqual(sha(REAL), self.sha_real)
        self.assertEqual((AQUI / "respaldos").exists(), self.tenia_dir)

    def run_r(self, db=None):
        env = dict(os.environ, LOGISTICA_DB=str(db or self.db), RESPALDOS_DIR=str(self.out))
        return subprocess.run([sys.executable, str(AQUI / "respaldar.py")],
                              env=env, capture_output=True, text=True)

    def nombres(self):
        return sorted(p.name for p in self.out.iterdir()) if self.out.exists() else []

    def test_contenido_igual(self):
        r = self.run_r()
        self.assertEqual(r.returncode, 0, r.stderr)
        (f,) = self.nombres()
        c = sqlite3.connect(self.out / f)
        self.assertEqual(c.execute("SELECT x FROM t ORDER BY x").fetchall(), [(1,), (2,), (3,)])
        c.close()

    def test_origen_inexistente(self):
        r = self.run_r(self.dir / "no_existe.db")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("No existe", r.stderr)
        self.assertFalse((self.dir / "no_existe.db").exists())
        self.assertEqual(self.nombres(), [])

    def test_origen_corrupto_no_publica_ni_poda(self):
        self.out.mkdir()
        previos = [f"logistica-20200101-{i:06d}.db" for i in range(31)]
        for n in previos:
            (self.out / n).write_bytes(b"x")
        mal = self.dir / "mal.db"
        mal.write_bytes(b"esto no es sqlite" * 100)
        r = self.run_r(mal)
        self.assertNotEqual(r.returncode, 0)
        self.assertEqual(self.nombres(), previos)

    def test_retencion_no_toca_otros_archivos(self):
        self.out.mkdir()
        previos = [f"logistica-20200101-{i:06d}.db" for i in range(32)]
        otros = ["notas.txt", "logistica-2020.db", "logistica-20200101-000000.db.bak", "x.db"]
        for n in previos + otros:
            (self.out / n).write_bytes(b"x")
        self.assertEqual(self.run_r().returncode, 0)
        nom = self.nombres()
        coinciden = [n for n in nom if n.startswith("logistica-2") and n.endswith(".db") and len(n) == 28]
        self.assertEqual(len(coinciden), 30)
        self.assertNotIn(previos[0], nom)
        for n in otros:
            self.assertIn(n, nom)


if __name__ == "__main__":
    unittest.main()
