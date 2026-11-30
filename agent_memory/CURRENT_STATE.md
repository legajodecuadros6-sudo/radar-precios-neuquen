# CURRENT_STATE — Radar de Precios Neuquén

- Actualizado: 2026-11-29T21:10:00-03:00 · America/Argentina/Buenos_Aires · Antigravity / Gemini.
- Repositorio: `/home/rodrigo/Escritorio/ANTIGRAVITY/radar-precios` · main local/origin.
- Catálogo activo: **18.736 productos / 19.993 observaciones** (Coto 13.976, Yaguar 1.682, Coope 797, La Anónima 656, Carrefour 499, Jumbo 380, ChangoMás 193, Vital 94, Makro 36).
- Histórico: **252.496 cotizaciones acumuladas** en `src/data/price-history.json.gz` de forma append-only sin pérdidas (fusionando sinérgicamente runs de GHA y recolección local).
- **Estado general de fuentes:** **9 cadenas operativas en ✅ OK, 0 en error, 0 en parcial**. Todas las cadenas cuentan con precios vigentes en ventana operativa.

## Estado por Supermercado (29-11-2026)
- **Coto:** ✅ OK (13.976 cotizaciones verificadas sucursal Neuquén) · 24 avisos
- **Yaguar Mayorista:** ✅ OK (1.682 cotizaciones verificadas Neuquén) · 0 avisos
- **Cooperativa Obrera:** ✅ OK (797 cotizaciones verificadas) · 0 avisos
- **La Anónima:** ✅ OK (656 cotizaciones verificadas sucursal Paseo de la Patagonia) · 0 avisos
- **Carrefour:** ✅ OK (499 cotizaciones verificadas Hiper Neuquén Centro) · 4 avisos
- **Jumbo:** ✅ OK (380 cotizaciones verificadas Portal Patagonia) · 16 avisos
- **ChangoMás:** ✅ OK (193 cotizaciones verificadas HIPER Perticone) · 3 avisos
- **Vital Mayorista:** ✅ OK (94 cotizaciones verificadas Neuquén) · 1 aviso
- **Makro:** ✅ OK (36 cotizaciones canasta básica legal Neuquén) · 0 avisos
- **Vea:** ⚪ Pendiente (sin fuente conectada)
- **Diarco:** ⚪ Pendiente (sin fuente conectada)

## Mejoras de Pipeline y CI Incorporadas
- Centralización de `request_with_retry` con backoff exponencial y jitter ante 429/500/502/503/504 y timeouts en todos los scrapers.
- Centralización de `valid_price` ($0.50 ≤ precio ≤ $5.000.000,00) garantizando sanidad de datos.
- Pre-commit integrity check en `.github/workflows/sync-prices.yml` (`gzip -t` y verificación estructural JSON).
- Supervisor de Telegram (`scripts/notify_telegram.py`) con reintentos exponenciales, reporte enriquecido y `WORKFLOW_STATUS`.
- Suite de pruebas unitarias para Telegram (`tests/test_notify_telegram.py`, 5 tests).

## Pendientes
- Primer run en GitHub Actions para verificar workflow con los checks de integridad y supervisor (cron o dispatch).
- Decisión Supabase (reactivar escritura o retirar código residual).
- E2E y arquitectura modular progresiva.
- **Iniciativa Radar Assistant (FEAT-RADAR-ASSISTANT-001):** Asistente conversacional basado en reglas sin IA (0 tokens) como módulo aislado en `src/modules/assistant/` (Decisión D31).

## Respaldo y memoria
- Archivo histórico: `agent_memory/history/2026-11-29_2220_Antigravity_Gemini_RADAR-ASSISTANT-DECISION-001.md`.
- Último commit publicado: `fda8cad` (main).


