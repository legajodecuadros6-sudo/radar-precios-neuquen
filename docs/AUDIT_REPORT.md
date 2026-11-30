# AUDIT_REPORT.md — Auditoría Integral del Radar de Precios Neuquén

> **Auditoría de solo lectura.** Conforme al PROMPT MAESTRO (§27-48): no se modificó código, ni datos, ni workflows, ni Supabase, ni producción. La única escritura autorizada es esta documentación y los archivos de `agent_memory/`.
>
> **Agente/Modelo:** Antigravity (OpenCode) · Modelo ejecutado: nemotron-3.5-super-vl-free
> **Fecha:** 28-11-2026 · **Repo:** `/home/rodrigo/Escritorio/ANTIGRAVITY/radar-precios` · **Rama:** `main`
> **Commit auditado (HEAD local):** `39e7a25 feat(scrapers): simular Chrome 131 con client hints en Yaguar y La Anónima`
> **origin/main (remoto):** `f4aef4130790287d96092b8bdc217e9bc00aac52` (desfasado respecto al local)

---

## A. Resumen ejecutivo

El Radar de Precios Neuquén (CP 8300) es una aplicación React + Vite que publica precios de supermercados locales. El pipeline diario corre en GitHub Actions (cron 11:00 UTC = 08:00 ART), recolecta precios mediante scrapers Python, los consolida en `src/data/live-prices.json` y `src/data/price-history.json.gz`, y los publica en Vercel. El frontend lee el JSON público y, opcionalmente, fusiona lecturas de Supabase.

**Estado general:** funcional pero con fragilidades confirmadas. A la fecha de auditoría, el catálogo activo tiene **12.806 productos y 13.831 observaciones** (último intento 2026-11-27T00:13Z). 7 de 9 cadenas tienen datos; **La Anónima y Yaguar fallan con HTTP 403** en el runner de GitHub (último éxito 26-11); Coto está parcial por recorte de páginas; ChangoMás, Jumbo, Carrefour y Vital son parciales por errores de identidad de producto; Makro está operativo con vigencia de 7 días; Vea y Diarco quedan excluidos por decisión de producto.

**Problema prioritario confirmado:** GitHub Actions puede reportar **éxito (`success`) aunque existan fuentes con precios incompletos o vencidos**, porque el paso de sincronización usa `continue-on-error: true`, el clasificador de resultado (`report_sync_outcome`) solo devuelve error si **no hay precios nuevos en absoluto**, y el paso de aviso (`exit 1`) solo se dispara si `steps.sync.outcome == 'failure'`, lo que nunca ocurre por el `continue-on-error`. Así, fallos parciales (403 en La Anónima/Yaguar, recortes en Coto) se ocultan bajo un indicador verde, y los precios de esas fuentes vencen tras 72 h sin que el workflow lo señale como fallo.

**Fuente de verdad:** los archivos JSON versionados en Git (`live-prices.json`, `price-history.json.gz`). Supabase es complementario y estancado (7 productos, 14 observaciones, historial vacío, último `updated_at` 2026-10-27).

---

## B. Arquitectura actual

### Diagrama de componentes (texto)

```
[GitHub Actions: sync-prices.yml]
   cron 11:00 UTC / workflow_dispatch
         |
         v
[Tests: unittest Python + node --test]  [build: vite]
         |                               |
         v                               v
[scripts/scrapers/sync_verified_prices.py] --> [src/data/live-prices.json]
   (colectores: Coope, ChangoMás, Makro,     [src/data/price-history.json.gz]
    Vital, Yaguar, La Anónima, Coto,         [src/data/sources.json]
    Jumbo, Carrefour)                        [src/data/branches.json]
         |                                      |
         v                                      v
   commit/push a origin/main              [prebuild: build-history.mjs]
         |                                      |
         v                                      v
[Vercel auto-deploy]                  [public/data/live-prices.json]
         |                                      [public/history-summary.json]
         v
[Usuario vía https://radar-precios-neuquen.vercel.app]
         ^
         |
[Frontend React+Vite: productService.ts]
   - lee /data/live-prices.json (fetch)
   - opcionalmente fusiona Supabase (productService.mergeCloudData)
   - filtra con priceIsUsable (dataQuality.ts)
   - historial por fetch a /history-summary.json (historyService.ts)
```

