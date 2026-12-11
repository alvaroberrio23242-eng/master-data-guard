"""Acceso a SQLite, parametros y auditoria."""
import json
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
CREATE TABLE IF NOT EXISTS parametros (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tipo TEXT NOT NULL,
    codigo TEXT NOT NULL,
    descripcion TEXT NOT NULL DEFAULT '',
    activo INTEGER NOT NULL DEFAULT 1,
    UNIQUE (tipo, codigo)
);
CREATE TABLE IF NOT EXISTS auditoria (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    entidad TEXT NOT NULL,
    entidad_id INTEGER NOT NULL,
    accion TEXT NOT NULL,
    usuario TEXT NOT NULL,
    cambios TEXT NOT NULL,
    fecha TEXT NOT NULL
);
"""

SEMILLA = {
    "PAIS": ["CO", "MX", "PE", "EC", "CL", "AR", "BR", "US"],
    "CONDICION_PAGO": ["CONTADO", "15D", "30D", "60D"],
}
TIPOS = tuple(SEMILLA)


def conectar(ruta):
    con = sqlite3.connect(ruta)
    con.row_factory = sqlite3.Row
    return con


def iniciar(ruta):
    con = conectar(ruta)
    try:
        con.executescript(ESQUEMA)
        for tipo, codigos in SEMILLA.items():
            for codigo in codigos:
                con.execute(
                    "INSERT OR IGNORE INTO parametros (tipo, codigo, descripcion) VALUES (?, ?, ?)",
                    (tipo, codigo, codigo),
                )
        con.commit()
    finally:
        con.close()


def ahora():
    return datetime.now(UTC).isoformat(timespec="seconds")


def parametros_activos(con):
    """Devuelve {'pais': {...}, 'condicion_pago': {...}} con los codigos activos."""
    filas = con.execute("SELECT tipo, codigo FROM parametros WHERE activo = 1").fetchall()
    res = {"pais": set(), "condicion_pago": set()}
    for f in filas:
        res[f["tipo"].lower()].add(f["codigo"])
    return res


def registrar(con, entidad, entidad_id, accion, usuario, cambios):
    """Anota un cambio en auditoria. No hace commit: lo hace quien llama."""
    con.execute(
        "INSERT INTO auditoria (entidad, entidad_id, accion, usuario, cambios, fecha)"
        " VALUES (?, ?, ?, ?, ?, ?)",
        (entidad, entidad_id, accion, usuario, json.dumps(cambios, ensure_ascii=False), ahora()),
    )