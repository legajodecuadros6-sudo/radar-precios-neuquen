# HANDOFF — FEAT-SEPA-CURLCFFI-AUTO-001: Automatización Híbrida SEPA Mayorista (Polars/Rust) + TLS curl_cffi

> Regla de cierre vigente (`agent_memory/REGLAS_TRABAJO.md`). Relevo previo conservado intacto en `agent_memory/history/2026-12-03_2039_Antigravity_Gemini_DATA-YAG-ANON-MAKRO-SYNC-003.md`; copia íntegra de este relevo en `agent_memory/history/2026-12-03_2220_Antigravity_Gemini_FEAT-SEPA-CURLCFFI-AUTO-001.md`.

## Datos del relevo

- **Agente / Herramienta:** Antigravity
- **Modelo utilizado:** Gemini (familia Gemini 4 Carbon)
- **Fecha y hora:** 2026-12-03T22:20:00-03:00 (America/Argentina/Buenos_Aires) / 2026-12-04T01:20:00Z
- **ID y descripción:** `FEAT-SEPA-CURLCFFI-AUTO-001` — Implementación, sincronización en vivo y automatización en GitHub Actions de la arquitectura híbrida: colector SEPA Mayorista con `Polars` (motor Rust) para Makro Neuquén y respaldo automático de Yaguar Neuquén ante `HTTP 403` en nube + impersonación TLS Chrome 131 con `curl_cffi`.
- **Estado literal:** `COMPLETADO`
- **Objetivo recibido:** `"por ejemplo ahora yo consulto yaguar y me dice llevando 3 te sale tal precio pero aparte de eso me gustaria que sea funcional si funciona solo automatiza solo seria lo mejor si ya tienes las nuevas actualizaciones y son funcionales implementalas"`
- **Repositorio / rama:** `/home/rodrigo/Escritorio/ANTIGRAVITY/radar-precios`, rama `main`
- **Commit de código y datos:** `370c37d8bfbae3c91640f03c5662deb06f1ba2c5` (seguido inmediatamente del commit `docs(memory)` en `main` / `origin/main`).
- **Cambios preparados / sin preparar / sin seguimiento al cierre:** árbol limpio (`0` preparados, `0` sin preparar, `0` sin seguimiento; `.venv/` local excluido en `.gitignore`).

---

## 1. Trabajo Realizado y Resultados

1. **Colector oficial SEPA Mayorista acelerado con `Polars` (`scripts/scrapers/sepa_mayorista.py`):**
   - Consulta dinámicamente en CKAN (`datos.produccion.gob.ar`) el paquete diario más reciente de `precios-claros-sepa-mayoristas` (~8,3 MB, sin geobloqueo desde EE. UU.), verifica identidad de comercio, sucursal física en Neuquén Capital y vigencia de publicación (`comercio.csv`), y filtra en milisegundos con **`Polars` (motor Rust)**.
   - **Makro Neuquén (`id_comercio=61`, `id_sucursal=17`, Teodoro Planas 4141):** ejecutado en vivo con código `0`, incorporando **2.187 cotizaciones verificadas con código EAN-13 real** (`status: ok`, `0` errores). Makro pasa de estar en `error` con 36 productos sin EAN a ser la **2ª cadena con mayor cobertura del comparador** (**2.223 observaciones**).
   - **Yaguar Neuquén (`id_comercio=64`, `id_sucursal=8`, Ruta 22):** integrado como **respaldo automático (`allow_sepa_fallback=True`)** en `collect_yaguar()` cuando runners de GitHub Actions en EE. UU. reciben `HTTP 403` de Cloudflare. Respeta bultos (`min_quantity` y `quantity_multiple` con nota explícita *"Llevando X unidades: $... c/u ($... el bulto)"*), descuentos directos y leyendas de promociones por cantidad conforme a la Regla D4. `priceIsUsable()` en `src/utils/dataQuality.ts` habilita `YAGUAR_SEPA_URL` con `price_validation === 'local_unit_price'`.
2. **Transporte HTTP con impersonación TLS (`curl_cffi`):**
   - `request_with_retry()` en `scripts/scrapers/sync_verified_prices.py` utiliza ahora `curl_cffi` (`impersonate='chrome131'`) en producción para La Anónima y el resto de los colectores web, delegando transparentemente a `urllib.request.urlopen` cuando `urlopen` es mockeado en pruebas unitarias.
3. **Automatización completa en GitHub Actions (`.github/workflows/sync-prices.yml` + `requirements.txt`):**
   - Añadido `requirements.txt` (`polars>=1.0.0`, `curl_cffi>=0.7.0`), caché `pip` e instalación automática en `sync-prices.yml`, más `NODE_OPTIONS: --max-old-space-size=4096` en los pasos de test y build para escalar holgadamente sobre +300k registros históricos.