### Capas

| Capa | Archivos principales | Responsabilidad |
|---|---|---|
| Orquestación CI | `.github/workflows/sync-prices.yml` | Cron diario, tests, ejecuta scrapers, build, commit/push, notificación Telegram |
| Recolección | `scripts/scrapers/sync_verified_prices.py` (+ scrapers individuales legacy) | 9 colectores de cadenas, validación regional, normalización, merge |
| Almacenamiento operativo | `src/data/live-prices.json`, `price-history.json.gz` | Snapshot vigente + histórico comprimido |
| Datos derivados públicos | `public/data/live-prices.json`, `public/history-summary.json`, `src/data/branches.json`, `src/data/sources.json` | Copia pública para el frontend; resumen de historial |
| Frontend | `src/` (React+Vite) | Vista, búsqueda, mapa, canasta, ofertas, historial por producto |
| Complementario (inactivo) | Supabase REST (products, price_observations, supermarkets, price_history) | Lectura opcional fusionada; sin escritura desde GHA |

---

## C. Inventario técnico

### Carpetas principales

| Ruta | Responsabilidad | Estado |
|---|---|---|
| `.github/workflows/` | CI/CD de sincronización de precios | Activo (1 workflow) |
| `scripts/scrapers/` | Colectores de precios por cadena | Activo (orquestador + scrapers individuales legacy) |
| `scripts/supabase/` | Esquema SQL y migración (no ejecutados desde GHA) | Documental / residual |
| `scripts/build-history.mjs`, `history-summary.mjs` | Genera `public/data/` y `public/history-summary.json` | Activo (prebuild) |
| `scripts/notify_telegram.py` | Reporte a Telegram desde GHA | Activo |
| `src/` | Aplicación React + Vite | Activo |
| `src/data/` | JSON de precios, sucursales, fuentes, stub, database (datos de prueba) | Activo |
| `src/services/` | productService, historyService | Activo |
| `src/utils/` | dataQuality (priceIsUsable), catalogViews, etc. | Activo |
| `tests/` | Pruebas Python y Node | Activo (54 Python, 35 Node) |
| `public/` | Archivos estáticos servidos por Vercel | Activo |
| `agent_memory/` | Memoria compartida entre agentes | Activo |

### Archivos clave y responsabilidad

