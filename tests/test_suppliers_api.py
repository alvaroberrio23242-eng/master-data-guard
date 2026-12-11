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
    app = create_app(str(tmp_path / "test.sqlite3"))
    return app.test_client()


def test_health(cliente):
    assert cliente.get("/health").get_json() == {"status": "ok"}


def test_crear_y_leer(cliente):
    r = cliente.post("/api/suppliers", json=DATOS)
    assert r.status_code == 201
    creado = r.get_json()
    assert creado["nit"] == "900123456-8" and creado["estado"] == "ACTIVO"
    assert cliente.get(f"/api/suppliers/{creado['id']}").status_code == 200
    assert len(cliente.get("/api/suppliers").get_json()["suppliers"]) == 1


def test_obtener_inexistente(cliente):
    assert cliente.get("/api/suppliers/999").status_code == 404


def test_duplicado_409(cliente):
    assert cliente.post("/api/suppliers", json=DATOS).status_code == 201
    assert cliente.post("/api/suppliers", json=DATOS).status_code == 409


def test_nit_invalido_400(cliente):
    r = cliente.post("/api/suppliers", json={**DATOS, "nit": "900123456-1"})
    assert r.status_code == 400 and "nit" in r.get_json()["errors"]


def test_body_no_json_400(cliente):
    assert cliente.post("/api/suppliers", data="no es json").status_code == 400


def test_patch_modifica(cliente):
    sid = cliente.post("/api/suppliers", json=DATOS).get_json()["id"]
    r = cliente.patch(f"/api/suppliers/{sid}", json={"estado": "INACTIVO"})
    assert r.status_code == 200
    assert r.get_json()["estado"] == "INACTIVO"
    assert r.get_json()["actualizado_en"]


def test_patch_inexistente_404(cliente):
    assert cliente.patch("/api/suppliers/999", json={"estado": "INACTIVO"}).status_code == 404


def test_patch_invalido_400(cliente):
    sid = cliente.post("/api/suppliers", json=DATOS).get_json()["id"]
    assert cliente.patch(f"/api/suppliers/{sid}", json={"estado": "X"}).status_code == 400


def test_patch_duplicado_409(cliente):
    cliente.post("/api/suppliers", json=DATOS)
    otro = cliente.post("/api/suppliers", json={**DATOS, "nit": "900123457"}).get_json()
    assert otro["nit"] == "900123457-5"
    r = cliente.patch(f"/api/suppliers/{otro['id']}", json={"nit": "900123456-8"})
    assert r.status_code == 409