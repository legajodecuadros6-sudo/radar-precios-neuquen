# ARCHITECTURE.md — Arquitectura y conexiones actuales del Radar de Precios

> Documentación de solo lectura generada durante la auditoría integral. No se modificó código ni infraestructura.

## Visión general

El Radar de Precios Neuquén es una aplicación React + Vite publicada en Vercel que muestra precios de supermercados de Neuquén Capital (CP 8300). Los precios se recolectan diariamente mediante scrapers Python orquestados en GitHub Actions, se consolidan en archivos JSON versionados en Git, y se sirven como archivos estáticos al frontend. Supabase está configurado pero no participa en la actualización diaria.

## Diagrama de arquitectura (texto)

```
┌─────────────────────────────────────────────────────────────────────┐
│                      PROGRAMACIÓN (CI/CD)                           │
│  .github/workflows/sync-prices.yml                                  │
│  - cron: 0 11 * * *  (08:00 ART)                                    │
│  - workflow_dispatch (manual)                                       │
│  - pasos: tests Python/Node → sync_verified_prices.py → build       │
│           → verificación paridad catálogo → commit/push             │
│           → notify_telegram.py (si: always)                         │
└──────────────────────────┬──────────────────────────────────────────┘
                           │ commit / push
                           ▼
┌─────────────────────────────────────────────────────────────────────┐
│                    REPOSITORIO GITHUB (origin/main)                 │
│  src/data/live-prices.json     (snapshot vigente)                   │
│  src/data/price-history.json.gz  (histórico comprimido)             │
│  src/data/sources.json           (estado de fuentes)                │
│  src/data/branches.json          (sucursales)                       │
└──────────────────────────┬──────────────────────────────────────────┘
                           │ auto-deploy (Vercel desde Git)
                           ▼
┌─────────────────────────────────────────────────────────────────────┐
│                      VERCEL (producción)                            │
│  https://radar-precios-neuquen.vercel.app                           │
│  Sirve: index.html, bundle JS, public/data/live-prices.json,        │
│         public/history-summary.json                                 │
└──────────────────────────┬──────────────────────────────────────────┘
                           │ fetch /data/live-prices.json
                           ▼
┌─────────────────────────────────────────────────────────────────────┐
│                    FRONTEND (React + Vite, navegador)               │
│  src/services/productService.ts                                     │
│    - fetch('/data/live-prices.json') → buildRadarData()             │
│    - si Supabase configurado: mergeCloudData() (lectura opcional)   │
│    - filtro priceIsUsable() (dataQuality.ts): 72h/168h, verificación│
│  src/services/historyService.ts                                     │
│    - fetch('/history-summary.json')                                 │
│  src/components/ (vista, mapa, canasta, ofertas, búsqueda)          │
│  Canasta → localStorage                                             │
└─────────────────────────────────────────────────────────────────────┘
```

## Flujo de datos (end-to-end, solo lectura)