| Archivo | Lenguaje | Responsabilidad | Estado |
|---|---|---|---|
| `.github/workflows/sync-prices.yml` | YAML | Workflow CI: tests, sync, build, commit/push, Telegram | Activo |
| `scripts/scrapers/sync_verified_prices.py` | Python | Orquestador de los 9 colectores, merge, historial, reporte de resultado | Activo |
| `scripts/scrapers/coto_scraper.py` | Python | Scraper alternativo de Coto (legacy, no usado por el workflow) | Legacy |
| `scripts/scrapers/la_anonima_scraper.py` | Python | Scraper alternativo de La Anónima (legacy) | Legacy |
| `scripts/scrapers/vtex_changomas.py` | Python | Módulo VTEX ChangoMás (legacy) | Legacy |
| `scripts/scrapers/cooperativa_obrera_api.py` | Python | API Coope (legacy) | Legacy |
| `scripts/scrapers/vital_scraper.py` | Python | Scraper Vital (legacy) | Legacy |
| `scripts/scrapers/collect_carrefour.py` | Python | Colector Carrefour (legacy) | Legacy |
| `scripts/scrapers/sepa_api.py` | Python | API SEPA/Superprecio (legacy) | Legacy |
| `scripts/scrapers/sync_neuquen_prices.py` | Python | Pipeline centralizador alternativo (legacy) | Legacy |
| `scripts/scrapers/run_all_scrapers.py` | Python | Consolidador de scrapers individuales (legacy) | Legacy |
| `scripts/scrapers/probe_yaguar.py` | Python | Colector read-only de Yaguar (cuarentena) | Cuarentena |
| `scripts/build-history.mjs` | Node | Genera public/data/ y public/history-summary.json | Activo (prebuild) |
| `scripts/history-summary.mjs` | Node | Resume historial para gráfico público (filtra yaguar/coto/vea/diarco) | Activo |
| `scripts/notify_telegram.py` | Python | Reporte de estado por Telegram | Activo |
| `scripts/supabase/schema.sql` | SQL | Esquema Supabase (supermarkets, products, price_observations, price_history + RLS + datos testigo) | Documental |
| `scripts/supabase/sync_migration.sql` | SQL | Migración (no ejecutada desde GHA) | Residual |
| `src/services/productService.ts` | TypeScript | Fusiona JSON estático + Supabase; fetchLiveRadarData | Activo |
| `src/services/historyService.ts` | TypeScript | Carga /history-summary.json | Activo |
| `src/utils/dataQuality.ts` | TypeScript | priceIsUsable (frescura 72h/168h, reglas por cadena), mergePrices | Activo |
| `src/data/database.ts` | TypeScript | INITIAL_PRODUCTS / INITIAL_PRICE_OBSERVATIONS (datos de prueba/stub) | Activo (stub) |
| `src/data/live-prices.json` | JSON | Snapshot vigente de precios (12.806 productos / 13.831 obs) | Activo |
| `src/data/price-history.json.gz` | JSON gzip | Histórico de cotizaciones | Activo |
| `src/data/stub-live-prices.json` | JSON | Stub vacío inyectado por Vite en el bundle | Activo (build) |
| `src/data/branches.json`, `src/data/sources.json` | JSON | Derivados del snapshot (sucursales y estado de fuentes) | Derivados |
| `src/data/supermarkets.ts` | TypeScript | Definición de sucursales físicas (incluye Vea/Diarco filtradas por isActiveChain) | Activo |
| `src/types/index.ts` | TypeScript | Tipos: SupermarketId, Product, PriceObservation, etc. | Activo |
| `src/App.tsx`, `src/components/*` | TypeScript/React | Interfaz de usuario | Activo |
| `vite.config.ts` | TypeScript | Plugin `stub-live-prices-bundle` sustituye live-prices.json por stub en el build | Activo |
| `tests/test_*.py` | Python | Pruebas de importación, calidad, sincronización, Yaguar, Carrefour | Activo (54 OK) |
| `tests/*.test.cjs` | Node | Pruebas de calidad de datos, historial, catálogo, lector de códigos | Activo (35 OK) |

### Tecnologías y versiones

| Tecnología | Versión | Finalidad | Estado |
|---|---|---|---|
| React | 18.3.1 | Interfaz de usuario | Activo |
| Vite | 6.1.0 | Build y servidor de desarrollo | Activo |
| TypeScript | ~5.7.2 | Tipado del frontend | Activo |
| Tailwind CSS | 3.4.17 | Estilos | Activo |
| Leaflet / react-leaflet | 1.9.4 / 4.2.1 | Mapa de sucursales | Activo |
| gsap | 3.15.0 | Animaciones | Activo |
| recharts | 2.15.1 | Gráficos de historial | Activo |
| html5-qrcode | 2.3.8 | Lector de códigos de barras | Activo |
| @supabase/supabase-js | 2.118.0 | Cliente Supabase (lectura opcional) | Configurado, datos estancados |
| Python | 3.12 | Scrapers y orquestador de precios | Activo |
| GitHub Actions | — | CI/CD diario | Activo |
| Vercel | — | Hosting y auto-deploy | Activo |
| n8n / Render | — | Supervisor externo (suspendido pendiente) | Bloqueado / no confirmado |
| Telegram Bot API | — | Notificaciones de sync | Activo (secretos en GHA) |

---

## D. Causa raíz

El síntoma reportado ("GitHub Actions indica éxito/success pero la aplicación muestra actualizaciones incompletas y cotizaciones vencidas") tiene **cuatro causas raíz confirmadas**, ninguna de ellas exclusiva:

