# DATA_PIPELINE.md — Funcionamiento del Data Pipeline de precios

> Documentación de solo lectura generada durante la auditoría integral. Describe cómo fluyen los precios desde la fuente hasta la vista del usuario. No se modificó código.

## 1. Visión general del pipeline

El pipeline se ejecuta diariamente en GitHub Actions (cron 11:00 UTC = 08:00 ART) y también puede ejecutarse localmente con `python3 scripts/scrapers/sync_verified_prices.py [--source <cadena>]`.

Fases: **Recolección → Limpieza → Transformación → Validación → Almacenamiento → Publicación**.

## 2. Etapas del pipeline

### 2.1 Data Collection — Recolección

El orquestador `sync_verified_prices.py` (`main()`) itera sobre las cadenas activas y llama a un colector por cada una:

| Cadena | Función | Fuente | Método | Validación regional |
|---|---|---|---|---|
| Cooperativa Obrera | `collect_coope` | `api.lacoopeencasa.coop/api/` | REST `buscar/articulos` (local 124, offset/pedido) | localidad_desc=neuquen, cod_postal=8300 |
| ChangoMás | `collect_mas` | `www.masonline.com.ar` | VTEX catálogo + simulación `orderForms/simulation` | postalCode=8300, seller `masonlineprod0023`, logistics local 3608 |
| Makro | `collect_makro` | `makro.com.ar/canastabasicaneuquen/` | HTML tabla `mlp-lista-precios__table` | rango legal en pie de página (valida DD/MM/AAAA al DD/MM/AAAA) o encabezado ≤7 días |
| Vital | `collect_vital` | `tiendaonline.vital.com.ar` | VTEX catálogo `__STATE__` + simulación | sellers incluye `arvitalne`, postalCode=8300, pickup Neuquén |
| Yaguar | `collect_yaguar` | `yaguar.com.ar/neuquen/wp-json/wc/store/v1/products` | WooCommerce Store API por ciudad | `/neuquen/`, timezone America/Argentina/Buenos_Aires, price_validation=local_unit_price |
| La Anónima | `collect_la_anonima` | `www.laanonima.com.ar/buscar/<término>` | HTML tarjetas `producto-item` + EAN en ficha (`data-flix-ean`) | cookies CP 8300 / sucursal 8, preflight API `/sucursal/8300` |
| Coto | `collect_coto` | `ac.cnstrc.com/search` (Constructor.io, key pública del sitio) | JSON búsqueda por término, precio por store | lista pública `coto.com.ar/sucursales/` → sucursal 185 Neuquén; coords OSM |
| Jumbo | `collect_jumbo` | `www.jumbo.com.ar/api/catalog_system/...` | VTEX búsqueda + simulación | seller `jumboargentinaj5216neuquen`, `jumbo_quote_is_local()` |
| Carrefour | `collect_carrefour` | `www.carrefour.com.ar/api/catalog_system/...` | VTEX búsqueda + simulación | postalCode=8300, `RnbBehavior=0`, filtro de categorías no-alimentos |
| Vea / Diarco | (ninguna) | — | — | Excluidos por decisión de producto (D3) |

Cada colector devuelve `(products, observations, branch, errors)`. Los errores por término se registran pero no detienen las otras cadenas.

### 2.2 Data Cleaning — Limpieza

- `valid_ean()`: valida EAN/GTIN con checksum (8/12/13/14 dígitos). `cod_interno` de Coope **no** es EAN.
- `positive()`: rechaza precios ≤ 0 o no finitos.
- `mas_in_scope()`: rechaza artículos no alimentarios (rociador, aceite multiuso, batidor, cuchara, filtro, copa, organizador, cinta adhesiva, etc.).
- Peso por unidad (`x kg`, `por kg`) y multipacks (`pack`, `combo`, `kit`, `2 x`) se descartan: presentación ambigua.
- Unidades: kg (gramos ÷1000) y litro (ml/cc/cm3 ÷1000).

### 2.3 Data Transformation — Transformación

