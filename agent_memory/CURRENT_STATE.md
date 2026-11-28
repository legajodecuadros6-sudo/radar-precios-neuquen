# CURRENT_STATE — Radar de Precios Neuquén (verificado 28-11-2026)

**Última actualización:** 2026-11-28T19:54:13-03:00 · **Verificado por:** Antigravity (OpenCode, DeepSeek V4.1 Flash Free)
**Repositorio:** `/home/rodrigo/Escritorio/ANTIGRAVITY/radar-precios` · **Rama:** `main`
**HEAD local:** `37f6489 fix(sync): no informar éxito con fuentes caídas o sin precios vigentes` (= `origin/main`)
**Producción:** https://radar-precios-neuquen.vercel.app — deploy `dpl_4ENumVGHWNn3HawwAKHmQwL7NLCU` **READY** con las correcciones; verificado HTTP 200 en `/data/live-prices.json` y en el bundle JS.
**Regla:** solo se documenta lo verificable contra código/datos/tests. Commit, push y deploy ejecutados con autorización explícita del usuario.

---

## Correcciones de esta sesión (FIX-INCOMPLETE-SYNC-001, commit `37f6489`)

1. **El resultado del sync refleja la realidad.** `report_sync_outcome()` devuelve:
   - `1` si no hay precios nuevos, alguna fuente falló o alguna cadena quedó **sin precios vigentes** (72 h; Makro 168 h).
   - `2` si se recolectaron precios pero alguna fuente tuvo fallos de recolección.
   - `0` solo si todas las fuentes intentadas están completas y vigentes.
   El paso final del workflow ahora usa `steps.sync.outcome != 'success'` y falla con mensaje claro. El commit de datos y la notificación se conservan (`continue-on-error: true`).
2. **Se recuperan productos antes descartados.** `parse_size()` reconoce abreviaturas locales (`grm`, `kgm`, `gr`, `lts`, `cc`, etc.) y `reconcile_products()` acepta el precio cuando una presentación es desconocida (`unidad/1`), conservando la conocida. Solo rechaza contradicciones reales entre presentaciones conocidas. Los descartes de identidad pasan a `warnings`, no a `partial`.
3. **Coto sin recortes de página.** `collect_coto(pages=20)` (antes 4). Sonda: `aceite` 837 y `leche` 1.167 resultados sin tope.
4. **Telegram honesto.** Encabezado “Atención / incompleta / completa”, precios vigentes reales por cadena y `⛔ sin precios vigentes`.
5. **UI por cadena.** `CoveragePanel` muestra vencida/caída/incompleta, último éxito y avisos de identidad.

## Qué funciona (verificado)

- **Pipeline trazable** (`scripts/scrapers/sync_verified_prices.py`): 9 colectores; Vea/Diarco excluidos (D3); escritura atómica; histórico append-only gzip; merge que conserva lecturas previas.
- **Catálogo (28-11 18:38Z):** 12.872 productos / 13.912 observaciones. Histórico en `price-history.json.gz` sin pérdidas.
- **Fuentes del último sync:** Coope ok (797) · Makro ok (36) · Coto partial (7.211; 82 avisos) · ChangoMás partial (189; 8) · Vital partial (92; 1) · Jumbo partial (338; 58) · Carrefour partial (465; 33) · La Anónima **error 403** (último éxito 27-11 01:36Z) · Yaguar **error 403** (último éxito 26-11 23:07Z).
- **Workflow GHA:** cron 11:00 UTC + `workflow_dispatch`; tests previos; build; verificación de paridad del catálogo; commit/push; Telegram con `if: always()`.
- **Pruebas:** Python **60/60 OK**; Node **35/35 pass**; `tsc --noEmit` OK; `npm run build` OK (bundle 1,52 MB; catálogo fuera del bundle vía `public/data/`).
- **Frontend:** `productService.ts` lee `/data/live-prices.json` y fusiona Supabase si está configurado; `historyService.ts` lee `/history-summary.json`; `priceIsUsable()` filtra 72 h/168 h.

## Qué sigue degradado o bloqueado

- **La Anónima / Yaguar (H3):** HTTP 403 en runners de nube (geobloqueo/Cloudflare). No se corrige con código; requiere proxy residencial argentino o runner self-hosted. Mientras dure, el workflow fallará a propósito y Telegram lo mostrará.
- **Coto:** los avisos de identidad bajan fuerte con el nuevo parser (sonda `aceite`: 37→4 rechazos), pero pueden persistir contradicciones reales del comercio (mismo EAN con distinta presentación). Se rechazan sin inventar datos.
- **Descuentos legacy de Coto (H2):** 64 observaciones históricas con `current_price < regular_price` quedan fuera de la vista por `priceIsUsable`; el colector actual ya no emite descuentos. Sin acción.
- **Supabase:** estancado (7 productos, 14 observaciones, histórico vacío, último `updated_at` 2026-10-27). GHA no escribe. Rol pendiente de decisión.
- **n8n:** suspensión de `NDmaVtAgEiHTECG6` solicitada 26-11, no confirmada.
- **Bundle/histórico:** `live-prices.json` ~13,6 MB; el build ya lo sirve fuera del bundle, pero el payload de datos sigue siendo grande.

## Componentes principales

```
Fuentes: Coope API (local 124) · ChangoMás VTEX (3608) · Makro HTML (lista diaria) · Vital VTEX
         Yaguar WooCommerce /neuquen/ · La Anónima HTML /buscar/ · Coto Constructor.io (suc 185)
         Jumbo VTEX (Portal Patagonia) · Carrefour VTEX (Centro/Antártida)
Pipeline: collect → validate → reconcile (EAN/presentación) → atomic writes → src/data/*
          → prebuild (public/data, history-summary) → Vite → Vercel
Frontend: productService (fetch catálogo) → priceIsUsable → UI (CoveragePanel con estado por cadena)
Supabase: lectura opcional; sin escritura desde GHA
```

## Credenciales (presencia, sin valores)

- `git remote`: `https://github.com/legajodecuadros6-sudo/radar-precios-neuquen.git`
- `gh` no instalado; `GITHUB_TOKEN` ausente en el entorno; existe `~/.config/gh/hosts.yml`.
- `VERCEL_TOKEN` ausente como variable; hay credenciales locales de Vercel en el perfil.

## Pendiente inmediato

1. **Primera ejecución con el fix**: cron del 29-11 11:00 UTC (o `workflow_dispatch`). El push no disparó run nuevo; el último (`46176938141`, 18:38Z) aún usó el código anterior. El run corregido debe quedar rojo por La Anónima/Yaguar 403 (visibilidad buscada).
2. Etapa 3: proxy residencial argentino o runner self-hosted para recuperar La Anónima y Yaguar.

## Confirmación

✅ No se modificaron precios, EAN, fechas ni históricos. No se tocó Supabase, n8n ni Render. Vercel solo se tocó para el deploy autorizado. Commit `37f6489` pusheado a `origin/main` y desplegado en producción.