1. **`continue-on-error: true` oculta fallos parciales** (`.github/workflows/sync-prices.yml:32`). El paso `sync` nunca falla el workflow aunque todas las fuentes fallen; el workflow prosigue a build, commit y push. El paso de aviso (`exit 1`, línea 56-59) solo se ejecuta si `steps.sync.outcome == 'failure'`, condición que `continue-on-error` impide que se cumpla. Resultado: un workflow con La Anónima y Yaguar al 403 termina con `success`.

2. **`report_sync_outcome` solo falla si no hay precios nuevos en absoluto** (`sync_verified_prices.py:1166-1189`). Devuelve `status='error'` (exit 1) solo cuando `new_prices == 0`. Si al menos una cadena entrega precios, el estado es `ok` o `partial`, se considera éxito y se notifica como tal a Telegram. Los fallos de fuentes individuales (403, recortes, errores de identidad) se reportan como advertencias (`::warning::`) pero no como fallo del workflow.

3. **Ventana de frescura 72 h sin fallback visible** (`src/utils/dataQuality.ts:16-29`, `priceIsUsable`). Los precios dejan de considerarse "usables" al cumplir 72 h (Makro: 168 h). Si una fuente falla un día, sus precios vencen y desaparecen de la vista, sin que el workflow lo marque como fallo ni que la UI muestre un banner de degradación específico por cadena (solo existe un aviso genérico en CoveragePanel).

4. **Inconsistencia Coto: descuentos publicados pero rechazados como usables.** El colector de Coto (`coto_record`, líneas 720-725) guarda precios con `discount_percentage` y `promo_label='Oferta Coto'` cuando `regular > current`, pero `priceIsUsable` (`dataQuality.ts:19`) rechaza cualquier observación de Coto con `current_price < regular_price`. Esos precios quedan guardados en el JSON pero no se muestran como ofertas vigentes en el frontend.

Factores agravantes (no causas raíz por sí solos, pero relevantes):
- **Desfasaje local vs remoto:** HEAD local `39e7a25`, origin/main `f4aef41`. El auto-deploy de Vercel compila la rama de GitHub, que puede estar desactualizada respecto al desarrollo local.
- **Supabase estancado:** 7 productos, 14 observaciones, historial vacío, último `updated_at` 2026-10-27. No participa en la actualización diaria.
- **Stub de Vite:** `vite.config.ts` sustituye `live-prices.json` por `stub-live-prices.json` (vacío) en el bundle del cliente; el archivo público real se sirve por separado desde `public/data/`.

---

## E. Registro de hallazgos