```
Trigger (cron 11:00 UTC / workflow_dispatch)
        │
        ▼
GitHub Actions checkout + setup Python/Node + npm ci
        │
        ├─► tests: unittest discover (Python) + node --test (Node)
        │
        ├─► python3 scripts/scrapers/sync_verified_prices.py
        │     ├─ collect_coope       → API La Coope en Casa (local 124, Neuquén)
        │     ├─ collect_mas         → VTEX ChangoMás (simulación sucursal 3608, CP 8300)
        │     ├─ collect_makro       → HTML lista diaria /canastabasicaneuquen/ (vigencia 7d)
        │     ├─ collect_vital       → VTEX Vital (simulación seller arvitalne, CP 8300)
        │     ├─ collect_yaguar      → WooCommerce Store API /neuquen/ (geobloqueado en nube)
        │     ├─ collect_la_anonima  → HTML /buscar/ + EAN en ficha (403 en runners de nube)
        │     ├─ collect_coto        → Constructor.io ac.cnstrc.com (sucursal 185, Neuquén)
        │     ├─ collect_jumbo       → VTEX Jumbo (simulación seller local, Portal Patagonia)
        │     └─ collect_carrefour   → VTEX Carrefour (simulación CP 8300, Centro/Antártida)
        │     → merge_observations: conserva histórico, no borra precios previos
        │     → atomic_json: escribe live-prices.json y price-history.json.gz
        │     → report_sync_outcome: clasifica ok / partial / error
        │
        ├─► npm run build (prebuild ejecuta build-history.mjs)
        │     prebuild: copia live-prices.json → public/data/
        │     prebuild: genera history-summary.json, branches.json, sources.json
        │
        ├─► commit + push a origin/main (solo si hay diff)
        │
        ├─► notify_telegram.py (si: always) → reporte a Telegram
        │
        └─► paso "Avisar si falló la sincronización": exit 1
              solo si steps.sync.outcome == 'failure' (ocultado por continue-on-error)
        │
        ▼
Vercel auto-deploy desde origin/main
        │
        ▼
Usuario navega https://radar-precios-neuquen.vercel.app
        │
        ▼
Frontend lee /data/live-prices.json (fetch, cache no-cache)
        │
        ├─► productService.buildRadarData() fusiona INITIAL_PRODUCTS (stub) + snapshot
        ├─► priceIsUsable() filtra: cadena activa, is_verified, no demo, branch_id,
        │     precio > 0, fecha ≤ ahora y ≤ 72h (168h Makro), fuente HTTPS propia,
        │     reglas especiales (Yaguar price_validation=local_unit_price,
        │     Coto sin descuento, Carrefour source_url carrefour.com.ar)
        ├─► opcional: mergeCloudData() con Supabase (products, price_observations,
        │     supermarkets) si VITE_SUPABASE_URL configurado
        └─► Render: catálogo, búsqueda, mapa, canasta, ofertas, historial
```

## Puntos de conexión y credenciales (sin revelar valores)

| Conexión | Protocolo | Origen | Destino | Credenciales |
|---|---|---|---|---|
| GitHub Actions → GitHub | HTTPS (git) | Runner GHA | origin/main | `contents: write` (token de GHA) |
| GitHub Actions → Telegram | HTTPS | notify_telegram.py | api.telegram.org | `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID` (GitHub Secrets) |
| Scrapers → tiendas | HTTPS | sync_verified_prices.py | coto.com.ar, laanonima.com.ar, yaguar.com.ar, masonline.com.ar, carrefour.com.ar, jumbo.com.ar, vital.com.ar, makro.com.ar, api.lacoopeencasa.coop | Ninguna (públicos); User-Agent personalizado |
| Frontend → archivos estáticos | HTTPS | Navegador | Vercel public/data/ | Ninguna |
| Frontend → Supabase | HTTPS (REST) | Navegador (si configurado) | Supabase project | `VITE_SUPABASE_URL`, `VITE_SUPABASE_ANON_KEY` (Vite env, solo lectura anon) |

## Supabase (complementario, no parte del pipeline diario)

- Tablas: `supermarkets` (15), `products` (7), `price_observations` (14), `price_history` (0).
- Último `updated_at` de `price_observations`: 2026-10-27T01:14:06Z.
- RLS habilitado con políticas de lectura pública en las 4 tablas.
- `price_observations` tiene `UNIQUE (product_id, supermarket_id)`: una sola observación vigente por producto+sucursal (no histórico).
- El workflow de GitHub Actions **no ejecuta SQL ni escribe a Supabase**.
- `sync_migration.sql` existe pero no se ejecuta desde GHA.

## Límites y cuellos de botella conocidos

1. **Ventana de frescura 72 h** (`priceIsUsable`): precios vencen y desaparecen de la vista si no hay sync exitoso. Makro tiene 168 h.
2. **Bundle**: `live-prices.json` pesa 13,6 MB; el bundle de build ~12,5 MB. El stub de Vite vacía el catálogo en el bundle del cliente; el archivo real se sirve desde `public/data/`.
3. **Desfasaje local vs remoto:** HEAD local `39e7a25` ≠ origin/main `f4aef41`. El auto-deploy de Vercel compila la rama de GitHub, no el estado local sin pushear.
4. **Scrapers individuales legacy** (`coto_scraper.py`, `la_anonima_scraper.py`, etc.) duplican lógica del orquestador principal y no son invocados por el workflow.
