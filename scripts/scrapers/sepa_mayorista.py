#!/usr/bin/env python3
"""Colector oficial SEPA Mayorista (Precios Claros) acelerado con Polars (motor Rust).

Extrae listas diarias verificadas para sucursales físicas de Neuquén Capital (CP 8300):
- Makro Mayorista Neuquén: id_comercio=61, id_sucursal=17 (Teodoro Planas 4141)
- Yaguar Mayorista Neuquén: id_comercio=64, id_sucursal=8 (Ruta 22 / Félix San Martín 1550)
"""
import csv
from datetime import datetime, timedelta, timezone
import io
import json
import re
import zipfile

try:
    import polars as pl
except ImportError:  # Respaldo puro Python para entornos mínimos sin wheel instalado
    pl = None

SEPA_MAYORISTA_CKAN = 'https://datos.produccion.gob.ar/api/3/action/package_show?id=precios-claros-sepa-mayoristas'
SEPA_MAYORISTA_DATASET_URL = 'https://datos.produccion.gob.ar/dataset/precios-claros-sepa-mayoristas'
MAKRO_SEPA_SOURCE_URL = SEPA_MAYORISTA_DATASET_URL + '#makro-neuquen'
YAGUAR_SEPA_SOURCE_URL = SEPA_MAYORISTA_DATASET_URL + '#yaguar-neuquen'

_OUTER_ZIP_CACHE = {}

GROCERY_TERMS_RE = re.compile(
    r'\b(?:'
    r'aceite|aceituna|acondicionador|agua|alfajor|alimento|amargo|anana|aperitivo|arroz|arveja|atun|avena|azucar|'
    r'bebida|bizcochuelo|bizcocho|bocadito|budin|caballa|cacao|cafe|caldo|carne|cerveza|cerv|champu|shampoo|'
    r'chocolate|choclo|chorizo|cereal|cola|colonia|conserva|crema|criollito|dentifrico|desinfectante|desodorante|'
    r'detergente|dulce|durazno|empanada|energizante|esponja|espumante|factura|fernet|fiambre|fideo|flan|formita|'
    r'galletita|galleta|garbanzo|gaseosa|gelatina|gin|grisines|hamburguesa|harina|helado|huevo|'
    r'jabon|jamon|jugo|ketchup|lacteo|lavandina|leche|lenteja|licor|limonada|limpiador|lustramueble|'
    r'maiz|malta|manaos|mani|manteca|margarina|mate|mayonesa|medallon|medialuna|mermelada|miel|milanesa|'
    r'mortadela|mostaza|naranja|nugget|pan|panal|panificado|papa|papel|pasta|pate|pechuga|pepino|picadillo|pimienta|'
    r'pionono|pizza|polenta|pollo|pomelo|poroto|postre|premezcla|pure|queso|ravioles|rebozador|rollo|'
    r'ron|sal|salame|salchicha|salsa|sardina|servilleta|sidra|snack|soda|sopa|suavizante|suprema|'
    r'tapa|te|toalla|tomate|tonica|tostada|vainilla|vinagre|vino|vodka|whisky|yerba|yogur|yogurt'
    r')\b'
)

EXCLUDED_PREFIX_RE = re.compile(
    r'^(?:baz\.|lam\.|ferr\.|elec\.|tex\.|aut\.|lib\.|rociador|aceite (?:multiuso|totalenergies|motor)|'
    r'batidor|cuchara|tenedor|cuchillo|filtro|copa |vaso |plato |tortera|sarten|olla |pava |'
    r'organizador|cinta adhesiva|luma papel|lampara|dicroica|alargue|zapatilla|neumatico|bateria )'
)

PREFIX_EXPANSIONS = (
    (re.compile(r'^gas\.\s*', re.I), 'Gaseosa '),
    (re.compile(r'^que\.\s*', re.I), 'Queso '),
    (re.compile(r'^gal\.\s*', re.I), 'Galletitas '),
    (re.compile(r'^fid\.\s*', re.I), 'Fideos '),
    (re.compile(r'^ace\.\s*', re.I), 'Aceite '),
    (re.compile(r'^yer\.\s*', re.I), 'Yerba '),
    (re.compile(r'^lav\.\s*', re.I), 'Lavandina '),
    (re.compile(r'^det\.\s*', re.I), 'Detergente '),
    (re.compile(r'^jab\.\s*', re.I), 'Jabón '),
    (re.compile(r'^jug\.\s*', re.I), 'Jugo '),
    (re.compile(r'^cerv?\.\s*', re.I), 'Cerveza '),
    (re.compile(r'^vin\.\s*', re.I), 'Vino '),
    (re.compile(r'^aper\.\s*', re.I), 'Aperitivo '),
    (re.compile(r'^(?:lac|alm|lim|per|beb|pan|con|fiam)\.\s*', re.I), ''),
)

