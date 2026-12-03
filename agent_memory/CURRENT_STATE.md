# CURRENT_STATE — Radar de Precios Neuquén

- Actualizado: 2026-12-03T20:39:00-03:00 · America/Argentina/Buenos_Aires · Antigravity / Gemini (familia Gemini 4 Carbon).
- Repositorio: `/home/rodrigo/Escritorio/ANTIGRAVITY/radar-precios` · `main` local/origin.
- Catálogo activo: **18.834 productos / 20.145 observaciones** (Coto 14.124, Yaguar 1.933 [1.682 del 03/12], Coope 1.088, La Anónima 1.041 [636 del 03/12], Carrefour 783, Jumbo 647, ChangoMás 361, Vital 132, Makro 36 preservadas).
- Histórico: **304.896 cotizaciones acumuladas** en `src/data/price-history.json.gz` de forma append-only con **0 pérdidas verificadas** (reconciliando corridas locales del 01/12 y 03/12 con los runs GHA `1e904d4`, `014e19f` y `c4a5a99`).
- **Estado general de fuentes:** **7 cadenas en ✅ OK, 1 en 🟡 Parcial (Jumbo), 1 en 🔴 Error por lista vencida en origen (Makro), 2 pendientes sin fuente (Vea, Diarco)**.

## Estado por Supermercado (03-12-2026)
- **Coto:** ✅ OK (13.993 precios consultados en sucursal Neuquén · GHA 03/12) · 26 avisos de identidad
- **Yaguar Mayorista:** ✅ OK (1.682 precios consultados en Yaguar Mayorista Neuquén · sync local 03/12 23:05Z) · 0 errores · 0 avisos
- **Cooperativa Obrera:** ✅ OK (790 precios consultados en Sucursal del Oeste · GHA 03/12) · 0 avisos
- **La Anónima:** ✅ OK (636 precios consultados en Paseo de la Patagonia · sync local 03/12 23:07Z) · 0 errores · 1 aviso (`ean_7790272000954`)
- **Carrefour:** ✅ OK (482 precios consultados en Hiper Neuquén Centro · GHA 03/12) · 4 avisos
- **Jumbo:** 🟡 Parcial (358 precios consultados en Portal Patagonia · GHA 03/12) · 1 error · 14 avisos
- **ChangoMás:** ✅ OK (188 precios consultados en HIPER Perticone · GHA 03/12) · 1 aviso
- **Vital Mayorista:** ✅ OK (90 precios consultados · GHA 03/12) · 1 aviso
- **Makro:** 🔴 Error en origen (`Makro: lista futura o de más de 7 días` al consultar `03/12 23:08Z`; último éxito `2026-12-02T08:25:56Z` en `014e19f` sobre lista legal `26/11 al 02/12`, aún no renovada por Makro en `/canastabasicaneuquen/`). Se preservan las **36 observaciones** históricas sin alterar controles de frescura (168h).
- **Vea:** ⚪ Pendiente (sin fuente conectada)
- **Diarco:** ⚪ Pendiente (sin fuente conectada)

## Mejoras de Pipeline y CI Incorporadas
- Centralización de `request_with_retry` con backoff exponencial y jitter ante 429/500/502/503/504 y timeouts en todos los scrapers.
- Centralización de `valid_price` ($0.50 ≤ precio ≤ $5.000.000,00) garantizando sanidad de datos.
- Pre-commit integrity check en `.github/workflows/sync-prices.yml` (`gzip -t`, verificación de `FETCH_HEAD == HEAD` y estructura JSON).
- Supervisor de Telegram (`scripts/notify_telegram.py`) y suite de pruebas unitarias (`tests/test_notify_telegram.py`).

## Pendientes
- Re-ejecutar `--source makro` cuando Makro publique en `/canastabasicaneuquen/` su nueva lista semanal vigente posterior al 02/12/2026.
- Suspensión pendiente de workflow n8n `NDmaVtAgEiHTECG6` (`N8N-SUSPEND-001`).
- Decisión Supabase (reactivar escritura o retirar código residual).
- E2E y arquitectura modular progresiva.
- **Iniciativa Radar Assistant (`FEAT-RADAR-ASSISTANT-001`):** Asistente conversacional basado en reglas sin IA (0 tokens) como módulo aislado en `src/modules/assistant/` (Decisión D31).

## Respaldo y memoria
- Archivo histórico previo: `agent_memory/history/2026-11-29_2220_Antigravity_Gemini_RADAR-ASSISTANT-DECISION-001.md`.
- Archivo histórico actual: `agent_memory/history/2026-12-03_2039_Antigravity_Gemini_DATA-YAG-ANON-MAKRO-SYNC-003.md`.
- Commit de datos publicado: `d7bd812ec8f61c1b850059d36335500141ec7e9a` (`main`).
