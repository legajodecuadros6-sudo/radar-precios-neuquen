# PROJECT_STRUCTURE.md — Estructura real del proyecto Radar de Precios

> Generado a partir de inspección de solo lectura del árbol de archivos (sin `node_modules` ni `.git/objects`). Rama `main`, HEAD `39e7a25`. No se movió ni reorganizó ningún archivo.

## Árbol de carpetas y archivos (resumido)

```
radar-precios/                         # Repositorio raíz
├── .github/
│   └── workflows/
│       └── sync-prices.yml            # CI/CD: cron 11:00 UTC, tests, sync, build, commit/push, Telegram
├── .vercel/
│   ├── project.json                   # Proyecto vinculado a Vercel
│   └── README.txt
├── agent_memory/                      # Memoria compartida entre agentes (solo escritura autorizada)
│   ├── CURRENT_STATE.md
│   ├── TASKS.md
│   ├── DECISIONS.md
│   ├── LEARNINGS.md
│   ├── REGLAS_TRABAJO.md
│   ├── HANDOFF.md                     # Relevo vigente
│   ├── AUDIT_MEM-002.md
│   └── history/                       # Relevos previos archivados (inmutables)
│       ├── 2026-11-03_0430_GLM_OpenCode.md
│       ├── 2026-11-03_0955_Antigravity_Gemini.md
│       ├── 2026-11-03_1500_Antigravity_Gemini.md
│       ├── 2026-11-23_230207_Codex_GPT6_LEGAL-LORNAS-001.md
│       ├── 2026-11-26_191618_Codex_GPT6_HANDOFF_PREVIO_LEGAL-LORNAS-001.md
│       ├── 2026-11-26_191618_Codex_GPT6_N8N-HANDOFF-001.md
│       ├── 2026-11-26_205225_Codex_GPT6_N8N-SUSPEND-001.md
│       ├── 2026-11-26_2300_Antigravity_Gemini_GHA_SUPERVISOR_SYNC005.md
│       └── 2026-11-27_001637_Codex_GPT6_*.md (x3)
├── docs/                              # Documentación de auditoría (esta entrega)
│   ├── AUDIT_REPORT.md                # Informe completo de auditoría
│   └── PROJECT_STRUCTURE.md           # Este archivo
├── index.html                         # Punto de entrada Vite
├── INFORME_TECNICO_Y_ESTADO_DEL_PROYECTO.md  # Informe técnico previo (histórico)
├── package.json                       # Dependencias Node y scripts (dev, build, prebuild/predev)
├── package-lock.json
├── postcss.config.js
├── public/                            # Archivos estáticos servidos por Vercel
│   ├── data/
│   │   ├── live-prices.json           # Copia del snapshot vigente (copiada por build-history.mjs)
│   │   └── (otro contenido estático)
│   ├── history-summary.json           # Resumen del historial de precios (generado por build-history.mjs)
│   ├── indumentaria-lornas/           # Sitio temporal Indumentaria Lornas (NO parte de Radar de Precios)
│   ├── meat-placeholder.svg
│   └── product-placeholder.svg
├── README.md
├── REVISION_LECTOR.md
├── scripts/
│   ├── build-history.mjs              # Genera public/data/live-prices.json, public/history-summary.json, branches.json, sources.json (prebuild)
│   ├── history-summary.mjs            # Resume historial para gráfico público (filtra cadenas/campos)
│   ├── imports/precios-template.csv   # Plantilla CSV de importación documentada
│   ├── notify_telegram.py             # Reporte de estado de sincronización a Telegram
│   ├── scrapers/
│   │   ├── sync_verified_prices.py    # ORQUESTADOR PRINCIPAL: 9 colectores, merge, historial, reporte de resultado
│   │   ├── coto_scraper.py            # Scraper alternativo de Coto (legacy, no usado por el workflow)
│   │   ├── la_anonima_scraper.py      # Scraper alternativo de La Anónima (legacy)
│   │   ├── vtex_changomas.py          # Módulo VTEX ChangoMás (legacy)
│   │   ├── cooperativa_obrera_api.py  # API Coope (legacy)
│   │   ├── vital_scraper.py           # Scraper Vital (legacy)
│   │   ├── collect_carrefour.py       # Colector Carrefour (legacy)
│   │   ├── sepa_api.py                # API SEPA/Superprecio (legacy)
│   │   ├── sync_neuquen_prices.py     # Pipeline centralizador alternativo (legacy)
│   │   ├── run_all_scrapers.py        # Consolidador de scrapers individuales (legacy, rutas externas al proyecto)
│   │   ├── probe_yaguar.py            # Colector read-only de Yaguar (cuarentena)
│   │   ├── precios_consolidados_neuquen.json  # Consolidado legacy, 67 obs, fecha 2026-10-30 (no usado por el workflow)
│   │   └── __pycache__/
│   └── supabase/
│       ├── schema.sql                 # Esquema Supabase (supermarkets, products, price_observations, price_history + RLS + datos testigo)
│       └── sync_migration.sql         # Migración (no ejecutada desde GHA)
├── src/                               # Aplicación React + Vite
│   ├── main.tsx
│   ├── App.tsx                        # Componente raíz: vistas, filtros, canasta, ofertas
│   ├── index.css
│   ├── vite-env.d.ts
│   ├── components/                    # Componentes de interfaz
│   │   ├── App.tsx-related: SearchAutocomplete, ProductCard, ProductDetailModal,
│   │   │   BarcodeScannerModal, SmartBasketDrawer, BasketContext, CoveragePanel,
│   │   │   DealsRankingSection, BentoDealsGrid, CategoryFilters, Header,
│   │   │   NeuquenMapModal, QuickActionCards
│   │   ├── BarcodeScannerModal.tsx
│   │   ├── BentoDealsGrid.tsx
│   │   ├── CategoryFilters.tsx
│   │   ├── CoveragePanel.tsx
│   │   ├── DealsRankingSection.tsx
│   │   ├── Header.tsx
│   │   ├── NeuquenMapModal.tsx
│   │   ├── ProductCard.tsx
│   │   ├── ProductDetailModal.tsx
│   │   ├── QuickActionCards.tsx
│   │   ├── SmartBasketDrawer.tsx
│   │   └── SearchAutocomplete.tsx
│   ├── context/BasketContext.tsx      # Canasta de compra (localStorage)
│   ├── data/                          # Datos y tipos
│   │   ├── database.ts                # INITIAL_PRODUCTS / INITIAL_PRICE_OBSERVATIONS / MOCK_PRICE_HISTORIES (stub de prueba)
│   │   ├── live-prices.json           # SNAPSHOT VIGENTE: 12.806 productos / 13.831 observaciones (27-11)
│   │   ├── price-history.json.gz      # Histórico comprimido de cotizaciones
│   │   ├── stub-live-prices.json      # Stub vacío inyectado por Vite en el bundle (vite.config.ts)
│   │   ├── branches.json              # Derivado del snapshot (sucursales)
│   │   ├── sources.json               # Derivado del snapshot (estado de fuentes)
│   │   ├── supermarkets.ts            # Definición de sucursales físicas (incluye Vea/Diarco, filtradas por isActiveChain)
│   │   └── database.ts                # (ver arriba)
│   ├── lib/supabase.ts                # Cliente Supabase (solo si VITE_SUPABASE_URL/ANON_KEY configurados)
│   ├── services/
│   │   ├── productService.ts          # buildRadarData, mergeCloudData, fetchLiveRadarData, localData
│   │   └── historyService.ts          # Carga /history-summary.json (historial por producto)
│   ├── types/index.ts                 # Tipos: SupermarketId, Product, PriceObservation, Branch, etc.
│   ├── utils/
│   │   ├── dataQuality.ts             # priceIsUsable (frescura 72h/168h), CHAIN_NAMES, mergePrices, matchesProduct
│   │   ├── catalogViews.ts            # catalogCategory, productImage, selectCatalogView, WHOLESALE_CHAINS
│   │   ├── basketOptimizer.ts         # Optimización de canasta por tienda
│   │   ├── catalogIndex.ts            # Índice de catálogo
│   │   ├── formatters.ts              # Formateo de precios y fechas
│   │   └── priceAnalyzer.ts           # Análisis de precios
│   └── vite-env.d.ts
├── tests/
│   ├── test_verified_import.py        # Pruebas del importador (CotoTests, YaguarTests, etc.)
│   ├── test_sync_outcome.py           # Pruebas de clasificación de resultado de sync (partial/error/ok)
│   ├── test_carrefour_collector.py    # Pruebas del colector Carrefour
│   ├── test_yaguar_probe.py           # Pruebas del colector Yaguar (cuarentena)
│   ├── barcode-scanner.test.cjs       # Lector de códigos de barras
│   ├── data-quality.test.cjs          # Calidad de datos
│   ├── history.test.cjs               # Historial
│   ├── catalog-loading.test.cjs       # Carga de catálogo
│   └── __pycache__/
├── tailwind.config.js
├── tsconfig.json
├── tsconfig.node.json
└── vite.config.ts                     # Vite: plugin stub-live-prices-bundle (sustituye live-prices.json en el bundle)
```

### Archivos generados/derivados (no editar manualmente)

- `src/data/branches.json` y `src/data/sources.json`: generados por `scripts/build-history.mjs` a partir de `live-prices.json`.
- `public/data/live-prices.json`: copia de `src/data/live-prices.json` (prebuild).
- `public/history-summary.json`: resumen del historial (prebuild).
- `dist/`: output de `npm run build` (no versionado).

### Restricciones observadas

- `vite.config.ts` inyecta `stub-live-prices.json` (vacío) en lugar de `live-prices.json` en el bundle de cliente; el archivo público real se sirve por separado desde `public/data/`.
- `scripts/scrapers/run_all_scrapers.py` contiene rutas absolutas externas al proyecto (`/home/rodrigo/.gemini/...`): no es parte del pipeline del workflow.
- `scripts/scrapers/precios_consolidados_neuquen.json` está desactualizado (2026-10-30, 67 observaciones) y no es leído por el workflow principal.