MULTIPACK_PROMO_WORDS_RE = re.compile(
    r'\b(?:lleva|llevando|paga|pagando|2da|2do|3ra|segunda|tercera|tarjeta|banco|club|exclusiv|cuota)\b|'
    r'\b\d+\s*x\s*\d+\b'
)


def fmt_ars(amount):
    entero, dec = f'{amount:,.2f}'.split('.')
    return f"{entero.replace(',', '.')},{dec}"


def sepa_in_scope(name, normalize_fn):
    norm = normalize_fn(name).strip()
    if not norm or EXCLUDED_PREFIX_RE.search(norm):
        return False
    # Descarta cortes pesables variables ('x kg', 'troz.xkg', 'por kg')
    if re.search(r'\bx\s*\.?\s*kg\b|\bpor kg\b|\btroz\.?\s*x\s*kg\b', norm):
        return False
    # Descarta multipacks compuestos cuyo contenido neto unitario es ambiguo
    if re.search(r'\b(?:pack|combo|kit)\b|\b\d+\s*x\s*\d', norm):
        return False
    return bool(GROCERY_TERMS_RE.search(norm))


def clean_sepa_name(raw_name):
    text = str(raw_name or '').strip()
    for pattern, repl in PREFIX_EXPANSIONS:
        if pattern.search(text):
            text = pattern.sub(repl, text, count=1)
            break
    return ' '.join(text.split())


def resolve_ean(id_producto, productos_ean, id_dun_14, bulto_qty, valid_ean_fn):
    p_code = str(id_producto or '').strip()
    dun_code = str(id_dun_14 or '').strip()
    if str(productos_ean or '').strip() == '1' and len(p_code) in (8, 12, 13, 14) and p_code.lstrip('0') and valid_ean_fn(p_code):
        if not p_code.startswith('0000'):
            return p_code
    if bulto_qty == 1 and len(dun_code) in (8, 12, 13) and not dun_code.startswith('0000') and valid_ean_fn(dun_code):
        return dun_code
    return None


def filter_branch_rows_polars(csv_bytes, branch_id):
    """Filtra en memoria productos.csv por id_sucursal usando Polars (motor Rust) o csv estándar."""
    if pl is not None:
        df = pl.read_csv(
            io.BytesIO(csv_bytes),
            separator='|',
            infer_schema_length=0,
            quote_char=None,
            encoding='utf8-lossy',
            truncate_ragged_lines=True,
        )
        # Limpiar posible BOM en la primera columna
        rename_map = {col: col.lstrip('\ufeff').strip() for col in df.columns}
        if rename_map != {col: col for col in df.columns}:
            df = df.rename(rename_map)
        if 'id_sucursal' not in df.columns:
            raise ValueError('SEPA: columna id_sucursal ausente en productos.csv')
        filtered = df.filter(pl.col('id_sucursal').str.strip_chars() == str(branch_id))
        return filtered.to_dicts()

    text = csv_bytes.decode('utf-8-sig', errors='replace')
    reader = csv.DictReader(io.StringIO(text), delimiter='|', quoting=csv.QUOTE_NONE)
    rows = []
    for row in reader:
        if not row:
            continue
        clean_row = {(k.lstrip('\ufeff').strip() if k else ''): (v if isinstance(v, str) else '') for k, v in row.items()}
        if clean_row.get('id_sucursal', '').strip() == str(branch_id):
            rows.append(clean_row)
    return rows