| ID | Área | Gravedad | Archivo y línea | Evidencia | Causa | Consecuencia | Solución propuesta | Dependencias | Riesgos | Pruebas necesarias | Estado |
|---|---|---|---|---|---|---|---|---|---|---|---|
| H1 | CI / Workflow | Crítica | `.github/workflows/sync-prices.yml:32,56-59` | `continue-on-error: true` en paso `sync`; paso de aviso condicionado a `steps.sync.outcome=='failure'` (nunca se cumple); `report_sync_outcome` solo falla si `new_prices==0` | Diseño del workflow que oculta fallos parciales | GitHub Actions reporta `success` con fuentes incompletas; los precios vencen sin alerta | Revisar semántica de éxito/fallo: fallar el workflow si alguna fuente activa devuelve `error` o si hay precios vencidos por ventana; separar "parcial con advertencia" de "éxito pleno" | Tests de sync, Telegram | Cambiar comportamiento de CI puede romper notificaciones existentes | Ejecutar workflow con una fuente fallida y verificar que se marque fallo | Confirmado |
| H2 | Calidad de datos | Alta | `src/utils/dataQuality.ts:19` | `priceIsUsable` rechaza Coto si `current_price < regular_price` | Regla D4 aplicada como filtro duro en lectura | Precios de Coto con descuento legítimo se guardan pero no se muestran como ofertas | Unificar criterio: si el colector valida el descuento, permitirlo; si no, no guardarlo como oferta | Colector Coto, D4 | Mostrar precios inconsistentes con la política de descuentos | Prueba unitaria de priceIsUsable con Coto con descuento | Confirmado (AUDIT_MEM-002 P0) |
| H3 | Fuente externa | Alta | `scripts/scrapers/sync_verified_prices.py` (collect_la_anonima, collect_yaguar) | `la_anonima` y `yaguar` devuelven `HTTP Error 403: Forbidden` en sync del 27-11; último éxito 26-11 | Cloudflare bloquea runners de nube; La Anónima requiere Chrome 131 + Client Hints; Yaguar geobloquea fuera de EZE | Las 616 (La Anónima) y ~1.700 (Yaguar) cotizaciones vencen tras 72 h y desaparecen de la vista | Proxy residencial argentino / runner self-hosted para Yaguar; mantener User-Agent Chrome 131 en La Anónima; monitoreo de 403 | Acceso a red, secretos | Pérdida de cobertura de 2 cadenas | Verificar recuperación de 200 en runners | Confirmado (datos sources.json 27-11) |
| H4 | Calidad de datos | Media | `scripts/scrapers/sync_verified_prices.py:1215-1235` | 33 errores "Presentación contradictoria" en Carrefour, 56 en Jumbo, 10 en ChangoMás, 1 en Vital, 83 recortes en Coto | EAN compartido entre cadenas con presentación (unidad/net_content) distinta → guard de identidad descarta SKUs | Productos válidos de una cadena no se importan porque otro comercio ya usa ese EAN con distinta presentación | Revisar el guard de presentación: permitir ID por cadena cuando la presentación difiera, o unificar por EAN con metadatos de presentación | DECISIONS D8/D13 | Pérdida de cobertura por cadena; duplicación lógica | Prueba unitaria del merge por EAN con presentación distinta | Confirmado (sources.json 27-11) |
| H5 | Almacenamiento | Media | `src/utils/dataQuality.ts:23` | Ventana de 72 h (Makro 168 h) sin banner de caducidad por cadena | Diseño de frescura | Si el cron falla ≥1 día, los precios de esa cadena dejan de verse; usuario percibe "actualización incompleta" | Banner de caducidad por fuente en CoveragePanel; métrica de vigencia en reporte de Telegram | UI, CoveragePanel | Ninguna (mejora de transparencia) | Verificar banner cuando una fuente supera 72 h | Confirmado (datos y código) |
| H6 | Infraestructura | Media | `src/lib/supabase.ts`, `scripts/supabase/schema.sql` | Supabase: 7 productos, 14 observaciones, price_history=0, último updated_at 2026-10-27; GHA no ejecuta SQL | Supabase no es parte del pipeline de actualización diaria | Datos de Supabase están desfasados; no es fuente de verdad | Definir si Supabase se reactiva como escritura o se retira el código residual de lectura | Usuario (D20 pendiente) | Confusión sobre fuente de verdad | Verificar REST count=exact de las 4 tablas | Confirmado (HANDOFF AUDIT-ARCH-GAMMA-001) |
| H7 | Build / Bundle | Media | `vite.config.ts:9-19` | Plugin `stub-live-prices-bundle` sustituye live-prices.json por stub vacío en el bundle de cliente | Optimización de bundle | En desarrollo/preview el bundle no trae catálogo real; se sirve por separado desde public/data/ | Documentar el comportamiento; asegurar que Vercel sirve public/data/live-prices.json (ya verificado HTTP 200) | build-history.mjs | Confusión entre bundle y archivo público | Verificar GET /data/live-prices.json en producción | Confirmado |
| H8 | Datos de prueba | Baja | `src/data/database.ts` | INITIAL_PRICE_OBSERVATIONS con `source_url` apuntando a `radar-precios-neuquen.vercel.app` (sitio propio) y descuentos hasta 50 % sin validación D4 | Datos de prueba/legacy en el stub | `priceIsUsable` rechaza source_url del propio sitio (línea 28); estos registros no son usables pero permanecen en INITIAL | Revisar o desactivar INITIAL_PRICE_OBSERVATIONS como stub | Ninguna | Ruido en datos de desarrollo | Prueba de que INITIAL no se mezcla como vigente | Confirmado (código) |
| H9 | Operaciones | Media | `agent_memory/` (N8N-SUSPEND-001) | Suspensión de supervisor n8n `NDmaVtAgEiHTECG6` solicitada 26-11, no confirmada (timeout de navegador) | No se envió Unpublish | n8n puede seguir ejecutándose; gasto en Render (512 MB) | Completar despublicación de n8n o confirmar estado; no tocar Render ni GHA | Acceso a n8n | Supervisor fantasma ejecutándose | Verificar estado Published/Unpublished en n8n | Pendiente (bloqueado) |
| H10 | Datos | Baja | `scripts/scrapers/precios_consolidados_neuquen.json` | Archivo consolidado con 67 observaciones, fecha 2026-10-30, desactualizado | Archivo legacy no usado por el pipeline principal | Confusión potencial sobre fuente de datos | Documentar que no es usado por el workflow o retirar | Ninguna | Ninguna | Verificar que ningún proceso lo lea | Confirmado |

