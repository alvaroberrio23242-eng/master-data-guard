from mdg.validators import digito_verificacion_nit, normalizar_nit, validar_proveedor

VALIDO = {
    "nit": "900123456-8",
    "pais": "co",
    "razon_social": "  Proveedor   Demo  SAS ",
    "email": "Ventas@Demo.test",
    "condicion_pago": "30d",
}


def test_dv_calculado():
    assert digito_verificacion_nit("900123456") == 8


def test_nit_completa_dv():
    assert normalizar_nit("900.123.456", "CO") == ("900123456-8", None)


def test_nit_dv_correcto():
    assert normalizar_nit("900123456-8", "CO") == ("900123456-8", None)


def test_nit_dv_incorrecto():
    nit, error = normalizar_nit("900123456-1", "CO")
    assert nit is None and "verificacion" in error


def test_nit_formato_invalido():
    assert normalizar_nit("abc", "CO")[0] is None


def test_pais_no_co_acepta_alfanumerico():
    assert normalizar_nit("rfc-abc123", "MX") == ("RFC-ABC123", None)


def test_proveedor_valido_se_normaliza():
    limpio, errores = validar_proveedor(VALIDO)
    assert errores == {}
    assert limpio["pais"] == "CO"
    assert limpio["razon_social"] == "Proveedor Demo SAS"
    assert limpio["email"] == "ventas@demo.test"
    assert limpio["condicion_pago"] == "30D"
    assert limpio["estado"] == "ACTIVO"


def test_campos_obligatorios():
    limpio, errores = validar_proveedor({})
    assert limpio is None
    assert {"nit", "pais", "razon_social", "condicion_pago"} <= set(errores)


def test_email_invalido():
    _, errores = validar_proveedor({**VALIDO, "email": "no-es-correo"})
    assert "email" in errores


def test_condicion_invalida():
    _, errores = validar_proveedor({**VALIDO, "condicion_pago": "90D"})
    assert "condicion_pago" in errores


def test_estado_invalido():
    _, errores = validar_proveedor({**VALIDO, "estado": "BORRADO"})
    assert "estado" in errores


def test_body_no_objeto():
    _, errores = validar_proveedor(["x"])
    assert "body" in errores