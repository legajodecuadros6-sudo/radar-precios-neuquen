# DATA_DICTIONARY.md — Modelo y significado de los datos

> Documentación de solo lectura generada durante la auditoría integral. Describe la estructura y significado de los campos de los datos de precios.

## 1. live-prices.json (snapshot vigente)

Estructura raíz:
```json
{
  "products": [ Product ],
  "observations": [ PriceObservation ],
  "branches": [ SupermarketBranch ],
  "sources": { chain_id: SourceStatus },
  "last_attempt": "ISO-8601 UTC"
}
```

### Product
| Campo | Tipo | Significado |
|---|---|---|
| `id` | string | Identificador único: `ean_<EAN>` si hay EAN válido, o `coto_<sku>` / `anonima_<código>` / `jumbo_<itemId>` / `changomas_<ean>` / `vital_<ean>` / `coope_<cod_interno>` / `yaguar_<id>` |
| `ean` | string (opcional) | Código EAN/GTIN con checksum validado. Nunca se inventa; `cod_interno` no es EAN |
| `name` | string | Nombre del producto (capitalizado) |
| `brand` | string | Marca o "Según descripción" |
| `category` | string | Una de: Bebidas alcohólicas, Snacks, Almacén, Lácteos y Frescos, Bebidas, Carnicería, Limpieza, Cuidado Personal, Congelados, Panadería |
| `image_url` | string | URL de imagen del producto |
| `unit_measure` | string | `kg`, `litro`, `unidad` (también `g`, `ml`, `rollo`, `paño` en tipos, pero normalizado a kg/litro/unidad) |
| `net_content_number` | number | Cantidad numérica de contenido neto |
| `net_content_str` | string | Texto de presentación (ej. "2,25 lt", "1 kg") |
| `description` | string (opcional) | Descripción |
| `is_cesta_basica` | bool (opcional) | Si pertenece a la canasta básica |

### PriceObservation
| Campo | Tipo | Significado |
|---|---|---|
| `id` | string | `<product_id>@<branch_id>@<channel>` |
| `product_id` | string | Referencia a Product.id |
| `supermarket_id` | string | Cadena: coto, la_anonima, changomas, makro, vital, yaguar, cooperativa_obrera, jumbo, carrefour, vea, diarco |
| `branch_id` | string | Identificador de sucursal |
| `branch_name` | string | Nombre legible de la sucursal |
| `branch_address` | string (opcional) | Dirección |
| `channel` | string | `online` o `store` |
| `min_quantity` | number | Cantidad mínima de compra |
| `quantity_multiple` | number | Múltiplo de compra |
| `source_name` | string | Nombre de la fuente |
| `regular_price` | number | Precio regular (ARS) |
| `current_price` | number | Precio vigente (ARS), puede ser menor a regular si hay oferta |
| `discount_percentage` | number (opcional) | % de descuento si aplica |
| `promo_label` | string (opcional) | Etiqueta de promo (ej. "Oferta Coto", "Oferta Jumbo") |
| `promo_condition` | string (opcional) | Condición de la promoción |
| `price_per_unit` | number | Precio por kg / litro / unidad |
| `unit_label` | string | `$ / kg`, `$ / L`, `$ / u` |
| `query_date` | string | ISO-8601 UTC de la consulta real |
| `publication_date` | string (opcional) | Fecha de publicación de la fuente (ej. lista Makro) |
| `price_validation` | string (opcional) | `pending` o `local_unit_price` (Yaguar) |
| `is_verified` | bool | Si la cotización pasó validación de trazabilidad |
| `is_demo` | bool | Si es dato de demostración |
| `source_url` | string | URL HTTPS de la ficha/oficial (no del propio sitio ni de supabase) |
| `notes` | string (opcional) | Notas de trazabilidad y condiciones |
| `source_sku`, `source_seller` | string (opcional) | SKU y vendedor de la fuente original |

### SourceStatus
| Campo | Tipo | Significado |
|---|---|---|
| `status` | string | `ok`, `partial`, `error`, `pending` |
| `last_attempt` | string | ISO-8601 UTC del último intento |
| `last_success` | string | ISO-8601 UTC del último éxito |
| `message` | string | Mensaje legible con cantidad de precios |
| `errors` | string[] | Errores por término/SKU (recortes de página, identidad contradictoria, 403, etc.) |

### SupermarketBranch
| Campo | Tipo | Significado |
|---|---|---|
| `id` | string | Identificador de sucursal (ej. `coto_185`, `cooperativa_124`, `changomas_3608`) |
| `supermarket_id` | string | Cadena |
| `name` / `brand_name` | string | Nombre y marca |
| `type` | string | `minorista`, `mayorista`, `cooperativa` |
| `address`, `city`, `postal_code` | string | Dirección, ciudad, código postal |
| `lat`, `lng` | number | Coordenadas (OSM o publicadas por la tienda) |
| `opening_hours` | string | Horario de atención |
| `logo_color`, `badge_bg`, `badge_text` | string | Estilos de UI |
| `has_ecommerce` | bool | Si tiene venta online |
| `ecommerce_url` | string (opcional) | URL de ecommerce |

## 2. price-history.json.gz (histórico)

Formato: array de observaciones (mismo esquema que `observations` de live-prices.json), comprimido con gzip. Append-only por `(id, query_date, current_price)`. Nunca se borran cotizaciones previas.

## 3. public/history-summary.json (resumen público)

Generado por `scripts/history-summary.mjs`. Estructura: `{ productId: [ { date, min_price, avg_price }, ... ] }`.

Filtros aplicados al resumir (se omiten):
- `price_validation === 'pending'`
- Yaguar sin `price_validation === 'local_unit_price'` o URL no `/neuquen/`
- Coto con `current_price < regular_price`
- Vea/Diarco, no verificados, demo, sin `branch_id` o `product_id`
- Fecha futura o > 91 días
- Precio no finito o ≤ 0
- `source_url` no HTTPS
- `min_quantity > 1` o `quantity_multiple > 1` o `promo_condition` presente (se omiten compras condicionadas del gráfico público)

## 4. sources.json y branches.json (derivados)

Generados por `build-history.mjs` a partir del snapshot vigente. `sources.json` contiene el estado de cada cadena (`status`, `last_attempt`, `last_success`, `message`, `errors`). `branches.json` contiene la lista de sucursales.

## 5. Tipos TypeScript (src/types/index.ts)

- `SupermarketId`: unión de las 12 cadenas (incluye vea y diarco).
- `StoreType`: `minorista` | `mayorista` | `cooperativa`.
- `UnitType`: `kg` | `g` | `litro` | `ml` | `unidad` | `rollo` | `paño`.
- `DealFlag`: `oferta_real` | `suba_previa` | `precio_estable` | `historial_insuficiente`.
- `PriceHistoryPoint`: serie diaria por producto con precios por cadena y min/avg.

## 6. Reglas de integridad y trazabilidad

- Nunca se inventan precios, EAN ni productos por similitud de nombre.
- Cada observación debe tener `is_verified=true`, `source_url` HTTPS oficial y `query_date` real.
- `cod_interno` de Coope no se usa como EAN.
- El `source_url` no debe ser del propio sitio (`radar-precios-neuquen.vercel.app`) ni de Supabase.
- Las promociones por cantidad ("llevando N") no se publican como precio sin confirmar precio, presentación, cantidad, vigencia y alcance local (regla D4).
- Coto se publica solo con precio de lista regional de la sucursal 185; descuentos globales sin condiciones no se publican como oferta (D4/D18).