---

## F. Estado por supermercado

| Supermercado | Fuente / método | Función colectora | Productos en catálogo | Cotizaciones vigentes (sync 27-11) | Estado fuente | Último éxito | Problemas detectados |
|---|---|---|---|---|---|---|---|
| Coto | Constructor.io `ac.cnstrc.com/search` (key pública del sitio) + lista de sucursales | `collect_coto` | 8.114 | 7.203 (partial) | partial | 27-11 00:13Z | 83 recortes de página (14 términos al tope 100×4); descuentos globales no atribuidos a sucursal 185 (D4); priceIsUsable rechaza descuentos de Coto |
| Yaguar | WooCommerce Store API `/neuquen/wp-json/wc/store/v1/products` | `collect_yaguar` | 1.925 | 0 (error 403) | error | 26-11 23:07Z | Geobloqueo Cloudflare fuera de EZE en runners de nube; requiere proxy residencial argentino |
| Cooperativa Obrera | API `api.lacoopeencasa.coop/api/`, local 124 | `collect_coope` | 1.069 | 800 (ok) | ok | 27-11 00:13Z | cod_interno no es EAN; promos requieren validar semántica |
| La Anónima | HTML `/buscar/<término>` + EAN en ficha de detalle | `collect_la_anonima` | 957 | 0 (error 403) | error | 26-11 23:07Z | 403 en runners de nube; resuelto local con Chrome 131 + Client Hints |
| Carrefour | API VTEX `/api/catalog_system/pub/products/search` + simulación CP 8300 | `collect_carrefour` | 703 | 475 (partial) | partial | 27-11 00:13Z | 33 errores de identidad (EAN compartido) |
| Jumbo | API VTEX + simulación local seller `jumboargentinaj5216neuquen` | `collect_jumbo` | 560 | 350 (partial) | partial | 27-11 00:13Z | 56 errores de identidad; validación `jumbo_quote_is_local` |
| ChangoMás | API VTEX + simulación sucursal 3608 CP 8300 | `collect_mas` | 336 | 190 (partial) | partial | 27-11 00:13Z | 10 errores de identidad; seller local obligatorio |
| Vital | API VTEX + simulación seller `arvitalne` CP 8300 | `collect_vital` | 131 | 93 (partial) | partial | 27-11 00:13Z | 1 error de identidad |
| Makro | Lista diaria HTML `/canastabasicaneuquen/` + vigencia legal pie de página | `collect_makro` | 36 | 36 (ok) | ok | 27-11 00:13Z | Lista puede quedar desactualizada en encabezado; se valida rango legal |
| Vea | — | (ninguna) | — | — | pending (excluido) | — | Excluido por decisión de producto (D3); no entrega en CP 8300 |
| Diarco | — | (ninguna) | — | — | pending (excluido) | — | Excluido por decisión de producto (D3); sin sucursal en Neuquén Capital |

Nota: "Productos en catálogo" = observaciones totales almacenadas (incluye histórico de esa cadena aún en ventana); "Cotizaciones vigentes (sync 27-11)" = precios nuevos del sync del 27-11.

---

## G. Estado de Data Science

