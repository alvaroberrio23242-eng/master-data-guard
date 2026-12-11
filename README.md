# master-data-guard

Supplier master data quality tool: validation, parameter tables and an audit log.
All data is fictional.

**Status:** step 2 of 5 - supplier CRUD, parameter tables and audit log. Duplicate detection,
standardization reports and Excel reports are not built yet.

## Quick start

```bash
python -m venv .venv
source .venv/bin/activate        # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
flask --app mdg.app:create_app run
```

## Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | Health check |
| GET | `/api/suppliers` | List suppliers |
| GET | `/api/suppliers/<id>` | One supplier |
| POST | `/api/suppliers` | Create (validated and normalized) |
| PATCH | `/api/suppliers/<id>` | Partial update (validated) |
| GET | `/api/parameters?tipo=` | List parameters (`PAIS`, `CONDICION_PAGO`) |
| POST | `/api/parameters` | Add a parameter value |
| PATCH | `/api/parameters/<id>` | Activate/deactivate or change the description |
| GET | `/api/audit?entidad=&entidad_id=&limit=` | Change history, newest first |

## Validation rules

- `nit`: for country `CO`, the check digit (modulo 11) is verified or completed (`900123456` -> `900123456-8`).
- `pais` and `condicion_pago` must be active values in the parameter tables. Defaults are seeded
  on startup; deactivating a value blocks new or edited suppliers that use it.
- `(nit, pais)` must be unique (409 on duplicates). `estado`: `ACTIVO` or `INACTIVO`.

## Audit log

Every create or update of a supplier or parameter is recorded with who, what and when
(before/after values for updates). The user comes from the `X-User` header and is
informational only: this project has no authentication.

## Tests

```bash
python -m pytest -q
ruff check .
```