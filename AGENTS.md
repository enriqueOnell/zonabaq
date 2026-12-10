# AGENTS.md

Hackathon API for territorial risk analysis, prevention plans, and rain alerts ("ZonaBQuilla"). Python 3.14 + FastAPI + pandas backend. `frontend/` is a Svelte 5 + Vite + m3-svelte + Leaflet desktop app with the Phase 1 funcionario view (`mapa`, `plan`, `alertas`); run its commands from `frontend/` with npm and see `frontend/README.md`. `docs/` is still an empty scaffold.

Code, identifiers, comments, and user-facing strings are in Spanish. Keep them that way.

## Commands (run from `backend/`)

Imports are absolute (`from app...`), so Python must run with `backend/` as the working directory.

```bash
cd backend
source .venv/bin/activate                  # Python 3.14, deps already installed
pip install -r requirements.txt            # pinned pandas/numpy/fastapi/uvicorn only
python -m app.etl.run_pipeline             # regenerate all outputs
uvicorn app.api.main:app --reload          # API on :8000

python -m unittest discover -s tests -v    # full suite (stdlib unittest, not pytest)
python -m unittest discover -s tests -v -k plan_tiene   # single test by pattern
```

There is no lint, typecheck, or formatter config; the unittest suite is the verification gate.

## Pipeline and committed artifacts

`python -m app.etl.run_pipeline` cleans `data/inmuebles.csv`, scores risk, builds the 14-zone plan and rain alerts, then writes (all committed and deterministic):

- `output/resultados_riesgo.csv`
- `output/plan_prevencion.csv`
- `output/territorio.db`
- `output/datos_app.json`

API startup (`lifespan` in `app/api/main.py`) reruns the pipeline if any output is missing; failures surface as 503, never stack traces. Deleting outputs while the API runs causes automatic regeneration on the next request.

Input data is intentionally dirty (5 duplicate inmuebles, 3 inverted lat/lon, uppercase barrios, nulls in `estado_estructural`/`material_predominante`, 41 constructions from 2026 without inspection). `app/etl/limpieza.py` exists to handle this. Do not "fix" the CSVs to make tests pass.

Tests pin exact fixture results: 910 cleaned inmuebles, 5 duplicates removed, 3 inverted coordinates corrected, 14 plan zones, 12 rain-alert zones (10 active). Changes to cleaning/risk/alert logic usually require updating these expectations deliberately, not loosening assertions.

## Code map

- `app/domain/riesgo_rules.py` — pure pandas/numpy scoring. Score = `(amenaza * (0.5*fisica + 0.5*social) * exposicion) ** 0.72 * 100`; levels: Crítico ≥75, Alto ≥50, Medio ≥25, else Bajo. Non-finite values must classify as `"Sin dato"`, never `"Bajo"`. `top_razones` is computed before sorting to keep row alignment.
- `app/etl/` — cleaning, rain alerts, pipeline orchestration.
- `app/repositories/` — SQLite/snapshot persistence, role-based privacy filtering, strict JSON serialization.
- `app/api/main.py` — thin endpoints; global handlers map `FileNotFoundError` and `sqlite3.Error` to 503.

## Invariants the tests enforce

- **Privacy (Ley 1581):** role `consulta_publica` must never expose individual `id_inmueble` values, household records, or duplicate-ID lists; unknown roles fail closed to public. `POST /api/simular-notificacion/{id_zona}?incluir_detalle=true` requires `ZONABQUILLA_FUNCIONARIO_API_KEY` to be set and a matching `X-API-Key`.
- **Strict JSON:** serialize via `app.repositories.serialization.to_jsonable` / `dumps_strict`. Never call `DataFrame.to_json` or `json.dumps` on raw pandas values — NaN, Infinity, and numpy scalars cause 500s.
- **Stable schemas:** `PLAN_COLUMNS` order/names and empty-input behavior are asserted. Add columns in both the domain and test expectations.

## Environment and gotchas

- `ZONABQUILLA_FUNCIONARIO_API_KEY` — optional; unset means demo mode for aggregated official view, but per-household detail stays disabled.
- `ZONABQUILLA_CORS_ORIGINS` — comma-separated override; defaults to localhost ports 3000/5173/4173.
- `.agents/skills/` holds third-party skills pinned by `skills-lock.json`; do not edit them as part of product changes.
- `backend/tests/__pycache__/*.pyc` is already tracked by mistake; avoid committing more generated artifacts.
- The test docstring mentions `tests/check_endpoints.py`, but that file does not exist. Endpoint checks are manual via uvicorn/curl.