def load_outer_sepa_zip(fetch_bytes_fn):
    """Obtiene el ZIP diario más reciente de SEPA Mayorista (cacheado durante la corrida)."""
    if 'bytes' in _OUTER_ZIP_CACHE:
        return _OUTER_ZIP_CACHE['bytes'], _OUTER_ZIP_CACHE['url']

    ckan_raw = fetch_bytes_fn(SEPA_MAYORISTA_CKAN, timeout=25)
    pkg = json.loads(ckan_raw.decode('utf-8'))
    resources = (pkg.get('result') or {}).get('resources') or []
    zips = [r for r in resources if str(r.get('url') or '').lower().endswith('.zip')]
    zips.sort(key=lambda r: str(r.get('last_modified') or ''), reverse=True)
    if not zips:
        raise ValueError('SEPA Mayorista: no se encontraron archivos ZIP en CKAN')

    last_err = None
    for candidate in zips[:3]:
        url = candidate['url']
        try:
            data = fetch_bytes_fn(url, timeout=45)
            with zipfile.ZipFile(io.BytesIO(data)) as zf:
                if zf.namelist():
                    _OUTER_ZIP_CACHE['bytes'] = data
                    _OUTER_ZIP_CACHE['url'] = url
                    return data, url
        except Exception as err:
            last_err = err
    raise ValueError(f'SEPA Mayorista: fallo descargando paquete diario ({last_err})')


