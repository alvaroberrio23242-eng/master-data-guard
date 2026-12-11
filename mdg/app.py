"""API de proveedores (paso 1: CRUD + validaciones)."""
import sqlite3

from flask import Flask, jsonify, request

from mdg import db
from mdg.validators import validar_proveedor

SELECT_UNO = "SELECT * FROM proveedores WHERE id = ?"
DUPLICADO = {"errors": {"nit": "ya existe un proveedor con ese nit y pais"}}


def create_app(ruta_db="mdg.sqlite3"):
    app = Flask(__name__)
    app.config["RUTA_DB"] = ruta_db
    db.iniciar(ruta_db)

    def abrir():
        return db.conectar(app.config["RUTA_DB"])

    @app.get("/health")
    def health():
        return jsonify({"status": "ok"})

    @app.get("/api/suppliers")
    def listar():
        con = abrir()
        try:
            filas = con.execute("SELECT * FROM proveedores ORDER BY id").fetchall()
        finally:
            con.close()
        return jsonify({"suppliers": [dict(f) for f in filas]})

    @app.get("/api/suppliers/<int:sid>")
    def obtener(sid):
        con = abrir()
        try:
            fila = con.execute(SELECT_UNO, (sid,)).fetchone()
        finally:
            con.close()
        if fila is None:
            return jsonify({"errors": {"id": "proveedor no encontrado"}}), 404
        return jsonify(dict(fila))

    @app.post("/api/suppliers")
    def crear():
        limpio, errores = validar_proveedor(request.get_json(silent=True))
        if errores:
            return jsonify({"errors": errores}), 400
        ts = db.ahora()
        con = abrir()
        try:
            try:
                cur = con.execute(
                    "INSERT INTO proveedores (nit, pais, razon_social, email, condicion_pago,"
                    " estado, creado_en, actualizado_en) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (limpio["nit"], limpio["pais"], limpio["razon_social"], limpio["email"],
                     limpio["condicion_pago"], limpio["estado"], ts, ts),
                )
                con.commit()
            except sqlite3.IntegrityError:
                return jsonify(DUPLICADO), 409
            fila = con.execute(SELECT_UNO, (cur.lastrowid,)).fetchone()
        finally:
            con.close()
        return jsonify(dict(fila)), 201

    @app.patch("/api/suppliers/<int:sid>")
    def modificar(sid):
        con = abrir()
        try:
            fila = con.execute(SELECT_UNO, (sid,)).fetchone()
            if fila is None:
                return jsonify({"errors": {"id": "proveedor no encontrado"}}), 404
            limpio, errores = validar_proveedor(request.get_json(silent=True), actual=dict(fila))
            if errores:
                return jsonify({"errors": errores}), 400
            try:
                con.execute(
                    "UPDATE proveedores SET nit = ?, pais = ?, razon_social = ?, email = ?,"
                    " condicion_pago = ?, estado = ?, actualizado_en = ? WHERE id = ?",
                    (limpio["nit"], limpio["pais"], limpio["razon_social"], limpio["email"],
                     limpio["condicion_pago"], limpio["estado"], db.ahora(), sid),
                )
                con.commit()
            except sqlite3.IntegrityError:
                return jsonify(DUPLICADO), 409
            fila = con.execute(SELECT_UNO, (sid,)).fetchone()
        finally:
            con.close()
        return jsonify(dict(fila))

    return app