"""API de proveedores, parametros y auditoria (pasos 1 y 2)."""
import json
import re
import sqlite3

from flask import Flask, jsonify, request

from mdg import db
from mdg.validators import validar_proveedor

SELECT_UNO = "SELECT * FROM proveedores WHERE id = ?"
SELECT_PARAM = "SELECT * FROM parametros WHERE id = ?"
DUPLICADO = {"errors": {"nit": "ya existe un proveedor con ese nit y pais"}}
CAMPOS = ("nit", "pais", "razon_social", "email", "condicion_pago", "estado")
_CODIGO = re.compile(r"^[A-Z0-9_]{2,20}$")


def usuario_actual():
    """Usuario informativo (cabecera X-User). No es autenticacion."""
    return (request.headers.get("X-User", "").strip() or "anonymous")[:60]


def error(campo, mensaje, estado=400):
    return jsonify({"errors": {campo: mensaje}}), estado


def create_app(ruta_db="mdg.sqlite3"):
    app = Flask(__name__)
    app.config["RUTA_DB"] = ruta_db
    db.iniciar(ruta_db)

    def abrir():
        return db.conectar(app.config["RUTA_DB"])

    @app.get("/health")
    def health():
        return jsonify({"status": "ok"})

    # ---------- proveedores ----------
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
            return error("id", "proveedor no encontrado", 404)
        return jsonify(dict(fila))

    @app.post("/api/suppliers")
    def crear():
        con = abrir()
        try:
            limpio, errores = validar_proveedor(
                request.get_json(silent=True), parametros=db.parametros_activos(con)
            )
            if errores:
                return jsonify({"errors": errores}), 400
            ts = db.ahora()
            try:
                cur = con.execute(
                    "INSERT INTO proveedores (nit, pais, razon_social, email, condicion_pago,"
                    " estado, creado_en, actualizado_en) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (limpio["nit"], limpio["pais"], limpio["razon_social"], limpio["email"],
                     limpio["condicion_pago"], limpio["estado"], ts, ts),
                )
                db.registrar(con, "proveedor", cur.lastrowid, "CREATE", usuario_actual(),
                             {c: limpio[c] for c in CAMPOS})
                con.commit()
            except sqlite3.IntegrityError:
                con.rollback()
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
                return error("id", "proveedor no encontrado", 404)
            limpio, errores = validar_proveedor(
                request.get_json(silent=True), actual=dict(fila),
                parametros=db.parametros_activos(con),
            )
            if errores:
                return jsonify({"errors": errores}), 400
            cambios = {c: {"antes": fila[c], "despues": limpio[c]}
                       for c in CAMPOS if fila[c] != limpio[c]}
            if not cambios:
                return jsonify(dict(fila))
            try:
                con.execute(
                    "UPDATE proveedores SET nit = ?, pais = ?, razon_social = ?, email = ?,"
                    " condicion_pago = ?, estado = ?, actualizado_en = ? WHERE id = ?",
                    (limpio["nit"], limpio["pais"], limpio["razon_social"], limpio["email"],
                     limpio["condicion_pago"], limpio["estado"], db.ahora(), sid),
                )
                db.registrar(con, "proveedor", sid, "UPDATE", usuario_actual(), cambios)
                con.commit()
            except sqlite3.IntegrityError:
                con.rollback()
                return jsonify(DUPLICADO), 409
            fila = con.execute(SELECT_UNO, (sid,)).fetchone()
        finally:
            con.close()
        return jsonify(dict(fila))

    # ---------- parametros ----------
    @app.get("/api/parameters")
    def listar_parametros():
        tipo = request.args.get("tipo", "").strip().upper()
        con = abrir()
        try:
            if tipo:
                filas = con.execute(
                    "SELECT * FROM parametros WHERE tipo = ? ORDER BY codigo", (tipo,)
                ).fetchall()
            else:
                filas = con.execute("SELECT * FROM parametros ORDER BY tipo, codigo").fetchall()
        finally:
            con.close()
        return jsonify({"parameters": [dict(f) for f in filas]})

    @app.post("/api/parameters")
    def crear_parametro():
        datos = request.get_json(silent=True)
        if not isinstance(datos, dict):
            return error("body", "se esperaba un objeto JSON")
        tipo = str(datos.get("tipo", "")).strip().upper()
        codigo = str(datos.get("codigo", "")).strip().upper()
        descripcion = str(datos.get("descripcion", "")).strip()[:120]
        errores = {}
        if tipo not in db.TIPOS:
            errores["tipo"] = "tipo debe ser uno de: " + ", ".join(db.TIPOS)
        if not _CODIGO.match(codigo):
            errores["codigo"] = "codigo debe tener 2-20 caracteres: A-Z, 0-9 o _"
        if errores:
            return jsonify({"errors": errores}), 400
        con = abrir()
        try:
            try:
                cur = con.execute(
                    "INSERT INTO parametros (tipo, codigo, descripcion) VALUES (?, ?, ?)",
                    (tipo, codigo, descripcion),
                )
                db.registrar(con, "parametro", cur.lastrowid, "CREATE", usuario_actual(),
                             {"tipo": tipo, "codigo": codigo, "descripcion": descripcion})
                con.commit()
            except sqlite3.IntegrityError:
                con.rollback()
                return error("codigo", "ya existe ese parametro", 409)
            fila = con.execute(SELECT_PARAM, (cur.lastrowid,)).fetchone()
        finally:
            con.close()
        return jsonify(dict(fila)), 201

    @app.patch("/api/parameters/<int:pid>")
    def modificar_parametro(pid):
        datos = request.get_json(silent=True)
        if not isinstance(datos, dict):
            return error("body", "se esperaba un objeto JSON")
        con = abrir()
        try:
            fila = con.execute(SELECT_PARAM, (pid,)).fetchone()
            if fila is None:
                return error("id", "parametro no encontrado", 404)
            nuevo = {"activo": fila["activo"], "descripcion": fila["descripcion"]}
            if "activo" in datos:
                if not isinstance(datos["activo"], bool):
                    return error("activo", "activo debe ser true o false")
                nuevo["activo"] = int(datos["activo"])
            if "descripcion" in datos:
                if not isinstance(datos["descripcion"], str):
                    return error("descripcion", "descripcion debe ser texto")
                nuevo["descripcion"] = datos["descripcion"].strip()[:120]
            cambios = {c: {"antes": fila[c], "despues": nuevo[c]}
                       for c in nuevo if fila[c] != nuevo[c]}
            if cambios:
                con.execute(
                    "UPDATE parametros SET activo = ?, descripcion = ? WHERE id = ?",
                    (nuevo["activo"], nuevo["descripcion"], pid),
                )
                db.registrar(con, "parametro", pid, "UPDATE", usuario_actual(), cambios)
                con.commit()
            fila = con.execute(SELECT_PARAM, (pid,)).fetchone()
        finally:
            con.close()
        return jsonify(dict(fila))

    # ---------- auditoria ----------
    @app.get("/api/audit")
    def auditoria():
        entidad = request.args.get("entidad", "").strip()
        entidad_id = request.args.get("entidad_id", type=int)
        limite = min(max(request.args.get("limit", 50, type=int), 1), 200)
        sql = "SELECT * FROM auditoria WHERE 1 = 1"
        valores = []
        if entidad:
            sql += " AND entidad = ?"
            valores.append(entidad)
        if entidad_id is not None:
            sql += " AND entidad_id = ?"
            valores.append(entidad_id)
        sql += " ORDER BY id DESC LIMIT ?"
        valores.append(limite)
        con = abrir()
        try:
            filas = con.execute(sql, valores).fetchall()
        finally:
            con.close()
        return jsonify({"audit": [{**dict(f), "cambios": json.loads(f["cambios"])} for f in filas]})

    return app