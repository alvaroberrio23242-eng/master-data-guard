import pytest

from mdg.app import create_app

DATOS = {
    "nit": "900123456-8",
    "pais": "CO",
    "razon_social": "Proveedor Demo SAS",
    "email": "ventas@demo.test",
    "condicion_pago": "30D",
}


@pytest.fixture()
def cliente(tmp_path):
    return create_app(str(tmp_path / "test.sqlite3")).test_client()


def id_param(cliente, tipo, codigo):
    lista = cliente.get(f"/api/parameters?tipo={tipo}").get_json()["parameters"]
    return next(p["id"] for p in lista if p["codigo"] == codigo)


def auditoria(cliente, query):
    return cliente.get(f"/api/audit?{query}").get_json()["audit"]


def test_semilla_paises(cliente):
    lista = cliente.get("/api/parameters?tipo=pais").get_json()["parameters"]
    assert {"CO", "MX"} <= {p["codigo"] for p in lista}


def test_listar_todos(cliente):
    lista = cliente.get("/api/parameters").get_json()["parameters"]
    assert {p["tipo"] for p in lista} == {"PAIS", "CONDICION_PAGO"}


def test_nueva_condicion_habilita_proveedor(cliente):
    assert cliente.post("/api/suppliers", json={**DATOS, "condicion_pago": "90D"}).status_code == 400
    r = cliente.post("/api/parameters", json={"tipo": "condicion_pago", "codigo": "90d"})
    assert r.status_code == 201 and r.get_json()["codigo"] == "90D"
    assert cliente.post("/api/suppliers", json={**DATOS, "condicion_pago": "90D"}).status_code == 201


def test_parametro_inactivo_bloquea(cliente):
    pid = id_param(cliente, "CONDICION_PAGO", "30D")
    r = cliente.patch(f"/api/parameters/{pid}", json={"activo": False})
    assert r.status_code == 200 and r.get_json()["activo"] == 0
    r = cliente.post("/api/suppliers", json=DATOS)
    assert r.status_code == 400 and "condicion_pago" in r.get_json()["errors"]


def test_pais_no_registrado(cliente):
    r = cliente.post("/api/suppliers", json={**DATOS, "pais": "ZZ", "nit": "ABC12345"})
    assert r.status_code == 400 and "pais" in r.get_json()["errors"]


def test_parametro_tipo_invalido(cliente):
    assert cliente.post("/api/parameters", json={"tipo": "X", "codigo": "AB"}).status_code == 400


def test_parametro_codigo_invalido(cliente):
    assert cliente.post("/api/parameters", json={"tipo": "PAIS", "codigo": "a b"}).status_code == 400


def test_parametro_duplicado(cliente):
    assert cliente.post("/api/parameters", json={"tipo": "PAIS", "codigo": "co"}).status_code == 409


def test_parametro_body_no_json(cliente):
    assert cliente.post("/api/parameters", data="x").status_code == 400


def test_patch_parametro_inexistente(cliente):
    assert cliente.patch("/api/parameters/999", json={"activo": False}).status_code == 404


def test_patch_parametro_activo_invalido(cliente):
    pid = id_param(cliente, "PAIS", "CO")
    assert cliente.patch(f"/api/parameters/{pid}", json={"activo": "no"}).status_code == 400


def test_auditoria_creacion(cliente):
    sid = cliente.post("/api/suppliers", json=DATOS, headers={"X-User": "ana"}).get_json()["id"]
    reg = auditoria(cliente, f"entidad=proveedor&entidad_id={sid}")
    assert len(reg) == 1
    assert reg[0]["accion"] == "CREATE" and reg[0]["usuario"] == "ana"
    assert reg[0]["cambios"]["nit"] == "900123456-8"


def test_auditoria_modificacion(cliente):
    sid = cliente.post("/api/suppliers", json=DATOS).get_json()["id"]
    cliente.patch(f"/api/suppliers/{sid}", json={"estado": "INACTIVO"}, headers={"X-User": "ana"})
    reg = auditoria(cliente, f"entidad=proveedor&entidad_id={sid}")
    assert [r["accion"] for r in reg] == ["UPDATE", "CREATE"]
    assert reg[0]["cambios"] == {"estado": {"antes": "ACTIVO", "despues": "INACTIVO"}}


def test_patch_sin_cambios_no_audita(cliente):
    sid = cliente.post("/api/suppliers", json=DATOS).get_json()["id"]
    cliente.patch(f"/api/suppliers/{sid}", json={"estado": "ACTIVO"})
    assert len(auditoria(cliente, f"entidad=proveedor&entidad_id={sid}")) == 1


def test_usuario_por_defecto(cliente):
    sid = cliente.post("/api/suppliers", json=DATOS).get_json()["id"]
    assert auditoria(cliente, f"entidad_id={sid}")[0]["usuario"] == "anonymous"


def test_auditoria_parametros(cliente):
    pid = id_param(cliente, "PAIS", "CO")
    cliente.patch(f"/api/parameters/{pid}", json={"activo": False}, headers={"X-User": "ana"})
    reg = auditoria(cliente, "entidad=parametro")
    assert reg[0]["accion"] == "UPDATE"
    assert reg[0]["cambios"]["activo"] == {"antes": 1, "despues": 0}