def extract_chain_from_sepa_zip(
    outer_zip_bytes,
    *,
    chain,
    comercio_id,
    sucursal_id,
    expected_comercio_keyword,
    branch_meta,
    source_url,
    source_name,
    max_age_hours,
    stamp,
    helpers,
):
    """Extrae y valida productos y observaciones de una sucursal de Neuquén desde un ZIP SEPA Mayorista."""
    normalize = helpers['normalize']
    valid_price = helpers['valid_price']
    valid_ean = helpers['valid_ean']
    parse_size = helpers['parse_size']
    category = helpers['category']
    positive = helpers['positive']

    now = datetime.fromisoformat(stamp)
    target_inner_bytes = None
    with zipfile.ZipFile(io.BytesIO(outer_zip_bytes)) as outer:
        for name in outer.namelist():
            if name.endswith('.zip') and f'comercio-sepa-{comercio_id}_' in name:
                target_inner_bytes = outer.read(name)
                break
    if not target_inner_bytes:
        raise ValueError(f'SEPA Mayorista ({chain}): paquete comercio {comercio_id} ausente en el ZIP diario')

    comercio_lines, sucursal_lines, productos_bytes = [], [], None
    with zipfile.ZipFile(io.BytesIO(target_inner_bytes)) as inner:
        for fname in inner.namelist():
            low = fname.lower()
            if 'comercio' in low and low.endswith('.csv'):
                comercio_lines = [ln for ln in inner.read(fname).decode('utf-8-sig', errors='replace').splitlines() if ln.strip()]
            elif 'sucursal' in low and low.endswith('.csv'):
                sucursal_lines = [ln for ln in inner.read(fname).decode('utf-8-sig', errors='replace').splitlines() if ln.strip()]
            elif 'producto' in low and low.endswith('.csv'):
                productos_bytes = inner.read(fname)

    if len(comercio_lines) < 2 or not sucursal_lines or productos_bytes is None:
        raise ValueError(f'SEPA Mayorista ({chain}): estructura CSV incompleta')

    c_cols = comercio_lines[1].split('|')
    if c_cols[0].strip() != str(comercio_id) or expected_comercio_keyword not in normalize(comercio_lines[1]):
        raise ValueError(f'SEPA Mayorista ({chain}): identidad de comercio no coincide')

    # Fecha real informada por el comercio en comercio.csv (columna 6)
    published = None
    for col in c_cols:
        col_s = col.strip()
        if re.match(r'^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}', col_s):
            published = datetime.fromisoformat(col_s)
            break
    if published is None:
        raise ValueError(f'SEPA Mayorista ({chain}): fecha de publicación ausente en comercio.csv')
    if published.tzinfo is None:
        published = published.replace(tzinfo=timezone(timedelta(hours=-3)))
    if published > now + timedelta(minutes=10) or (now - published) > timedelta(hours=max_age_hours):
        raise ValueError(f'SEPA Mayorista ({chain}): lista futura o vencida ({published.isoformat()})')

    # Confirmar sucursal física en Neuquén Capital
    suc_confirmed = False
    for line in sucursal_lines[1:]:
        parts = line.split('|')
        if len(parts) >= 4 and parts[0].strip() == str(comercio_id) and parts[2].strip() == str(sucursal_id):
            if 'neuquen' in normalize(line):
                suc_confirmed = True
                break
    if not suc_confirmed:
        raise ValueError(f'SEPA Mayorista ({chain}): no se confirmó la sucursal {sucursal_id} en Neuquén')

    raw_rows = filter_branch_rows_polars(productos_bytes, sucursal_id)
    products, observations, errors = {}, {}, []
    pub_iso = published.isoformat()

    for row in raw_rows:
        try:
            raw_code = str(row.get('id_producto') or '').strip()
            raw_desc = clean_sepa_name(row.get('productos_descripcion') or '')
            if not raw_code or not raw_desc or not sepa_in_scope(raw_desc, normalize):
                continue

            unit_price = valid_price(row.get('precio_unitario_bulto_por_unidad_venta_con_iva'), raw_desc)
            uv_raw = str(row.get('unidad_venta') or '1').strip().replace(',', '.')
            uv_float = positive(uv_raw)
            if abs(uv_float - round(uv_float)) > 1e-6 or round(uv_float) < 1:
                continue  # Fracción pesable no entera
            bulto_qty = int(round(uv_float))

            bulto_raw = str(row.get('precio_bulto_con_iva') or '').strip()
            bulto_total = valid_price(bulto_raw, raw_desc) if bulto_raw else round(unit_price * bulto_qty, 2)
            if abs(bulto_total - (unit_price * bulto_qty)) > max(2.5, 0.03 * bulto_total):
                continue  # Inconsistencia entre unitario y bulto

            ean = resolve_ean(raw_code, row.get('productos_ean'), row.get('id_dun_14'), bulto_qty, valid_ean)
            short_code = raw_code.lstrip('0') or raw_code
            pid = f'ean_{ean}' if ean else f'{chain}_{short_code}'

            norm_desc = normalize(raw_desc)
            unit, quantity, content = parse_size(norm_desc) or ('unidad', 1, 'Unidad / presentación indicada')
            brand_raw = str(row.get('productos_marca') or '').strip()
            brand = brand_raw.title() if brand_raw and normalize(brand_raw) not in ('sin marca', 's/m', '-') else 'Según descripción'

            product = {
                'id': pid,
                'name': raw_desc.capitalize(),
                'brand': brand,
                'category': category(raw_desc),
                'image_url': '',
                'unit_measure': unit,
                'net_content_number': quantity,
                'net_content_str': content,
            }
            if ean:
                product['ean'] = ean

            regular_price = unit_price
            current_price = unit_price
            discount_pct = 0
            promo_label = None

            base_note = (
                f"Precio oficial SEPA Mayorista · {branch_meta['branch_name']} ({branch_meta['branch_address']}). "
                f"IVA incluido."
            )
            if bulto_qty > 1:
                base_note += f" Llevando {bulto_qty} unidades: ${fmt_ars(unit_price)} c/u (${fmt_ars(bulto_total)} el bulto)."

            p1_val = str(row.get('productos_precio_unitario_con_iva_promo1') or '').strip()
            p1_leg = ' '.join(str(row.get('productos_leyenda_promo1') or '').split())
            if p1_val:
                try:
                    p1_f = valid_price(p1_val, raw_desc)
                    if 0 < p1_f < regular_price:
                        if p1_leg and not MULTIPACK_PROMO_WORDS_RE.search(normalize(p1_leg)):
                            # Descuento directo sin requisito de múltiples unidades ni tarjeta exclusiva (Regla D4)
                            current_price = p1_f
                            discount_pct = round(((regular_price - current_price) / regular_price) * 100)
                            if bulto_qty == 1 and discount_pct > 0:
                                promo_label = f"Oferta {branch_meta['short_brand']}"
                            base_note += f" Descuento informado ({p1_leg}): ${fmt_ars(p1_f)} c/u."
                        elif p1_leg:
                            # Promoción por cantidad (ej. 'LLeva 4 Paga 3'): se conserva el unitario y se explicita en nota
                            base_note += f" Promoción en sucursal ({p1_leg}): ${fmt_ars(p1_f)} c/u cumpliendo la condición."
                except ValueError:
                    pass

            obs = {
                'id': f"{pid}@{branch_meta['branch_id']}@store",
                'product_id': pid,
                'supermarket_id': chain,
                'branch_id': branch_meta['branch_id'],
                'branch_name': branch_meta['branch_name'],
                'branch_address': branch_meta['branch_address'],
                'regular_price': regular_price,
                'current_price': current_price,
                'price_per_unit': round(current_price / quantity, 2),
                'unit_label': {'kg': '$ / kg', 'litro': '$ / L', 'unidad': '$ / u'}[unit],
                'query_date': pub_iso,
                'retrieved_at': stamp,
                'is_verified': True,
                'is_demo': False,
                'source_url': source_url,
                'source_name': source_name,
                'channel': 'store',
                'min_quantity': bulto_qty,
                'notes': base_note,
            }
            if bulto_qty > 1:
                obs['quantity_multiple'] = bulto_qty
            if branch_meta.get('price_validation'):
                obs['price_validation'] = branch_meta['price_validation']
            if discount_pct > 0 and promo_label:
                obs['discount_percentage'] = discount_pct
                obs['promo_label'] = promo_label

            # Si el mismo producto aparece repetido en la sucursal, conservar el de menor min_quantity o menor precio
            prev = observations.get(obs['id'])
            if prev is None or (obs['min_quantity'], obs['current_price']) < (prev['min_quantity'], prev['current_price']):
                products[pid] = product
                observations[obs['id']] = obs
        except (ValueError, TypeError, KeyError) as err:
            errors.append(f'sepa_{chain}_{row.get("id_producto","?")}: {err}')

    if not observations:
        raise ValueError(f'SEPA Mayorista ({chain}): no quedaron precios verificados en Neuquén')

    return list(products.values()), list(observations.values()), branch_meta.get('branch_record'), []