- `category()`: clasifica por inicio del nombre (Lácteos, Limpieza, Bebidas, Snacks, Carnicería, Panadería, Bebidas alcohólicas, Cuidado Personal; resto Almacén).
- Identidad de producto: `ean_*` si hay EAN válido, de lo contrario `coto_<sku>`, `anonima_<código>`, `jumbo_<itemId>`, `changomas_<ean>`, `vital_<ean>`, `coope_<cod_interno>`, `yaguar_<id>`.
- Guard de presentación: si un EAN ya existe con distinta `unit_measure` o `net_content_number`, se descarta el nuevo ("Presentación contradictoria").
- Precio regular vs precio de oferta: se toma el menor descuento numérico válido; las promociones sin precio numérico (2x1, "2da al 70%") **no** se publican como precio (regla D4), solo se mencionan en `notes`.

### 2.4 Data Validation — Validación

- `priceIsUsable()` (`src/utils/dataQuality.ts`) filtra lo que se muestra:
  - Cadena activa (no Vea/Diarco).
  - `is_verified === true`, `!is_demo`, `branch_id` presente.
  - `current_price` finito y > 0.
  - `query_date` no futura y ≤ 72 h (Makro: 168 h).
  - `source_url` HTTPS y no del propio sitio/supabase.
  - Reglas especiales: Yaguar requiere `price_validation === 'local_unit_price'` y URL `/neuquen/`; Coto rechaza `current_price < regular_price` (descuentos no validados); Carrefour requiere `source_url` con `carrefour.com.ar`.
- `merge_observations()`: conserva la observación más reciente por `id`; nunca borra precios previos.
- `load_csv()`: importación documentada con trazabilidad obligatoria (fecha real, ciudad Neuquén, precio unitario con impuestos, EAN válido).

### 2.5 Error Handling — Gestión de errores

- Cada colector envuelve su lógica en `try/except` y registra errores por término/SKU sin detener las otras cadenas.
- Si un colector no produce observaciones, lanza `ValueError("…; se conserva la última lectura")` y el snapshot conserva los datos previos de esa fuente.
- `main()` captura excepciones por cadena y registra `status='error'` con el mensaje, sin abortar todo el sync.
- `report_sync_outcome()` clasifica:
  - `error`: si `new_prices == 0` (ninguna cadena entregó precios nuevos).
  - `partial`: si hay precios nuevos pero al menos una fuente en `error`/`partial`.
  - `ok`: si hay precios nuevos y todas las fuentes intentadas están `ok`.
- Retorna `1` (exit 1) solo si `status == 'error'`.

### 2.6 Data Loading — Carga y almacenamiento

- `atomic_json()`: escritura atómica (archivo temporal + `os.replace`) de `live-prices.json` y `price-history.json.gz`.
- El historial es append-only por `(id, query_date, current_price)`; nunca se sobrescriben cotizaciones previas.
- `build-history.mjs` (prebuild de Vite): copia `live-prices.json` → `public/data/live-prices.json`; genera `public/history-summary.json` a partir del histórico gzip; escribe `src/data/branches.json` y `src/data/sources.json`.
- **No hay escritura efectiva a Supabase** desde el pipeline. `sync_migration.sql` existe pero no se ejecuta desde GHA.

## 3. Clasificación de resultados del sync

| Estado | Condición | Significado |
|---|---|---|
| `ok` | `new_prices > 0` y ninguna fuente intentada en `error`/`partial` | Todas las fuentes entregaron precios |
| `partial` | `new_prices > 0` y ≥1 fuente en `error`/`partial` | Algunos precios nuevos, pero fallos en fuentes |
| `error` | `new_prices == 0` | Ninguna fuente entregó precios nuevos |

**Nota crítica:** un workflow con La Anónima y Yaguar al 403 pero con precios de otras cadenas termina con `status='partial'` → `report_sync_outcome` retorna 0 → el workflow continúa y marca `success`. El paso de aviso (`exit 1`) solo se dispara si `steps.sync.outcome == 'failure'`, lo que `continue-on-error: true` impide.

## 4. Protección de datos anteriores

- `merge_observations` conserva observaciones previas cuando una fuente no entrega una cotización nueva (incluido sin stock).
- El historial gzip nunca se sobrescribe: se agregan solo las tuplas `(id, query_date, current_price)` nuevas.
- El commit de datos ocurre **antes** del paso de aviso de fallo, por lo que incluso en un run marcado failure los precios nuevos de otras fuentes se guardan (confirmado: run 42502238342 subió 9076 precios y terminó failure en el aviso final).
