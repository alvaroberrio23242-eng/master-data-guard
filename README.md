# master-data-guard

Supplier master data quality tool: validation, standardization and (planned) audit and reporting.
All data is fictional.

**Status:** step 1 of 5 - supplier CRUD with validation and tests. Parameter tables, audit log,
duplicate detection and Excel reports are not built yet.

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

## Validation rules

- `nit`: for country `CO`, the check digit (modulo 11) is verified or completed (`900123456` -> `900123456-8`).
- `pais`: 2-letter country code. `(nit, pais)` must be unique (409 on duplicates).
- `condicion_pago`: `CONTADO`, `15D`, `30D` or `60D`. `estado`: `ACTIVO` or `INACTIVO`.

## Tests

```bash
python -m pytest -q
ruff check .
```