| Área | Qué existe | Archivos | Operativo | Faltan |
|---|---|---|---|---|
| Data Collection | Scrapers de 9 cadenas, validación regional, normalización | `scripts/scrapers/` | Sí (7 de 9 activas) | Recuperar La Anónima/Yaguar en runners de nube; Coto sin recortes |
| Data Engineering | Pipeline Python, limpieza, transformación, validación, merge, historial gzip | `sync_verified_prices.py`, `dataQuality.ts` | Sí | Protección contra fallos silenciosos; clasificación de resultados por fuente |
| Data Storage | JSON versionados + gzip; Supabase complementario estancado | `src/data/`, `scripts/supabase/` | Sí (JSON) / No (Supabase) | Definir escritura a Supabase o retirar código residual |
| Datasets | live-prices.json, price-history.json.gz, stub, precios_consolidados_neuquen.json (legacy, 67 obs) | `src/data/`, `scripts/scrapers/` | Sí | precios_consolidados_neuquen.json desactualizado (30-10) |
| Data Analysis | comparador por tienda, mapa, canasta, ofertas ranking | `src/components/`, `src/utils/` | Sí | Estadísticas de evolución por producto, alertas de precios |
| Data Science | Ningún modelo de ML ni análisis exploratorio automatizado | — | No | Todo |
| Machine Learning | Ninguno | — | No | Todo (no justificado aún) |
| Price Intelligence | Comparador de precios, canasta optimizada, ofertas | `basketOptimizer.ts`, `DealsRankingSection` | Sí (básico) | Alertas, recomendaciones de ahorro |

No hay algoritmos de Machine Learning entrenados; solo reglas de comparación y estadísticas básicas (prompt maestro §484).

---

## H. Arquitectura modular propuesta

Estructura futura recomendada (sin mover archivos aún):

```
.github/workflows/        # CI: sync-prices.yml, validación, reporte
src/
  data_collection/        # scrapers por cadena (uno por fuente)
  data_engineering/       # sync_orchestrator.py, validators, normalizers, merge
  data_storage/           # live-prices.json, price-history.json.gz, atomic writes
  datasets/               # históricos, consolidated legacy
  data_analysis/          # priceAnalyzer, comparador, estadísticas
  price_intelligence/     # ofertas, canasta, alertas de ahorro
  monitoring/             # salud de fuentes, vigencia, banner de caducidad
  security/               # validación de tokens, RLS, secrets
  frontend/               # App.tsx, componentes, services, utils
  tests/                  # pruebas unitarias e integración
docs/                     # AUDIT_REPORT, PROJECT_STRUCTURE, ARCHITECTURE, etc.
agent_memory/             # HANDOFF, CURRENT_STATE, TASKS, DECISIONS, LEARNINGS, REGLAS_TRABAJO
```

Responsabilidades: `data_collection` recolecta; `data_engineering` valida, transforma y mergea; `data_storage` atómicamente escribe JSON/gzip; `frontend` consume `/data/live-prices.json` y `/history-summary.json`; `monitoring` supervisa frescura y fallos. Orquestador: `sync_verified_prices.py` (o sucesor en `data_engineering`). Riesgo de reorganización: romper imports relativos y rutas absolutas (`/home/rodrigo/...` en `run_all_scrapers.py`).

---

## I. Tecnologías recomendadas

| Tecnología | Problema que resuelve | Por qué necesaria | Alternativa actual | Memoria | Complejidad | Costo | Riesgo | Etapa |
|---|---|---|---|---|---|---|---|---|
| Proxy residencial argentino / runner self-hosted | Desbloquear Yaguar en runners de nube (geobloqueo EZE) | Cobertura de Yaguar sin depender de IP local | Recuperar solo localmente | Baja | Media | Baja | Media | 1-2 |
| n8n despublicado / Render liberado | Eliminar gasto OOM 512 MB y supervisor fantasma | GHA + Telegram ya cubre supervisión | n8n activo pendiente | Baja | Baja | Baja | Baja | 2 |
| Pandas/Polars (opcional) | Análisis de series de precios, detección de anomalías | Data Science futuro | JSON puro + Python | Media | Media | Media | Baja | 10-11 |
| DuckDB (opcional) | Consultas analíticas sobre histórico gzip | Histórico grande | Lectura JSON en memoria | Media | Media | Baja | Baja | 10 |

