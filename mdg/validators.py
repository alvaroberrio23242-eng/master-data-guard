"""Validaciones de datos maestros de proveedores (datos ficticios)."""
import re

PESOS_NIT = (3, 7, 13, 17, 19, 23, 29, 37, 41, 43, 47, 53, 59, 67, 71)
CONDICIONES_PAGO = ("CONTADO", "15D", "30D", "60D")
ESTADOS = ("ACTIVO", "INACTIVO")
_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def digito_verificacion_nit(base):
    """Digito de verificacion del NIT colombiano (modulo 11, pesos DIAN)."""
    if not isinstance(base, str) or not re.fullmatch(r"[0-9]{6,15}", base):
        raise ValueError("base de NIT invalida")
    suma = sum(int(d) * p for d, p in zip(reversed(base), PESOS_NIT))
    resto = suma % 11
    return resto if resto < 2 else 11 - resto


def normalizar_nit(valor, pais):
    """Devuelve (nit_normalizado, error). Para CO valida o completa el digito."""
    if not isinstance(valor, str) or not valor.strip():
        return None, "nit es obligatorio"
    limpio = re.sub(r"[.\s]", "", valor.strip())
    if pais != "CO":
        if not re.fullmatch(r"[0-9A-Za-z-]{5,20}", limpio):
            return None, "nit invalido"
        return limpio.upper(), None
    m = re.fullmatch(r"([0-9]{6,15})(?:-([0-9]))?", limpio)
    if not m:
        return None, "nit invalido (formato 900123456-8)"
    base, dv = m.group(1), m.group(2)
    esperado = digito_verificacion_nit(base)
    if dv is not None and int(dv) != esperado:
        return None, "digito de verificacion incorrecto"
    return f"{base}-{esperado}", None


def validar_proveedor(datos, actual=None, parametros=None):
    """Valida y normaliza. Devuelve (limpio, errores); limpio es None si hay errores."""
    if not isinstance(datos, dict):
        return None, {"body": "se esperaba un objeto JSON"}
    base = dict(actual or {})
    base.update(datos)
    errores = {}
    limpio = {}

    pais = base.get("pais")
    pais_ok = parametros is None or str(pais).strip().upper() in parametros["pais"]
    if isinstance(pais, str) and re.fullmatch(r"[A-Za-z]{2}", pais.strip()) and pais_ok:
        limpio["pais"] = pais.strip().upper()
    else:
        errores["pais"] = "pais debe ser un codigo de 2 letras registrado (ej. CO)"

    nit = base.get("nit")
    if "pais" in errores:
        if not isinstance(nit, str) or not nit.strip():
            errores["nit"] = "nit es obligatorio"
    else:
        nit_ok, error = normalizar_nit(nit, limpio["pais"])
        if error:
            errores["nit"] = error
        else:
            limpio["nit"] = nit_ok

    razon = base.get("razon_social")
    razon = " ".join(razon.split()) if isinstance(razon, str) else ""
    if 3 <= len(razon) <= 120:
        limpio["razon_social"] = razon
    else:
        errores["razon_social"] = "razon_social debe tener entre 3 y 120 caracteres"

    email = base.get("email")
    if email is None or email == "":
        limpio["email"] = None
    elif isinstance(email, str) and _EMAIL.match(email.strip()):
        limpio["email"] = email.strip().lower()
    else:
        errores["email"] = "email invalido"

    cond = base.get("condicion_pago")
    cond = cond.strip().upper() if isinstance(cond, str) else None
    validas = CONDICIONES_PAGO if parametros is None else sorted(parametros["condicion_pago"])
    if cond in validas:
        limpio["condicion_pago"] = cond
    else:
        errores["condicion_pago"] = "condicion_pago debe ser una de: " + ", ".join(validas)

    estado = base.get("estado", "ACTIVO")
    estado = estado.strip().upper() if isinstance(estado, str) else None
    if estado in ESTADOS:
        limpio["estado"] = estado
    else:
        errores["estado"] = "estado debe ser uno de: " + ", ".join(ESTADOS)

    if errores:
        return None, errores
    return limpio, {}