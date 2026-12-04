# CURRENT_STATE — Radar de Precios Neuquén

- Actualizado: 2026-12-03T22:18:00-03:00 · America/Argentina/Buenos_Aires · Antigravity / Gemini (familia Gemini 4 Carbon).
- Repositorio: `/home/rodrigo/Escritorio/ANTIGRAVITY/radar-precios` · `main` local/origin.
- Catálogo activo: **20.358 productos (16.070 con código EAN oficial) / 22.332 observaciones** (Coto 14.124, Makro 2.223 [2.187 frescos SEPA hoy], Yaguar 1.933 [1.682 hoy], Coope 1.088, La Anónima 1.041 [636 hoy], Carrefour 783, Jumbo 647, ChangoMás 361, Vital 132).
- Histórico: **307.083 cotizaciones acumuladas** en `src/data/price-history.json.gz` de forma append-only con **0 pérdidas verificadas**.
- **Estado general de fuentes:** **8 cadenas operativas en ✅ OK, 1 en 🟡 Parcial (Jumbo), 0 en 🔴 Error, 2 pendientes sin fuente (Vea, Diarco)**.

## Estado por Supermercado (03-12-2026)
- **Coto:** ✅ OK (13.993 precios consultados en sucursal Neuquén · GHA 03/12) · 26 avisos de identidad
- **Makro:** ✅ OK (2.187 precios consultados con EAN en Sucursal 17 Neuquén · Teodoro Planas 4141 vía SEPA Mayorista `Polars`/Rust · 03/12) · 0 errores · 31 avisos de identidad
- **Yaguar Mayorista:** ✅ OK (1.682 precios consultados en Yaguar Mayorista Neuquén · sync 03/12 + respaldo automático SEPA Mayorista Suc. 8 ante `403` en nube) · 0 errores · 0 avisos
- **Cooperativa Obrera:** ✅ OK (790 precios consultados en Sucursal del Oeste · GHA 03/12) · 0 avisos
- **La Anónima:** ✅ OK (636 precios consultados en Paseo de la Patagonia · sync 03/12 + cliente TLS `curl_cffi` Chrome 131) · 0 errores · 1 aviso
- **Carrefour:** ✅ OK (482 precios consultados en Hiper Neuquén Centro · GHA 03/12) · 4 avisos
- **Jumbo:** 🟡 Parcial (358 precios consultados en Portal Patagonia · GHA 03/12) · 1 error puntual de sanidad (`Espumador Smartlife`) · 14 avisos
- **ChangoMás:** ✅ OK (188 precios consultados en HIPER Perticone · GHA 03/12) · 1 aviso
- **Vital Mayorista:** ✅ OK (90 precios consultados · GHA 03/12) · 1 aviso
- **Vea:** ⚪ Pendiente (sin fuente conectada)
- **Diarco:** ⚪ Pendiente (sin fuente conectada)

## Mejoras de Pipeline y CI Incorporadas
- **Arquitectura híbrida automatizada (`FEAT-SEPA-CURLCFFI-AUTO-001`, Decisión D32):**
  - Colector oficial `scripts/scrapers/sepa_mayorista.py` con **`Polars` (motor Rust)** para Makro Neuquén (primario, +2.187 precios con EAN) y Yaguar Neuquén (respaldo automático ante `HTTP 403` de Cloudflare en EE. UU., conservando mínimos/múltiplos de bulto y promociones conforme D4).
  - Transporte HTTP con **`curl_cffi`** (`impersonate='chrome131'`) en `request_with_retry()` para evitar bloqueos `HTTP 403` por huella TLS en La Anónima y demás tiendas web desde runners de GitHub Actions.
  - Instalación automática de `requirements.txt` con caché `pip` y `NODE_OPTIONS=--max-old-space-size=4096` en `.github/workflows/sync-prices.yml`.
- Pre-commit integrity check (`gzip -t`, `FETCH_HEAD == HEAD` y estructura JSON) y supervisor de Telegram (`scripts/notify_telegram.py`).

## Pendientes
- Observar el próximo run programado diario (08:00 ART / 11:00 UTC) de GitHub Actions con `Polars` + `curl_cffi` + respaldo SEPA activos.
- Suspensión pendiente de workflow n8n `NDmaVtAgEiHTECG6` (`N8N-SUSPEND-001`).
- Decisión Supabase (reactivar escritura o retirar código residual) y arquitectura modular progresiva.
- **Iniciativa Radar Assistant (`FEAT-RADAR-ASSISTANT-001`):** Asistente conversacional basado en reglas sin IA (0 tokens) como módulo aislado en `src/modules/assistant/` (Decisión D31).

## Respaldo y memoria
- Archivo histórico previo: `agent_memory/history/2026-12-03_2039_Antigravity_Gemini_DATA-YAG-ANON-MAKRO-SYNC-003.md`.
- Archivo histórico actual: `agent_memory/history/2026-12-03_2220_Antigravity_Gemini_FEAT-SEPA-CURLCFFI-AUTO-001.md`.
- Commit de código y datos publicado: `370c37d8bfbae3c91640f03c5662deb06f1ba2c5` (`main`).
