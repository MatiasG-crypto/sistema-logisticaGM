"""Respaldo consistente (en linea) de la base SQLite del sistema.

Uso: python respaldar.py
Variables opcionales: LOGISTICA_DB (base origen), RESPALDOS_DIR (destino).
Por defecto: logistica.db junto al script -> respaldos/ junto al script.
Se conservan los 30 respaldos mas recientes (logistica-AAAAMMDD-HHMMSS.db).

RESTAURAR:
  1. Detener el servidor.
  2. Copiar el respaldo elegido sobre logistica.db.
  3. Borrar logistica.db-wal y logistica.db-shm si existen.
  4. Iniciar el servidor.
"""
import os
import re
import sqlite3
import sys
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
PATRON = re.compile(r"^logistica-\d{8}-\d{6}\.db$")
CONSERVAR = 30


def respaldar(origen, destino):
    if not origen.is_file():
        raise RuntimeError(f"No existe la base de datos de origen: {origen}")
    destino.mkdir(parents=True, exist_ok=True)
    final = destino / time.strftime("logistica-%Y%m%d-%H%M%S.db")
    tmp = final.with_name(final.name + ".tmp")
    try:
        src = sqlite3.connect(origen.as_uri() + "?mode=ro", uri=True)
        dst = sqlite3.connect(tmp)
        try:
            src.backup(dst)
            dst.execute("PRAGMA journal_mode=DELETE")  # la copia no deja -wal/-shm
        finally:
            src.close()
            dst.close()
        chk = sqlite3.connect(tmp)
        try:
            res = chk.execute("PRAGMA integrity_check").fetchone()[0]
        finally:
            chk.close()
        if res != "ok":
            raise RuntimeError(f"La verificacion de integridad fallo: {res}")
        os.replace(tmp, final)
    except sqlite3.Error as e:
        raise RuntimeError(f"Error de SQLite al respaldar: {e}")
    finally:
        if tmp.exists():
            tmp.unlink()
    # Solo se poda tras un respaldo exitoso y solo nombres que cumplen el patron.
    viejos = sorted(p for p in destino.iterdir() if PATRON.match(p.name))[:-CONSERVAR]
    for p in viejos:
        p.unlink()
    return final


def main():
    origen = Path(os.environ.get("LOGISTICA_DB") or AQUI / "logistica.db").resolve()
    destino = Path(os.environ.get("RESPALDOS_DIR") or AQUI / "respaldos")
    try:
        print(f"Respaldo creado: {respaldar(origen, destino)}")
    except (RuntimeError, OSError) as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