4. **Métricas consolidadas en producción:**
   - **Catálogo activo:** **20.358 productos** (**16.070 con EAN oficial escaneable**) y **22.332 observaciones**.
   - **Histórico append-only:** **307.083 cotizaciones** en `src/data/price-history.json.gz` (`0` pérdidas).
   - **Estado de las 9 cadenas conectadas:** **8 en ✅ `ok`**, **1 en 🟡 `partial`** (Jumbo, 358 precios) y **0 en 🔴 `error`**.

---

## 2. Archivos Creados o Modificados y Commits

- **Creados:** `requirements.txt`, `scripts/scrapers/sepa_mayorista.py`, `tests/test_sepa_mayorista.py`, `agent_memory/history/2026-12-03_2220_Antigravity_Gemini_FEAT-SEPA-CURLCFFI-AUTO-001.md`.
- **Modificados:** `.gitignore`, `.github/workflows/sync-prices.yml`, `scripts/scrapers/sync_verified_prices.py`, `src/utils/dataQuality.ts`, `tests/data-quality.test.cjs`, `src/data/live-prices.json`, `src/data/price-history.json.gz`, `src/data/sources.json`, `agent_memory/CURRENT_STATE.md`, `agent_memory/DECISIONS.md`, `agent_memory/LEARNINGS.md`, `agent_memory/TASKS.md`, `agent_memory/HANDOFF.md`.
- **Commits publicados:**
  - `370c37d` — `feat(sync): automatizar SEPA Mayorista (Polars/Rust) y TLS curl_cffi; sincronizar Makro (2187 precios)`
  - Commit `docs(memory)` de cierre inmediatamente superior en `main` / `origin/main`.

---

## 3. Pruebas Ejecutadas y Limitaciones

### Ejecutadas (todas en verde):
- `.venv/bin/python -m unittest discover -s tests -p 'test_*.py'` → **Ran 84 tests in 4.283s · OK** (79 previas + 5 nuevas de SEPA/Polars/fallback)
- `python3 -m unittest discover -s tests -p 'test_*.py'` (sin `.venv`, validando fallback puro Python) → **Ran 84 tests in 4.603s · OK**
- `NODE_OPTIONS=--max-old-space-size=2560 node --test tests/*.test.cjs` → **35 tests, 35 pass, 0 fail** (incluyendo unicidad de EAN sobre los 16.070 productos con código de barras)
- `NODE_OPTIONS=--max-old-space-size=2560 npm run build` → **Código 0 (`✓ built in 28.80s`)**
- `cmp -s src/data/live-prices.json dist/data/live-prices.json` → **Paridad byte a byte OK**
- `gzip -t src/data/price-history.json.gz` → **Código 0 (`GZIP_OK`)**

### Omitidas / limitaciones:
- El primer disparo automático en la nube ocurrirá en el próximo cron programado de GitHub Actions (`11:00 UTC` / `08:00 ART`), sin haberse disparado `workflow_dispatch` manual adicional ya que el catálogo completo acaba de sincronizarse y desplegarse hoy.
- Sin pruebas E2E de navegador automatizadas todavía.

---

## 4. Advertencias y Pendientes Vigentes

- **Entorno local Python:** Para ejecutar sincronizaciones manuales locales aprovechando `Polars` y `curl_cffi`, usar `.venv/bin/python scripts/scrapers/sync_verified_prices.py ...` (aunque el código mantiene fallback automático a stdlib si se invoca `python3` global).
- **Pendientes heredados vigentes:**
  1. Verificar el reporte de Telegram del próximo cron diario automático (08:00 ART) en GitHub Actions.
  2. **Módulo Radar Assistant (`FEAT-RADAR-ASSISTANT-001`, Decisión D31):** Asistente conversacional determinista sin IA (0 tokens) en `src/modules/assistant/`.
  3. **`N8N-SUSPEND-001`:** Confirmar despublicación del workflow antiguo `NDmaVtAgEiHTECG6` en n8n.
  4. **Decisión Supabase y modularización progresiva (Etapa 9).**

---

## 5. Próxima Acción Exacta Recomendada

1. Aguardar el cron automático de mañana a las **08:00 ART** en GitHub Actions y revisar la notificación en Telegram para confirmar en producción cloud la ejecución desatendida de `Polars` + `curl_cffi` + respaldo SEPA.
2. Cuando el usuario lo indique, avanzar con la **Fase 1 del módulo `Radar Assistant` (D31)** o el saneamiento puntual del ítem fuera de rango en Jumbo (`Espumador De Leche Smartlife`).