Priorizar herramientas gratuitas y sin tokens de IA (prompt maestro §584).

---

## J. Hoja de ruta de implementación

| Prioridad | Etapa | Objetivo | Tareas principales | Archivos afectados | Dependencias | Riesgos | Pruebas | Criterio de finalización |
|---|---|---|---|---|---|---|---|---|
| 1 | Auditar/documentar arquitectura (esta entrega) | Comprender estado real | Informe de auditoría, inventario, causa raíz | `docs/*`, `agent_memory/*` | — | Ninguna | Revisión de evidencia | Informe entregado y verificado |
| 2 | Corregir causas de actualizaciones incompletas | Que GHA no oculte fallos parciales | Revisar `continue-on-error`, `report_sync_outcome`, paso de aviso; banner de caducidad por fuente | `.github/workflows/sync-prices.yml`, `sync_verified_prices.py`, `dataQuality.ts`, UI | Usuario autoriza cambio de CI | Cambiar semántica de CI | Simular fallo de fuente y verificar que workflow marque fallo | GHA distingue éxito pleno de parcial con advertencia |
| 3 | Perfeccionar Data Pipeline de Python | Recuperar La Anónima/Yaguar; reducir errores de identidad | Proxy residencial para Yaguar; User-Agent Chrome 131 para La Anónima; revisar guard de identidad EAN | `sync_verified_prices.py` | Acceso de red, usuario autoriza | Fallos externos persistentes | Pruebas de scraping en vivo | 9 cadenas con datos o error declarado claramente |
| 4 | Garantizar sincronización Supabase/frontend | Definir Supabase como escritura o retirar residual | Decidir arquitectura Supabase; limpiar código de lectura si no se usa | `src/lib/supabase.ts`, `productService.ts`, `schema.sql` | Usuario (D20) | Datos desfasados | Verificar REST de Supabase | Decisión documentada y aplicada |
| 5 | Reforzar GHA como supervisor interno | Validación del pipeline, reintentos, notificaciones | Reintentos controlados por fuente, clasificación de resultados, protección de precios anteriores | `.github/workflows/sync-prices.yml`, `notify_telegram.py` | Etapa 2 | Sobrecarga de CI | Ejecutar workflow con fallos simulados | Reporte diario confiable en Telegram |
| 6 | Simplificar n8n como supervisor externo | Despublicar n8n; verificar Render | Completar suspensión de n8n; confirmar no hay ejecuciones en curso | `agent_memory/` (registro) | Acceso a n8n | Supervisor fantasma | Verificar estado en n8n | n8n despublicado o estado confirmado |
| 7 | Verificar seguridad y respaldos | RLS, secrets, variables de entorno, backups | Auditar claves expuestas, proteger service_role, verificar respaldos | `supabase.ts`, `.env.local`, GitHub Secrets | — | Exposición de credenciales | Revisar que no se impriman tokens | Informe de seguridad |
| 8 | Pruebas de extremo a extremo | Reconstruir recorrido precio → usuario | Rastrear cotizaciones representativas fuente → vista | `tests/` | Etapas 2-4 | Ninguna | E2E con datos reales (solo lectura) | Recorrido documentado y verificado |
| 9 | Arquitectura modular progresiva | Mantenibilidad | Reorganizar carpetas progresivamente sin romper imports | `src/`, `scripts/` | Etapa 8 | Romper imports | Tests de integración | Estructura modular funcionando |
| 10 | Dataset histórico | Preservar y optimizar histórico | Histórico gzip ya activo; considerar lazy load de live-prices | `public/data/`, `build-history.mjs` | — | Tamaño de bundle | Verificar tamaño del bundle | Histórico accesible sin inflar bundle |
| 11-14 | Data Science, ML, plataforma de inteligencia | Análisis avanzado, modelos, recomendaciones | Solo cuando esté justificado (prompt maestro §584) | — | Etapas previas | Over-engineering | — | Roadmap futuro |

---

**Fin del informe de auditoría.** Pendiente: autorización del usuario para comenzar las reparaciones (etapa 2 en adelante). No se ha modificado código, datos, workflows, Supabase ni producción.
