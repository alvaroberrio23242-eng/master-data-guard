"""Acceso a SQLite."""
import sqlite3
from datetime import UTC, datetime

ESQUEMA = """
CREATE TABLE IF NOT EXISTS proveedores (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nit TEXT NOT NULL,
    pais TEXT NOT NULL,
    razon_social TEXT NOT NULL,
    email TEXT,
    condicion_pago TEXT NOT NULL,
    estado TEXT NOT NULL DEFAULT 'ACTIVO',
    creado_en TEXT NOT NULL,
    actualizado_en TEXT NOT NULL,
    UNIQUE (nit, pais)
);
"""


def conectar(ruta):
    con = sqlite3.connect(ruta)
    con.row_factory = sqlite3.Row
    return con


def iniciar(ruta):
    con = conectar(ruta)
    try:
        con.executescript(ESQUEMA)
        con.commit()
    finally:
        con.close()


def ahora():
    return datetime.now(UTC).isoformat(timespec="seconds")