def collect_makro_sepa(stamp, fetch_bytes_fn, helpers, outer_zip_bytes=None):
    if outer_zip_bytes is None:
        outer_zip_bytes, _ = load_outer_sepa_zip(fetch_bytes_fn)
    meta = {
        'branch_id': 'makro_neuquen',
        'branch_name': 'Makro Mayorista Neuquén',
        'branch_address': 'Teodoro Planas 4141, esquina El Cholar',
        'short_brand': 'Makro',
        'branch_record': None,
    }
    return extract_chain_from_sepa_zip(
        outer_zip_bytes,
        chain='makro',
        comercio_id='61',
        sucursal_id='17',
        expected_comercio_keyword='makro',
        branch_meta=meta,
        source_url=MAKRO_SEPA_SOURCE_URL,
        source_name='SEPA Mayorista · Makro Neuquén (Suc. 17)',
        max_age_hours=7 * 24,
        stamp=stamp,
        helpers=helpers,
    )


def collect_yaguar_sepa(stamp, fetch_bytes_fn, helpers, outer_zip_bytes=None):
    if outer_zip_bytes is None:
        outer_zip_bytes, _ = load_outer_sepa_zip(fetch_bytes_fn)
    branch_record = {
        'id': 'yaguar_neuquen',
        'supermarket_id': 'yaguar',
        'name': 'Yaguar Mayorista Neuquén',
        'brand_name': 'Yaguar',
        'type': 'mayorista',
        'address': 'Félix San Martín 1550 (Ruta 22 colectora norte)',
        'city': 'Neuquén Capital',
        'postal_code': '8300',
        'lat': -38.95850,
        'lng': -68.04250,
        'has_ecommerce': True,
        'ecommerce_url': 'https://yaguar.com.ar/neuquen/',
    }
    meta = {
        'branch_id': 'yaguar_neuquen',
        'branch_name': 'Yaguar Mayorista Neuquén',
        'branch_address': 'Félix San Martín 1550 (Ruta 22 colectora norte)',
        'short_brand': 'Yaguar',
        'price_validation': 'local_unit_price',
        'branch_record': branch_record,
    }
    return extract_chain_from_sepa_zip(
        outer_zip_bytes,
        chain='yaguar',
        comercio_id='64',
        sucursal_id='8',
        expected_comercio_keyword='yaguar',
        branch_meta=meta,
        source_url=YAGUAR_SEPA_SOURCE_URL,
        source_name='SEPA Mayorista · Yaguar Neuquén (Suc. 8)',
        max_age_hours=72,
        stamp=stamp,
        helpers=helpers,
    )
