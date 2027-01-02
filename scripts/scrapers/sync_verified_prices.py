#!/usr/bin/env python3
"""Importación trazable con vigencia por cadena y sucursal."""
import argparse
import base64
import csv
import gzip
import html
import importlib.util
import io
import json
import math
import os
import re
import sys
from pathlib import Path
import tempfile
import time
import unicodedata
from html.parser import HTMLParser
from http.client import HTTPMessage
from urllib.parse import urlencode, urlparse, quote
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from datetime import datetime, timezone, timedelta

try:
    from curl_cffi import requests as curl_requests
except ImportError:
    curl_requests = None

ORIG_URLOPEN = urlopen

_SEPA_SPEC = importlib.util.spec_from_file_location('sepa_mayorista', Path(__file__).resolve().parent / 'sepa_mayorista.py')
sepa_mayorista = importlib.util.module_from_spec(_SEPA_SPEC)
_SEPA_SPEC.loader.exec_module(sepa_mayorista)

ROOT = Path(__file__).resolve().parents[2]
SNAPSHOT = ROOT / 'src/data/live-prices.json'
HISTORY = ROOT / 'src/data/price-history.json.gz'
CHAINS = ['coto','la_anonima','changomas','vea','cooperativa_obrera','yaguar','vital','diarco','makro','jumbo','carrefour']
API = 'https://api.lacoopeencasa.coop/api/'
TERMS = ['aceite','leche','yerba','arroz','fideos','harina','azucar','galletitas','cafe','yogur','queso','manteca','gaseosa','agua','lavandina','detergente','jabon','papel','pan','pollo','lays','manaos pomelo','cerveza','vino','fernet']

def normalize(value):
    return ''.join(c for c in unicodedata.normalize('NFD', str(value).lower()) if unicodedata.category(c) != 'Mn')

class _CurlResponse(io.BytesIO):
    def __init__(self, body, status, headers, url):
        super().__init__(body)
        self.status = status
        self.code = status
        self.headers = headers
        self.url = url

    def getcode(self):
        return self.status


def _open_http(req, timeout):
    """Usa curl_cffi (impersonación TLS Chrome 131) en producción y urlopen si está mockeado en tests."""
    if urlopen is not ORIG_URLOPEN or curl_requests is None:
        return urlopen(req, timeout=timeout)
    headers = {k: v for k, v in req.header_items()}
    method = req.get_method()
    try:
        resp = curl_requests.request(
            method,
            req.full_url,
            headers=headers,
            data=req.data,
            impersonate='chrome131',
            timeout=timeout,
            allow_redirects=True,
        )
    except Exception as exc:
        raise URLError(str(exc)) from exc
    # Match urllib's header interface and keep repeated Set-Cookie lines separate.
    response_headers = HTTPMessage()
    for name, value in resp.headers.multi_items():
        response_headers.add_header(name, value)
    if resp.status_code >= 400:
        raise HTTPError(req.full_url, resp.status_code, resp.reason or 'HTTP Error', response_headers, io.BytesIO(resp.content))
    return _CurlResponse(resp.content, resp.status_code, response_headers, resp.url)


def request_with_retry(request_or_url, timeout=20, max_retries=3, backoff_factor=0.5, retry_status=(429, 500, 502, 503, 504)):
    """Ejecuta una petición HTTP con reintentos exponenciales ante fallos transitorios."""
    req = request_or_url if isinstance(request_or_url, Request) else Request(request_or_url)
    last_err = None
    for attempt in range(max_retries):
        try:
            return _open_http(req, timeout=timeout)
        except HTTPError as err:
            last_err = err
            if err.code in retry_status and attempt < max_retries - 1:
                sleep_time = backoff_factor * (2 ** attempt) + 0.1
                time.sleep(sleep_time)
                continue
            raise
        except (URLError, TimeoutError, ConnectionResetError, OSError) as err:
            last_err = err
            if attempt < max_retries - 1:
                sleep_time = backoff_factor * (2 ** attempt) + 0.1
                time.sleep(sleep_time)
                continue
            raise
    if last_err:
        raise last_err

def request_json(url, payload=None, headers=None, timeout=20, max_retries=3):
    h = {'Accept':'application/json','Content-Type':'application/json','User-Agent':'RadarPreciosNeuquen/1.1'}
    if headers:
        h.update(headers)
    req = Request(url, data=json.dumps(payload).encode() if payload is not None else None, headers=h)
    with request_with_retry(req, timeout=timeout, max_retries=max_retries) as response:
        return json.load(response)

def read_json(path, default):
    if not path.exists():
        alt = path.with_suffix(path.suffix + '.gz') if not str(path).endswith('.gz') else Path(str(path)[:-3])
        if alt.exists():
            path = alt
        else:
            return default
    if str(path).endswith('.gz'):
        with gzip.open(path, 'rt', encoding='utf8') as f:
            return json.load(f)
    return json.loads(path.read_text(encoding='utf8'))

def atomic_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    is_gz = str(path).endswith('.gz')
    mode = 'wb' if is_gz else 'w'
    with tempfile.NamedTemporaryFile(mode, dir=path.parent, delete=False, **({} if is_gz else {'encoding':'utf8'})) as out:
        if is_gz:
            with gzip.open(out, 'wt', encoding='utf8') as gz:
                json.dump(value, gz, ensure_ascii=False, allow_nan=False)
        else:
            json.dump(value, out, ensure_ascii=False, indent=2, allow_nan=False)
            out.write('\n')
        temp = out.name
    os.replace(temp, path)

MIN_PRICE = 0.5
MAX_PRICE = 5_000_000.0

def positive(value):
    number = float(value)
    if not math.isfinite(number) or number <= 0: raise ValueError('Valor no positivo')
    return number

def valid_price(value, name=''):
    """Valida que un importe de precio sea numérico, positivo y dentro de límites plausibles de consumo."""
    number = positive(value)
    if not (MIN_PRICE <= number <= MAX_PRICE):
        raise ValueError(f"Precio fuera de rango de sanidad ({number:g} para '{name or 'producto'}')")
    return number

def valid_ean(code):
    return code.isdigit() and len(code) in (8,12,13,14) and (sum(int(n)*(3 if i%2==0 else 1) for i,n in enumerate(reversed(code[:-1])))+int(code[-1]))%10==0

def presentation_known(product):
    """'unidad/1' significa que el nombre no declaró tamaño; no contradice a otra cadena."""
    try:
        quantity = float(product.get('net_content_number') or 1)
    except (TypeError, ValueError):
        return False
    return not (product.get('unit_measure') == 'unidad' and quantity == 1)

SIZE_PATTERN = re.compile(r'(\d+(?:[.,]\d+)?)\s*(kgms?|kgrs?|kgs?|grms?|gramos|grs?|g|ml|cc|cm3|ltrs?|lts?|litros?|l)\b')

def parse_size(name):
    """Presentación declarada en el nombre (incluye abreviaturas locales); None si es ambigua."""
    matches = list(SIZE_PATTERN.finditer(name))
    if len(matches) != 1:
        return None
    amount, raw = matches[0].groups()
    amount = positive(amount.replace(',', '.'))
    content = matches[0].group()
    if raw.startswith('kg'):
        return 'kg', amount, content
    if raw.startswith('g'):
        return 'kg', amount / 1000, content
    if raw in ('ml', 'cc', 'cm3'):
        return 'litro', amount / 1000, content
    return 'litro', amount, content

def category(name):
    name = normalize(name).strip()
    if name.startswith('cerveza') and re.search(r'sin alcohol|0[.,]0\s*%', name): return 'Bebidas'
    # Classify the product itself, not an ingredient/flavour mentioned later.
    groups = [
        ('Cuidado Personal', r'^(?:agua micelar|aceite para bebe|jabon (?:de tocador|liquido para manos)|shampoo|champu|acondicionador|crema (?:corporal|facial)|papel higienico|desodorante corporal)\b'),
        ('Limpieza', r'^(?:agua desmineralizada|lavandina|detergente|jabon (?:en polvo|para ropa)|limpiador|suavizante|desinfectante|papel (?:cocina|de cocina)|rollo de cocina)\b'),
        ('Lácteos y Frescos', r'^(?:leche|yogur|yogurt|queso|manteca|crema de leche|dulce de leche)\b'),
        ('Bebidas alcohólicas', r'^(?:cerveza|cerv |vino|fernet|aperitivo|vodka|whisky|ron |gin |sidra|espumante)\b'),
        ('Snacks', r'^(?:papas fritas|snack)\b'),
        ('Bebidas', r'^(?:gaseosa|agua|jugo|cerveza)\b'),
        ('Carnicería', r'^(?:pollo (?:entero|fresco)|asado|carne|pechuga|pata muslo|muslo|suprema)\b'),
        ('Panadería', r'^(?:pan|panificado)\b'),
    ]
    return next((cat for cat, pattern in groups if re.search(pattern,name)), 'Almacén')


def coope_record(article, branch, stamp):
    code, name = str(article.get('cod_interno') or '').strip(), str(article.get('descripcion') or '').strip()
    if not code or not name or str(article.get('estado')) != '1': return None
    price = valid_price(article.get('precio'), name)
    raw_unit = normalize(article.get('unimed_desc',''))
    try: amount = positive(article.get('gramaje'))
    except (ValueError,TypeError): amount = 1
    if raw_unit in ('g','gr','grs','gramos'): unit,quantity,label = 'kg',amount/1000,'$ / kg'
    elif raw_unit in ('cm3','cc','ml'): unit,quantity,label = 'litro',amount/1000,'$ / L'
    elif raw_unit in ('kg','kgr','kgs'): unit,quantity,label = 'kg',amount,'$ / kg'
    elif raw_unit in ('l','lt','lts','litro','litros'): unit,quantity,label = 'litro',amount,'$ / L'
    else: unit,quantity,label = 'unidad',1,'$ / u'
    pid = 'coope_'+code
    url = API+'buscar/articulos?'+urlencode({'q':name,'offset':0,'pedido':0,'id_local':124})
    product = {'id':pid,'name':name.capitalize(),'brand':str(article.get('marca_desc') or 'Sin marca'),'category':category(name),'image_url':article.get('imagen') or '', 'unit_measure':unit,'net_content_number':quantity,'net_content_str':f'{amount:g} {raw_unit}' if raw_unit else 'Unidad'}
    # cod_interno no es EAN. Nunca unir productos por semejanza del nombre.
    if article.get('ean') and valid_ean(str(article['ean'])): product['ean'] = str(article['ean'])
    observation = {'id':pid+'@cooperativa_124@online','product_id':pid,'supermarket_id':'cooperativa_obrera','branch_id':'cooperativa_124','branch_name':'Cooperativa Obrera · '+branch['descripcion'],'branch_address':branch['direccion'],'regular_price':price,'current_price':price,'price_per_unit':round(price/quantity,2),'unit_label':label,'query_date':stamp,'is_verified':True,'is_demo':False,'source_url':url,'source_name':'La Coope en Casa · local 124','channel':'online','min_quantity':1,'notes':'Precio base de la tienda online. Promociones y disponibilidad deben confirmarse en la tienda.'}
    return product, observation

def collect_coope(stamp, max_pages=3, terms=None):
    response = request_json(API+'locales')
    branch = next((b for b in response.get('datos',[]) if str(b.get('id_local'))=='124'),None)
    if not branch or normalize(branch.get('localidad_desc'))!='neuquen' or str(branch.get('cod_postal'))!='8300':
        raise ValueError('No se confirmó la sucursal 124 en Neuquén Capital')
    products, observations, errors = {}, {}, []
    for term in terms or TERMS:
        offset, seen = 0, set()
        for _ in range(max_pages):
            try:
                data = request_json(API+'buscar/articulos?'+urlencode({'q':term,'offset':offset,'pedido':0,'id_local':124}))
                if data.get('estado') == 2 and data.get('datos') == []: break
                if data.get('estado')!=1 or not isinstance(data.get('datos'),list): raise ValueError('Respuesta inválida')
                articles = data['datos']
                new_codes = {str(a.get('cod_interno')) for a in articles}-seen
                if not articles or not new_codes: break
                seen.update(new_codes)
                for article in articles:
                    try: record = coope_record(article,branch,stamp)
                    except (ValueError,TypeError): continue
                    if record:
                        product,observation = record
                        products[product['id']],observations[observation['id']] = product,observation
                offset += len(articles)
                time.sleep(0.25)
            except Exception as error:
                errors.append(f'{term}: {type(error).__name__}: {error}')
                break
    if not observations: raise ValueError('Sin precios válidos; se conserva la última lectura')
    coords = branch['datos']['coordenadas']
    verified_branch = {'id':'cooperativa_124','supermarket_id':'cooperativa_obrera','name':'Cooperativa Obrera · Sucursal del Oeste','brand_name':'Cooperativa Obrera','type':'cooperativa','address':branch['direccion'],'city':'Neuquén','postal_code':'8300','lat':float(coords['latitud']),'lng':float(coords['longitud']),'opening_hours':'Consultar en la tienda','logo_color':'#ea580c','badge_bg':'bg-orange-50','badge_text':'La Coope','has_ecommerce':True,'ecommerce_url':'https://www.lacoopeencasa.coop/'}
    return list(products.values()),list(observations.values()),verified_branch,errors


MAS = 'https://www.masonline.com.ar'
MAS_SELLER = 'masonlineprod0023'
MAS_PICKUP = MAS_SELLER+'_WM-3608'

def mas_branch():
    data = request_json(MAS+'/api/checkout/pub/pickup-points?postalCode=8300&countryCode=ARG')
    point = next((x['pickupPoint'] for x in data.get('items',[]) if x.get('pickupPoint',{}).get('id')==MAS_PICKUP),None)
    if not point or not point.get('isActive'): raise ValueError('Sucursal ChangoMás 3608 no confirmada')
    a = point['address']
    if normalize(a.get('city'))!='neuquen' or a.get('postalCode')!='8300' or a.get('country')!='ARG':
        raise ValueError('Sucursal ChangoMás fuera de Neuquén')
    return {'id':'changomas_3608','supermarket_id':'changomas','name':'HIPERChangoMás Neuquén · Perticone','brand_name':'ChangoMás','type':'minorista','address':a['street']+' '+a['number'],'city':'Neuquén','postal_code':'8300','lat':float(a['geoCoordinates'][1]),'lng':float(a['geoCoordinates'][0]),'opening_hours':'Consultar en la tienda','logo_color':'#e11d48','badge_bg':'bg-rose-50','badge_text':'ChangoMás','has_ecommerce':True,'ecommerce_url':MAS}

def mas_in_scope(name):
    return not re.search(r'^(?:rociador|aceite (?:multiuso|totalenergies)|batidor|cuchara|filtro|copa|organizador|cinta adhesiva|luma papel)',normalize(name))

def mas_record(product, sku, response, branch, stamp):
    # The catalogue's default seller is national. Only use a local simulation.
    ean = str(sku.get('ean') or '')
    if not valid_ean(ean) or sku.get('isKit') or sku.get('measurementUnit')!='un' or sku.get('unitMultiplier')!=1:
        return None
    rows = response.get('items',[])
    if len(rows)!=1: return None
    row = rows[0]
    if str(row.get('id'))!=str(sku['itemId']) or row.get('seller')!=MAS_SELLER or row.get('quantity')!=1 or row.get('availability')!='available': return None
    if row.get('tax',0)!=0 or row.get('priceTags') or row.get('sellingPrice')!=row.get('price'): return None
    local = any(d.get('warehouseId')=='Inv-Full-3608' and d.get('dockId')=='Muelle-Full-3608' for info in response.get('logisticsInfo',[]) if info.get('itemIndex')==0 for sla in info.get('slas',[]) for d in sla.get('deliveryIds',[]))
    if not local: return None
    name = sku.get('name') or product['productName']
    if not mas_in_scope(name): return None
    price = valid_price(positive(row.get('sellingPrice'))/100, name)
    # Only normalize unambiguous single-pack sizes; other packs remain per unit.
    matches = list(re.finditer(r'(\d+(?:[.,]\d+)?)\s*(kg|grs?|g|ml|cc|cm3|lts?|l)\b',normalize(name)))
    unit,quantity,content = 'unidad',1,'Unidad / presentación indicada'
    if len(matches)==1 and not re.search(r'\b(pack|combo|kit)\b|\b\d+\s*[xu]\b',normalize(name)):
        amount,raw = matches[0].groups(); amount=positive(amount.replace(',','.'))
        unit = 'kg' if raw in ('kg','gr','grs','g') else 'litro'
        quantity = amount/1000 if raw in ('gr','grs','g','ml','cc','cm3') else amount
        content = matches[0].group()
    pid='ean_'+ean
    images=sku.get('images',[])
    p={'id':pid,'ean':ean,'name':name,'brand':product.get('brand') or 'Sin marca','category':category(name),'image_url':images[0].get('imageUrl','') if images else '', 'unit_measure':unit,'net_content_number':quantity,'net_content_str':content}
    source=product.get('link','')
    if urlparse(source).hostname!='www.masonline.com.ar': return None
    o={'id':pid+'@changomas_3608@online','product_id':pid,'supermarket_id':'changomas','branch_id':branch['id'],'branch_name':branch['name'],'branch_address':branch['address'],'regular_price':price,'current_price':price,'price_per_unit':round(price/quantity,2),'unit_label':{'kg':'$ / kg','litro':'$ / L','unidad':'$ / u'}[unit],'query_date':stamp,'is_verified':True,'is_demo':False,'source_url':source,'source_name':'MâsOnline · cotización Neuquén 3608','channel':'online','min_quantity':1,'notes':'Precio de una unidad cotizado sin identificación de cliente, para CP 8300. Despacho desde sucursal 3608. No incluye envío; confirmar mínimo de compra y disponibilidad en la tienda.','source_sku':str(sku['itemId']),'source_seller':MAS_SELLER}
    return p,o

def collect_mas(stamp, terms=None):
    branch=mas_branch(); candidates={}; errors=[]
    for term in terms or TERMS+['aceite natura']:
        try:
            rows=request_json(MAS+'/api/catalog_system/pub/products/search?'+urlencode({'ft':term,'_from':0,'_to':9},quote_via=quote))
            for product in rows:
                for sku in product.get('items',[]):
                    if valid_ean(str(sku.get('ean') or '')): candidates[str(sku['itemId'])]=(product,sku)
        except Exception as error: errors.append(f'{term}: {type(error).__name__}: {error}')
        time.sleep(.2)
    products,observations={},{}
    print(f'ChangoMás: {len(candidates)} SKU candidatos; cotizando en Neuquén.', file=sys.stderr, flush=True)
    for index,(product,sku) in enumerate(candidates.values(),1):
        try:
            # One item per quote: multi-buy/cart discounts cannot contaminate unit prices.
            response=request_json(MAS+'/api/checkout/pub/orderForms/simulation',{'items':[{'id':str(sku['itemId']),'quantity':1,'seller':MAS_SELLER}],'country':'ARG','postalCode':'8300'})
            record=mas_record(product,sku,response,branch,stamp)
            if record:
                p,o=record;products[p['id']]=p;observations[o['id']]=o
        except Exception as error: errors.append(f"SKU {sku['itemId']}: {type(error).__name__}: {error}")
        if index % 25 == 0: print(f'ChangoMás: {index}/{len(candidates)} cotizados, {len(observations)} precios válidos.', file=sys.stderr, flush=True)
        time.sleep(.15)
    if not observations: raise ValueError('Sin cotizaciones locales válidas de ChangoMás; se conserva la última lectura')
    return list(products.values()),list(observations.values()),branch,errors


MAKRO_URL = 'https://makro.com.ar/canastabasicaneuquen/'
MONTHS = {name:index for index,name in enumerate('enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre'.split(),1)}

def plain_html(value):
    return ' '.join(html.unescape(re.sub(r'<[^>]+>', ' ',value)).split())

def parse_makro(page, stamp):
    text=normalize(plain_html(page))
    if 'iva incluido para la sucursal de neuquen' not in text:
        raise ValueError('Makro: no se confirmó sucursal Neuquén e IVA incluido')
    now=datetime.fromisoformat(stamp)
    published=None
    val_match=re.search(r'valida\s+en\s+todas\s+nuestras\s+sucursales\s+del\s+(\d{1,2})/(\d{1,2})/(\d{4})\s+al\s+(\d{1,2})/(\d{1,2})/(\d{4})',text)
    if val_match:
        d1,m1,y1,d2,m2,y2=val_match.groups()
        v_start=datetime(int(y1),int(m1),int(d1),0,0,tzinfo=timezone(timedelta(hours=-3)))
        v_end=datetime(int(y2),int(m2),int(d2),23,59,59,tzinfo=timezone(timedelta(hours=-3)))
        if v_start<=now<=v_end:
            published=v_start
    if not published:
        date_element=re.search(r'<p[^>]*class=["\'][^"\']*mlp-lista-precios__fecha[^"\']*["\'][^>]*>(.*?)</p>',page,re.S)
        date_match=re.search(r'(\d{1,2}) de (\w+) de (\d{4}),\s*(\d{2}):(\d{2})',normalize(plain_html(date_element.group(1)))) if date_element else None
        if not date_match: raise ValueError('Makro: fecha de publicación ausente')
        day,month,year,hour,minute=date_match.groups()
        header_date=datetime(int(year),MONTHS[month],int(day),int(hour),int(minute),tzinfo=timezone(timedelta(hours=-3)))
        if header_date>now or now-header_date>timedelta(days=7): raise ValueError('Makro: lista futura o de más de 7 días')
        published=header_date
    table=re.search(r'<table[^>]*class=["\'][^"\']*mlp-lista-precios__table["\'][^>]*>(.*?)</table>',page,re.S)
    if not table: raise ValueError('Makro: tabla ausente')
    headers=[normalize(plain_html(v)) for v in re.findall(r'<th\b[^>]*>(.*?)</th>',table.group(1),re.S)]
    if headers!=['codigo','producto','precio regular','precio sin impuestos nacionales']:
        raise ValueError('Makro: cambió el orden de columnas; no se importan precios')
    products,observations=[],[]
    for row in re.findall(r'<tr\b[^>]*>(.*?)</tr>',table.group(1),re.S):
        cells=[plain_html(v) for v in re.findall(r'<td\b[^>]*>(.*?)</td>',row,re.S)]
        if not cells: continue
        if len(cells)!=4: raise ValueError('Makro: fila incompleta')
        code,name,regular,_=cells
        if not code.isdigit() or not name: raise ValueError('Makro: producto sin identidad')
        # Unspecified weighed cuts and ambiguous multipacks are not unit prices.
        size=re.search(r'(?:x|\b)(\d+(?:[.,]\d+)?)\s*(kg|grs|gr|g|ml|cc|l)\.?$',normalize(name))
        if not size or re.search(r'\d+\s*(?:s|u|un)\s*x',normalize(name)): continue
        if not re.fullmatch(r'\$\s*[0-9.]+,\d{2}',regular): raise ValueError('Makro: importe no reconocido')
        price=valid_price(regular.replace('$','').replace('.','').replace(',','.').strip(), name)
        amount,raw=size.groups();amount=positive(amount.replace(',','.'))
        unit='kg' if raw in ('kg','g','gr','grs') else 'litro'
        quantity=amount/1000 if raw in ('g','gr','grs','ml','cc') else amount
        pid='makro_'+code
        cat=category(name)
        if normalize(name).startswith(('gaseo ','soda ')): cat='Bebidas'
        product={'id':pid,'name':name,'brand':'Según descripción','category':cat,'image_url':'','unit_measure':unit,'net_content_number':quantity,'net_content_str':f'{amount:g} {raw}'}
        observation={'id':pid+'@makro_neuquen@store','product_id':pid,'supermarket_id':'makro','branch_id':'makro_neuquen','branch_name':'Makro Mayorista Neuquén','branch_address':'Teodoro Planas 4141, esquina El Cholar','regular_price':price,'current_price':price,'price_per_unit':round(price/quantity,2),'unit_label':'$ / kg' if unit=='kg' else '$ / L','query_date':published.isoformat(),'retrieved_at':stamp,'is_verified':True,'is_demo':False,'source_url':MAKRO_URL,'source_name':'Makro · lista diaria Neuquén','channel':'store','min_quantity':1,'notes':'Precio regular con IVA incluido. Fecha del relevamiento publicado por Makro; consultar stock y condiciones en la sucursal. El código interno no es un EAN.'}
        products.append(product);observations.append(observation)
    if not observations: raise ValueError('Makro: sin presentaciones unitarias comprobables')
    return products,observations,None,[]

def _fetch_sepa_bytes(url, timeout=35):
    headers = {'User-Agent': ANONIMA_UA, 'Accept': '*/*', 'Accept-Language': 'es-AR,es;q=0.9'}
    with request_with_retry(Request(url, headers=headers), timeout=timeout) as response:
        return response.read()


def _sepa_helpers():
    return {
        'normalize': normalize,
        'valid_price': valid_price,
        'valid_ean': valid_ean,
        'parse_size': parse_size,
        'category': category,
        'positive': positive,
    }


def collect_makro_html(stamp):
    headers={'User-Agent':'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36','Accept':'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8'}
    with request_with_retry(Request(MAKRO_URL,headers=headers),timeout=25) as response:
        page=response.read().decode('utf-8')
    return parse_makro(page,stamp)


def collect_makro(stamp):
    try:
        return sepa_mayorista.collect_makro_sepa(stamp, _fetch_sepa_bytes, _sepa_helpers())
    except Exception as sepa_err:
        try:
            return collect_makro_html(stamp)
        except Exception as web_err:
            raise ValueError(f'Makro SEPA ({sepa_err}); web ({web_err})') from web_err


VITAL_URL='https://tiendaonline.vital.com.ar'

def vital_catalog(page):
    match=re.search(r'<template data-type="json" data-varname="__STATE__">\s*<script>(.*?)</script>',page,re.S)
    if not match: raise ValueError('Vital: catálogo público no encontrado')
    state=json.loads(match.group(1)); products=[]
    for value in state.values():
        if not isinstance(value,dict) or value.get('__typename')!='Product': continue
        for reference in value.get('items',value.get('items({"filter":"ALL_AVAILABLE"})',[])):
            sku=state.get(reference.get('id'),{})
            if sku.get('__typename')!='SKU' or not valid_ean(str(sku.get('ean') or '')): continue
            images=[state.get(r.get('id'),{}) for r in sku.get('images',[])]
            products.append((value,{**sku,'images':images}))
    if not products: raise ValueError('Vital: sin SKU identificados')
    return products

def vital_record(product,sku,response,stamp):
    rows=response.get('items',[])
    if len(rows)!=1: return None
    row=rows[0]
    if row.get('seller')!='arvitalne' or str(row.get('id'))!=str(sku['itemId']) or row.get('quantity')!=1 or row.get('availability')!='available': return None
    if str(row.get('measurementUnit','')).lower()!='un' or row.get('tax',0)!=0 or row.get('priceTags'): return None
    multiple=positive(row.get('unitMultiplier'))
    if not multiple.is_integer() or multiple!=sku.get('unitMultiplier'): return None
    price=positive(row.get('price'))
    if abs(positive(row.get('sellingPrice'))-price*multiple)>.5: return None
    if row.get('priceDefinition',{}).get('pricePerUnit')!=price: return None
    addresses=[sla.get('pickupStoreInfo',{}).get('address') or {} for info in response.get('logisticsInfo',[]) if info.get('itemIndex')==0 for sla in info.get('slas',[]) if sla.get('deliveryChannel')=='pickup-in-point']
    local=next((a for a in addresses if normalize(a.get('city'))=='neuquen' and a.get('postalCode')=='8300' and a.get('country')=='ARG'),None)
    if not local: return None
    name=sku['name'];ean=str(sku.get('ean') or '')
    if re.search(r'\d+\s*/\s*\d+',name): return None
    if not valid_ean(ean) or not mas_in_scope(name): return None
    size=re.search(r'(\d+(?:[.,]\d+)?)\s*(kg|grs?|g|ml|cc|lts?|l)\b',normalize(name))
    unit,quantity,content='unidad',1,'Unidad / presentación indicada'
    if size:
        amount,raw=size.groups();amount=positive(amount.replace(',','.'))
        unit='kg' if raw in ('kg','g','gr','grs') else 'litro'
        quantity=amount/1000 if raw in ('g','gr','grs','ml','cc') else amount
        content=size.group()
        pack=re.search(r'(\d+)\s*u\s+\d',normalize(name))
        if pack:
            quantity*=int(pack.group(1));content=f'{quantity:g} {unit} (pack)'
    pid='ean_'+ean;price=valid_price(price/100, name)
    link=product.get('linkText','')
    if not link or '/' in link or '?' in link: return None
    images=sku.get('images',[])
    p={'id':pid,'ean':ean,'name':name,'brand':product.get('brand') or 'Según descripción','category':category(name),'image_url':images[0].get('imageUrl','') if images else '', 'unit_measure':unit,'net_content_number':quantity,'net_content_str':content}
    o={'id':pid+'@vital_neuquen@online','product_id':pid,'supermarket_id':'vital','branch_id':'vital_neuquen','branch_name':'Vital Neuquén','branch_address':'Ruta Nacional 22 Km 1218','regular_price':price,'current_price':price,'price_per_unit':round(price/quantity,2),'unit_label':{'kg':'$ / kg','litro':'$ / L','unidad':'$ / u'}[unit],'query_date':stamp,'is_verified':True,'is_demo':False,'source_url':VITAL_URL+'/'+link+'/p','source_name':'Vital · cotización de retiro Neuquén','channel':'online','min_quantity':int(multiple),'quantity_multiple':int(multiple),'notes':f'Precio por unidad. Compra por bulto de {int(multiple)} unidades: ${price*multiple:.2f}. Cotización sin cliente identificado, retiro en Neuquén. Confirmar stock y condiciones en la tienda.','source_sku':str(sku['itemId']),'source_seller':'arvitalne'}
    return p,o

def collect_vital(stamp):
    regions=request_json(VITAL_URL+'/api/checkout/pub/regions?country=ARG&postalCode=8300&sc=1')
    if not any(s.get('id')=='arvitalne' for region in regions for s in region.get('sellers',[])):
        raise ValueError('Vital: no se confirmó vendedor de Neuquén')
    with request_with_retry(Request(VITAL_URL+'/',headers={'User-Agent':'RadarPreciosNeuquen/1.1'}),timeout=25) as response:
        page = response.read().decode('utf-8')
    try:
        candidates = vital_catalog(page)
    except ValueError:
        # La portada puede cargar el catálogo por JavaScript. Solo reutilizar
        # identificadores y presentación. Se cotiza cada SKU contra el vendedor local.
        items = read_json(Path(__file__).with_name('vital-skus.json'), [])
        candidates = [(item, {**item, 'images': [{'imageUrl': item['image_url']}]})
                      for item in items]
    products,observations,errors={},{},[]
    for index,(product,sku) in enumerate(candidates,1):
        try:
            result=request_json(VITAL_URL+'/api/checkout/pub/orderForms/simulation',{'items':[{'id':str(sku['itemId']),'quantity':1,'seller':'arvitalne'}],'country':'ARG','postalCode':'8300'})
            record=vital_record(product,sku,result,stamp)
            if record:
                p,o=record;products[p['id']]=p;observations[o['id']]=o
        except Exception as error: errors.append(f"SKU {sku['itemId']}: {type(error).__name__}: {error}")
        if index%25==0:print(f'Vital: {index}/{len(candidates)} cotizados, {len(observations)} precios válidos.',file=sys.stderr,flush=True)
        time.sleep(.15)
    if not observations: raise ValueError('Vital: sin precios locales válidos')
    return list(products.values()),list(observations.values()),None,errors


YAGUAR='https://yaguar.com.ar/neuquen'
YAGUAR_HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
    'Accept': 'application/json, text/plain, */*',
    'Accept-Language': 'es-AR,es;q=0.9,en-US;q=0.8,en;q=0.7',
    'Sec-Ch-Ua': '"Google Chrome";v="131", "Chromium";v="131", "Not_A Brand";v="24"',
    'Sec-Ch-Ua-Mobile': '?0',
    'Sec-Ch-Ua-Platform': '"Windows"',
    'Sec-Fetch-Dest': 'empty',
    'Sec-Fetch-Mode': 'cors',
    'Sec-Fetch-Site': 'same-origin',
    'Referer': 'https://yaguar.com.ar/neuquen/'
}

def yagu_json(url):
    with request_with_retry(Request(url,headers=YAGUAR_HEADERS),timeout=25) as response:
        return json.loads(response.read().decode('utf-8-sig'))


def yagu_record(item,stamp):
    link=urlparse(item.get('permalink',''))
    if link.scheme!='https' or link.netloc!='yaguar.com.ar' or not link.path.startswith('/neuquen/producto/'): raise ValueError('Producto fuera de la tienda Neuquén')
    if item.get('type')!='simple' or not item.get('is_purchasable') or not item.get('is_in_stock') or item.get('is_on_backorder'): return None
    prices,limits=item.get('prices') or {},item.get('add_to_cart') or {}
    if prices.get('currency_code')!='ARS' or prices.get('price_range') is not None: raise ValueError('Moneda o precio ambiguo')
    decimals=prices.get('currency_minor_unit')
    if type(decimals) is not int or not 0<=decimals<=2: raise ValueError('Escala monetaria desconocida')
    def money(key):
        raw=str(prices.get(key) or '')
        if not raw.isdigit(): raise ValueError('Importe no reconocido')
        return int(raw)/10**decimals
    price=valid_price(money('price'), item.get('name'))
    regular=price if not str(prices.get('regular_price') or '').isdigit() else valid_price(money('regular_price'), item.get('name'))
    minimum,multiple=limits.get('minimum'),limits.get('multiple_of')
    if type(minimum) is not int or minimum<1 or type(multiple) is not int or multiple<1: raise ValueError('Cantidad ambigua')
    name=str(item.get('name') or '').strip()
    if not name or not mas_in_scope(name): return None
    matches=list(re.finditer(r'(\d+(?:[.,]\d+)?)\s*(kg|grs?|g|ml|cc|cm3|lts?|l)\b',normalize(name)))
    unit,quantity,content='unidad',1,'Unidad / presentación indicada'
    if len(matches)==1 and not re.search(r'\b(pack|combo|kit)\b|\b\d+\s*[xu]\b',normalize(name)):
        amount,raw=matches[0].groups();amount=positive(amount.replace(',','.'))
        unit='kg' if raw in ('kg','gr','grs','g') else 'litro'
        quantity=amount/1000 if raw in ('gr','grs','g','ml','cc','cm3') else amount
        content=matches[0].group()
    pid='yaguar_'+str(item['id'])
    brands=item.get('brands') or []
    brand=brands[0].get('name') if brands and isinstance(brands[0],dict) and brands[0].get('name') else 'Según descripción'
    product={'id':pid,'name':name.capitalize(),'brand':brand,'category':category(name),'image_url':(item.get('images') or [{}])[0].get('src',''),'unit_measure':unit,'net_content_number':quantity,'net_content_str':content}
    notes='Cotización oficial de la sucursal Yaguar Neuquén (Félix San Martín 1550).'
    if minimum>1:
        notes+=f' Mínimo de compra: {minimum} unidades'
        if multiple>1: notes+=f' en múltiplos de {multiple}'
        notes+='.'
    obs={'id':pid+'@yaguar_neuquen@online','product_id':pid,'supermarket_id':'yaguar','branch_id':'yaguar_neuquen','branch_name':'Yaguar Mayorista Neuquén','branch_address':'Félix San Martín 1550 (Ruta 22 colectora norte)','regular_price':max(regular,price),'current_price':price,'price_per_unit':round(price/quantity,2),'unit_label':{'kg':'$ / kg','litro':'$ / L','unidad':'$ / u'}[unit],'query_date':stamp,'is_verified':True,'price_validation':'local_unit_price','is_demo':False,'source_url':item['permalink'],'source_name':'Yaguar Neuquén (tienda oficial)','channel':'online','min_quantity':minimum,'quantity_multiple':multiple if multiple>1 else 1,'notes':notes}
    return product,obs

def collect_yaguar(stamp,terms=None,per_page=100,pages=3,allow_sepa_fallback=False):
    try:
        site=yagu_json(YAGUAR+'/wp-json/')
    except (HTTPError, URLError, TimeoutError, OSError) as net_err:
        if allow_sepa_fallback:
            return sepa_mayorista.collect_yaguar_sepa(stamp, _fetch_sepa_bytes, _sepa_helpers())
        raise
    if 'neuquen' not in normalize(str(site.get('name',''))): raise ValueError('No se confirmó la tienda de Neuquén')
    if str(site.get('timezone_string','')).lower()!='america/argentina/buenos_aires': raise ValueError('Zona horaria inesperada')
    products,observations,errors,at_limit={},{},[],[]
    branch={'id':'yaguar_neuquen','supermarket_id':'yaguar','name':'Yaguar Mayorista Neuquén','brand_name':'Yaguar','type':'mayorista','address':'Félix San Martín 1550 (Ruta 22 colectora norte)','city':'Neuquén Capital','postal_code':'8300','lat':-38.95850,'lng':-68.04250,'has_ecommerce':True,'ecommerce_url':'https://yaguar.com.ar/neuquen/'}
    for term in terms or TERMS:
        for page in range(1,pages+1):
            try:
                rows=yagu_json(YAGUAR+'/wp-json/wc/store/v1/products?'+urlencode({'search':term,'per_page':per_page,'page':page},quote_via=quote))
                if not isinstance(rows,list): raise ValueError('Respuesta de catálogo inválida')
                if page==pages and len(rows)>=per_page: at_limit.append(term)
                for item in rows:
                    try:
                        record=yagu_record(item,stamp)
                        if record:
                            product,obs=record
                            products[product['id']],observations[obs['id']]=product,obs
                    except (KeyError,TypeError,ValueError) as error: errors.append(f'{term} p{page}: descartado: {error}')
                if len(rows)<per_page: break
                time.sleep(.2)
            except Exception as error:
                errors.append(f'{term} p{page}: {type(error).__name__}: {error}');break
    if not observations:
        if allow_sepa_fallback:
            return sepa_mayorista.collect_yaguar_sepa(stamp, _fetch_sepa_bytes, _sepa_helpers())
        detail='; '.join(errors[:3]) or 'respuesta vacía'
        raise ValueError('Yaguar: sin precios válidos ('+detail+'); se conserva la última lectura')
    return list(products.values()),list(observations.values()),branch,errors+[f'{t}: la consulta llegó al tope de páginas (posible recorte)' for t in at_limit]


ANONIMA_URL = 'https://www.laanonima.com.ar'
ANONIMA_API = 'https://api.laanonima.com.ar'
ANONIMA_UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'
ANONIMA_HEADERS = {
    'User-Agent': ANONIMA_UA,
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8',
    'Accept-Language': 'es-AR,es;q=0.9,en-US;q=0.8,en;q=0.7',
    'Sec-Ch-Ua': '"Google Chrome";v="131", "Chromium";v="131", "Not_A Brand";v="24"',
    'Sec-Ch-Ua-Mobile': '?0',
    'Sec-Ch-Ua-Platform': '"Windows"',
    'Sec-Fetch-Dest': 'document',
    'Sec-Fetch-Mode': 'navigate',
    'Sec-Fetch-Site': 'same-origin',
    'Sec-Fetch-User': '?1',
    'Upgrade-Insecure-Requests': '1',
    'Referer': 'https://www.laanonima.com.ar/',
    'Cookie': 'codigoPostal=8300; Id-Sucursal-Super=8; descripcionLocalidadCabezal=Neuqu%C3%A9n%20Paseo%20de%20la%20Patagonia; seleccionocp=1; idZonaPrecio=8'
}

class AnonimaCardParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.items = []
        self.in_item = False
        self.card = None

    def handle_starttag(self, tag, attrs):
        attr_dict = {k.lower(): v for k, v in attrs}
        classes = attr_dict.get('class', '').split()
        if tag == 'div' and 'producto-item' in classes:
            if self.card and self.card.get('code'):
                self.items.append(self.card)
            self.in_item = True
            self.card = {'code': None, 'name': None, 'brand': None, 'price': None, 'regular_price': None, 'offer_price': None, 'href': None, 'image_url': '', 'stock': None}
        if self.in_item and self.card:
            if tag == 'a' and 'data-codigo' in attr_dict:
                self.card['code'] = attr_dict.get('data-codigo')
                self.card['name'] = attr_dict.get('data-nombre')
                self.card['brand'] = attr_dict.get('data-marca')
                self.card['price'] = attr_dict.get('data-precio')
                self.card['regular_price'] = attr_dict.get('data-precio_anterior')
                self.card['offer_price'] = attr_dict.get('data-precio_oferta')
                self.card['href'] = attr_dict.get('href')
            if 'data-stock' in attr_dict and not self.card['stock']:
                self.card['stock'] = attr_dict.get('data-stock')
            if tag == 'img' and 'data-src' in attr_dict and not self.card['image_url']:
                self.card['image_url'] = attr_dict.get('data-src')

    def close(self):
        super().close()
        if self.card and self.card.get('code'):
            self.items.append(self.card)
            self.card = None

def anonima_branch():
    branch_headers = {
        'User-Agent': ANONIMA_UA,
        'Accept': 'application/json, text/plain, */*',
        'Accept-Language': 'es-AR,es;q=0.9',
        'Origin': 'https://www.laanonima.com.ar',
        'Referer': 'https://www.laanonima.com.ar/',
        'Sec-Ch-Ua': '"Google Chrome";v="131", "Chromium";v="131", "Not_A Brand";v="24"',
        'Sec-Ch-Ua-Mobile': '?0',
        'Sec-Ch-Ua-Platform': '"Windows"',
        'Sec-Fetch-Dest': 'empty',
        'Sec-Fetch-Mode': 'cors',
        'Sec-Fetch-Site': 'same-site'
    }
    req = Request(ANONIMA_API + '/sucursal/8300', headers=branch_headers)
    with request_with_retry(req, timeout=15) as res:
        data = json.loads(res.read().decode('utf-8'))
    super_data = data.get('super') or {}
    sucursales = super_data.get('sucursales') or []
    branch = next((s for s in sucursales if 'neuquen' in normalize(s.get('descLocalidad', '')) and s.get('idSucursalSuper') == '8'), None)
    if not branch or not super_data.get('haySucursalSuper'):
        raise ValueError('No se confirmó la sucursal de La Anónima en Neuquén (Paseo de la Patagonia)')
    raw_addr = branch.get('direccion', 'Antártida Argentina 1111').split('<')[0].strip()
    return {
        'id': 'la_anonima_patagonia',
        'supermarket_id': 'la_anonima',
        'name': 'La Anónima · Paseo de la Patagonia',
        'brand_name': 'La Anónima',
        'type': 'minorista',
        'address': raw_addr or 'Antártida Argentina 1111',
        'city': 'Neuquén',
        'postal_code': '8300',
        'lat': -38.94662,
        'lng': -68.07421,
        'opening_hours': 'Lun a Dom 9:00 a 21:30 hs',
        'logo_color': '#2563eb',
        'badge_bg': 'bg-blue-50',
        'badge_text': 'La Anónima',
        'has_ecommerce': True,
        'ecommerce_url': ANONIMA_URL
    }

def anonima_record(item, branch, stamp, ean=None):
    code = str(item.get('code') or '').strip()
    name = html.unescape(str(item.get('name') or '')).strip()
    if not code or not name or not mas_in_scope(name): return None
    stock_val = str(item.get('stock') or '').strip()
    if not stock_val.isdigit() or int(stock_val) <= 0: return None
    price = valid_price(item.get('price'), name)
    raw_reg = item.get('regular_price')
    regular = valid_price(raw_reg, name) if raw_reg and str(raw_reg).isdigit() else price
    regular_price = max(regular, price)

    matches = list(re.finditer(r'(\d+(?:[.,]\d+)?)\s*(kg|grs?|g|ml|cc|cm3|lts?|l)\b', normalize(name)))
    unit, quantity, content = 'unidad', 1, 'Unidad / presentación indicada'
    is_pack = bool(re.search(r'\b(pack|combo|kit)\b|\b\d+\s*[xu]\b', normalize(name)))
    if not is_pack and len(matches) == 1:
        m = matches[0]
        rem = normalize(name)[:m.start()] + normalize(name)[m.end():]
        if re.search(r'(?:\bx\s*\d+\b|\b\d+\s*x\b)', rem):
            is_pack = True
    if len(matches) == 1 and not is_pack:
        amount, raw = matches[0].groups()
        amount = positive(amount.replace(',', '.'))
        unit = 'kg' if raw in ('kg', 'gr', 'grs', 'g') else 'litro'
        quantity = amount / 1000 if raw in ('gr', 'grs', 'g', 'ml', 'cc', 'cm3') else amount
        content = matches[0].group()

    pid = 'ean_' + str(ean) if ean and valid_ean(str(ean)) else 'anonima_' + code
    brand = str(item.get('brand') or 'La Anónima').strip()
    product = {
        'id': pid,
        'name': name.capitalize(),
        'brand': brand,
        'category': category(name),
        'image_url': item.get('image_url') or '',
        'unit_measure': unit,
        'net_content_number': quantity,
        'net_content_str': content
    }
    if ean and valid_ean(str(ean)):
        product['ean'] = str(ean)

    href = str(item.get('href') or '').strip()
    source_url = f'{ANONIMA_URL}{href}' if href.startswith('/') else ANONIMA_URL
    notes = 'Precio del catálogo online de La Anónima para la sucursal Paseo de la Patagonia (CP 8300). Confirmar disponibilidad y promociones en la tienda.'
    discount = round(((regular_price - price) / regular_price) * 100) if regular_price > price else 0
    if discount > 0:
        notes += f' Oferta online: {discount}% de descuento sobre precio regular (${regular_price:g}).'

    obs = {
        'id': pid + '@la_anonima_patagonia@online',
        'product_id': pid,
        'supermarket_id': 'la_anonima',
        'branch_id': branch['id'],
        'branch_name': branch['name'],
        'branch_address': branch['address'],
        'regular_price': regular_price,
        'current_price': price,
        'price_per_unit': round(price / quantity, 2),
        'unit_label': {'kg': '$ / kg', 'litro': '$ / L', 'unidad': '$ / u'}[unit],
        'query_date': stamp,
        'is_verified': True,
        'is_demo': False,
        'source_url': source_url,
        'source_name': 'La Anónima · sucursal Paseo de la Patagonia',
        'channel': 'online',
        'min_quantity': 1,
        'notes': notes
    }
    if discount > 0:
        obs['discount_percentage'] = discount
        obs['promo_label'] = 'Oferta online'
    return product, obs

def collect_la_anonima(stamp, terms=None, max_detail_eans=25):
    branch = anonima_branch()
    raw_candidates, errors = {}, []
    for term in terms or TERMS:
        try:
            req = Request(f'{ANONIMA_URL}/buscar/{quote(term)}', headers=ANONIMA_HEADERS)
            with request_with_retry(req, timeout=15) as res:
                page = res.read().decode('utf-8', errors='ignore')
            parser = AnonimaCardParser()
            parser.feed(page)
            parser.close()
            for item in parser.items:
                code = str(item.get('code') or '').strip()
                if code and code not in raw_candidates:
                    raw_candidates[code] = item
            time.sleep(0.2)
        except Exception as error:
            errors.append(f'{term}: {type(error).__name__}: {error}')

    eans = {}
    ean_count = 0
    if max_detail_eans > 0:
        for code, item in raw_candidates.items():
            if ean_count >= max_detail_eans:
                break
            href = item.get('href')
            if not href or not href.startswith('/'):
                continue
            try:
                detail_url = f'{ANONIMA_URL}{href}'
                req = Request(detail_url, headers=ANONIMA_HEADERS)
                with request_with_retry(req, timeout=10) as res:
                    detail_page = res.read().decode('utf-8', errors='ignore')
                m = re.search(r'data-flix-ean=\"(\d+)\"', detail_page)
                if m and valid_ean(m.group(1)):
                    eans[code] = m.group(1)
                ean_count += 1
                time.sleep(0.15)
            except Exception:
                pass

    products, observations = {}, {}
    for code, item in raw_candidates.items():
        try:
            record = anonima_record(item, branch, stamp, ean=eans.get(code))
            if record:
                p, o = record
                products[p['id']], observations[o['id']] = p, o
        except (ValueError, TypeError) as error:
            errors.append(f'art_{code}: {error}')

    if not observations:
        raise ValueError('La Anónima: sin precios válidos; se conserva la última lectura')
    return list(products.values()), list(observations.values()), branch, errors

COTO_SUCURSALES = 'https://www.coto.com.ar/sucursales/'
COTO_SEARCH = 'https://ac.cnstrc.com/search'
COTO_KEY = 'key_r6xzz4IAoTWcipni'
COTO_PRODUCT_BASE = 'https://www.cotodigital.com.ar/sitios/cdigi/browse/'
COTO_HEADERS = {
    'User-Agent': ANONIMA_UA,
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
    'Accept-Language': 'es-AR,es;q=0.9'
}

def coto_parse_branches(page):
    """Extrae las sucursales de la lista pública en la web de Coto; devuelve lista de dicts."""
    rows = re.findall(r'"sucursal"\s*:\s*"?(\d{3})"?\s*,\s*"nombre"\s*:\s*"([^"]*)"\s*,\s*"direccion"\s*:\s*"([^"]*)"', page)
    return [{'code': code, 'name': html.unescape(nombre), 'address': html.unescape(direccion)} for code, nombre, direccion in rows]

def coto_branch(page=None):
    if page is None:
        req = Request(COTO_SUCURSALES, headers=COTO_HEADERS)
        with request_with_retry(req, timeout=20) as res:
            page = res.read().decode('utf-8', errors='ignore')
    candidates = [r for r in coto_parse_branches(page)
                  if 'neuquen' in normalize(r['name']) and 'neuquen' in normalize(r['address'])]
    if not candidates: raise ValueError('No se encontró la sucursal de Coto en Neuquén en la lista pública')
    code = candidates[0]['code']
    address = html.unescape(candidates[0]['address'].title()).replace('Dr Ramon','Dr. Ramón').replace('N 7','Nº 7').strip()
    return code, {'id':'coto_'+code,'supermarket_id':'coto','name':'Coto · Neuquén','brand_name':'Coto','type':'minorista','address':address,'city':'Neuquén','postal_code':'8300','lat':-38.9411580,'lng':-68.0631931,'opening_hours':'Lun a Jue 8:00-21:30 · Vie y Sáb 8:00-22:00 · Dom 8:00-21:30','logo_color':'#dc2626','badge_bg':'bg-red-50','badge_text':'Coto','has_ecommerce':True,'ecommerce_url':'https://www.cotodigital.com.ar'}

def coto_record(item, store, branch, stamp):
    if not isinstance(item, dict): return None
    data = item.get('data') if isinstance(item.get('data'), dict) else {}
    name = html.unescape(str(data.get('sku_display_name') or item.get('value') or '')).strip()
    norm = normalize(name)
    if not name or not mas_in_scope(name): return None
    if re.search(r'\bx\s*\.?\s*kg\b|\bpor kg\b', norm): return None  # pesable: precio variable por unidad real
    sku = ''.join(ch for ch in str(data.get('sku_id') or '') if ch.isdigit())
    if not sku: raise ValueError('SKU ausente')
    if branch and branch.get('id') and branch['id'] != 'coto_'+str(store): raise ValueError('Sucursal '+str(store)+' no coincide con '+str(branch.get('id')))
    price_rows = [p for p in (data.get('price') or []) if str(p.get('store'))==store]
    if not price_rows or not isinstance(price_rows[0].get('listPrice'),(int,float)) or isinstance(price_rows[0].get('listPrice'),(bool,)): return None
    regular = valid_price(positive(price_rows[0]['listPrice']), name)
    current = regular
    # Discounts are global and do not prove quantity, validity or local eligibility.
    # Keep only the explicitly regional list price until conditions are verified.
    ean_val = str(data.get('product_main_ean') or '')
    ean_ok = bool(ean_val) and valid_ean(ean_val)
    pid = ('ean_'+ean_val) if ean_ok else ('coto_'+sku)
    is_pack = bool(re.search(r'\b(pack|combo|kit)\b|\b\d+\s*[xu]\b', norm))
    if is_pack: return None  # multipack: presentación total ambigua; mismo criterio que las demás fuentes
    unit, quantity, content = parse_size(norm) or ('unidad', 1, 'Unidad / presentación indicada')
    brand = str(data.get('product_brand') or '').strip() or 'Según descripción'
    product = {'id':pid,'name':name.capitalize(),'brand':brand,'category':category(name),'image_url':str(data.get('image_url') or ''),'unit_measure':unit,'net_content_number':quantity,'net_content_str':content}
    if ean_ok: product['ean'] = ean_val
    web_path = str(data.get('url') or '')
    source_url = COTO_PRODUCT_BASE + web_path if web_path.startswith('_') else COTO_SUCURSALES
    notes = 'Precio de lista online de la sucursal 185 Neuquén. No incluye descuentos globales ni promociones por cantidad sin validar. Puede diferir de la góndola. Confirmar stock en la tienda.'
    if regular > current:
        notes += ' Publica '+str(round(((regular-current)/regular)*100))+'% menos que su precio de lista (${:g}).'.format(regular)
    obs = {'id':pid+'@'+branch['id']+'@online','product_id':pid,'supermarket_id':'coto','branch_id':branch['id'],'branch_name':branch['name'],'branch_address':branch['address'],'regular_price':regular,'current_price':current,'price_per_unit':round(current/quantity,2),'unit_label':{'kg':'$ / kg','litro':'$ / L','unidad':'$ / u'}[unit],'query_date':stamp,'is_verified':True,'is_demo':False,'source_url':source_url,'source_name':'Coto · tienda online '+branch['name'][6:],'channel':'online','min_quantity':1,'notes':notes}
    if regular > current:
        obs['discount_percentage'] = round(((regular-current)/regular)*100)
        obs['promo_label'] = 'Oferta Coto'
    return product, obs

def collect_coto(stamp, terms=None, per_page=100, pages=20):
    try:
        code, branch = coto_branch()
    except (URLError, TimeoutError):
        # El directorio puede estar caído aunque el catálogo siga cotizando por local.
        branches = read_json(ROOT / 'src/data/branches.json', [])
        local = [b for b in branches if b['id'] == 'coto_185' and
                 b['supermarket_id'] == 'coto' and b['postal_code'] == '8300']
        if len(local) != 1:
            raise
        code, branch = '185', local[0]
    products, observations, errors, capped = {}, {}, [], []
    for term in terms or TERMS:
        for page in range(1, pages+1):
            try:
                url = COTO_SEARCH+'/'+quote(term)+'?'+urlencode({'key':COTO_KEY,'num_results_per_page':per_page,'page':page})
                req = Request(url, headers={**COTO_HEADERS,'Accept':'application/json,*/*;q=0.8'})
                with request_with_retry(req, timeout=20) as res:
                    payload = json.loads(res.read().decode('utf-8-sig'))
                response = payload.get('response',{})
                items = response.get('selected_items') or response.get('results') or []
                if not isinstance(items, list) or not items: break
                for item in items:
                    try:
                        record = coto_record(item, code, branch, stamp)
                        if record:
                            product, obs = record
                            products[product['id']], observations[obs['id']] = product, obs
                    except (ValueError,TypeError,KeyError) as error: errors.append(f'{term} p{page}: descartado: {error}')
                if page == pages and len(items) >= per_page: capped.append(term)
                if len(items) < per_page: break
                time.sleep(0.25)
            except Exception as error:
                errors.append(f'{term} p{page}: {type(error).__name__}: {error}')
                break
    if not observations:
        detail = '; '.join(errors[:3]) or 'respuesta vacía'
        raise ValueError('Coto: sin precios válidos ('+detail.rstrip('; ')+"); se conserva la última lectura")
    return list(products.values()), list(observations.values()), branch, errors + [f'{t}: la consulta llegó al tope de páginas (posible recorte)' for t in capped]


JUMBO_SEARCH = 'https://www.jumbo.com.ar/api/catalog_system/pub/products/search'
JUMBO_SESSION = 'https://www.jumbo.com.ar/api/sessions?sc=32'
JUMBO_SIM = 'https://www.jumbo.com.ar/api/checkout/pub/orderForms/simulation?sc=32'
JUMBO_SELLER = 'jumboargentinaj5216neuquen'
JUMBO_BRANCH = {
    'id': 'jumbo_portal_patagonia',
    'supermarket_id': 'jumbo',
    'name': 'Jumbo · Portal Patagonia',
    'brand_name': 'Jumbo',
    'type': 'minorista',
    'address': 'Juan Julián Lastra 2400',
    'city': 'Neuquén',
    'postal_code': '8300',
    'lat': -38.96021,
    'lng': -68.09273,
    'opening_hours': 'Lun a Dom 8:00 a 22:00 hs',
    'logo_color': '#15803d',
    'badge_bg': 'bg-emerald-50',
    'badge_text': 'Jumbo Hiper',
    'has_ecommerce': True,
    'ecommerce_url': 'https://www.jumbo.com.ar'
}
JUMBO_HEADERS = {
    'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Accept': 'application/json, text/plain, */*'
}

def init_jumbo_session():
    reg_id = base64.b64encode(f"SW#{JUMBO_SELLER}".encode('utf-8')).decode('utf-8')
    payload = {
        "public": {
            "buyselectMethod": {"value": "recogida"},
            "regionId": {"value": reg_id},
            "selectedSeller": {"value": JUMBO_SELLER},
            "geoCoordinates": {"value": "-68.0927295000,-38.9602105000"}
        }
    }
    req = Request(JUMBO_SESSION, data=json.dumps(payload).encode('utf-8'), headers={**JUMBO_HEADERS, 'Content-Type': 'application/json'})
    with request_with_retry(req, timeout=15) as res:
        cookies = [c.split(';')[0] for c in res.headers.get_all('Set-Cookie', [])]
        return '; '.join(cookies)

def jumbo_record(product, sku, local_price, local_list_price, branch, stamp):
    name = html.unescape(str(sku.get('name') or product.get('productName') or '')).strip()
    norm = normalize(name)
    if not name or not mas_in_scope(name): return None
    if re.search(r'\bx\s*\.?\s*kg\b|\bpor kg\b', norm): return None
    sku_id = ''.join(ch for ch in str(sku.get('itemId') or '') if ch.isdigit())
    if not sku_id: return None
    ean_val = str(sku.get('ean') or '').strip()
    ean_ok = bool(ean_val) and valid_ean(ean_val)
    pid = ('ean_' + ean_val) if ean_ok else ('jumbo_' + sku_id)
    
    is_pack = bool(re.search(r'\b(pack|combo|kit)\b|\b\d+\s*[xu]\b', norm))
    if is_pack: return None
    unit, quantity, content = parse_size(norm) or ('unidad', 1, 'Unidad / presentación indicada')
    
    brand = str(product.get('brand') or '').strip() or 'Según descripción'
    images = sku.get('images', [])
    image_url = images[0].get('imageUrl', '') if images else ''
    prod_data = {
        'id': pid,
        'name': name.capitalize(),
        'brand': brand,
        'category': category(name),
        'image_url': image_url,
        'unit_measure': unit,
        'net_content_number': quantity,
        'net_content_str': content
    }
    if ean_ok: prod_data['ean'] = ean_val
    
    source_url = str(product.get('link') or 'https://www.jumbo.com.ar')
    current = valid_price(local_price, name)
    regular = valid_price(local_list_price, name) if (local_list_price and local_list_price >= current) else current
    
    notes = 'Precio verificado de Jumbo Neuquén (Portal Patagonia, J.J. Lastra 2400). Retiro en tienda y entrega a domicilio disponibles.'
    if regular > current:
        disc_pct = round(((regular - current) / regular) * 100)
        notes += f' Publica {disc_pct}% de descuento sobre precio de lista (${regular:g}).'
    
    obs = {
        'id': pid + '@' + branch['id'] + '@online',
        'product_id': pid,
        'supermarket_id': 'jumbo',
        'branch_id': branch['id'],
        'branch_name': branch['name'],
        'branch_address': branch['address'],
        'regular_price': regular,
        'current_price': current,
        'price_per_unit': round(current / quantity, 2),
        'unit_label': {'kg': '$ / kg', 'litro': '$ / L', 'unidad': '$ / u'}[unit],
        'query_date': stamp,
        'is_verified': True,
        'is_demo': False,
        'source_url': source_url,
        'source_name': 'Jumbo · tienda online Portal Patagonia',
        'channel': 'online',
        'min_quantity': 1,
        'notes': notes,
        'source_sku': sku_id,
        'source_seller': JUMBO_SELLER
    }
    if regular > current:
        obs['discount_percentage'] = round(((regular - current) / regular) * 100)
        obs['promo_label'] = 'Oferta Jumbo'
    return prod_data, obs

def jumbo_quote_is_local(row):
    return (row.get('seller') == JUMBO_SELLER and row.get('availability') == 'available'
            and row.get('quantity') == 1 and row.get('measurementUnit') == 'un'
            and row.get('unitMultiplier') == 1 and row.get('tax', 0) == 0
            and not row.get('priceTags') and row.get('sellingPrice') == row.get('price'))

def collect_jumbo(stamp, terms=None, items_per_term=25):
    branch = JUMBO_BRANCH
    cookie_str = init_jumbo_session()
    products, observations, errors = {}, {}, []
    target_terms = terms or TERMS
    for term in target_terms:
        try:
            url = f"{JUMBO_SEARCH}?ft={quote(term)}&_from=0&_to={items_per_term-1}"
            req = Request(url, headers={**JUMBO_HEADERS, 'Cookie': cookie_str})
            with request_with_retry(req, timeout=15) as res:
                items_page = json.loads(res.read().decode('utf-8'))
            if not isinstance(items_page, list) or not items_page:
                continue
            
            sku_map = {}
            for p in items_page:
                for sku in p.get('items', []):
                    sku_map[str(sku['itemId'])] = (p, sku)
            
            sku_ids = list(sku_map.keys())
            batch_size = 30
            for i in range(0, len(sku_ids), batch_size):
                batch = sku_ids[i:i+batch_size]
                sim_items = [{"id": s, "quantity": 1, "seller": JUMBO_SELLER} for s in batch]
                sim_payload = {"items": sim_items, "country": "ARG"}
                req_sim = Request(JUMBO_SIM, data=json.dumps(sim_payload).encode('utf-8'), headers={**JUMBO_HEADERS, 'Content-Type': 'application/json', 'Cookie': cookie_str})
                with request_with_retry(req_sim, timeout=20) as res_sim:
                    sim_data = json.loads(res_sim.read().decode('utf-8'))
                
                for it in sim_data.get('items', []):
                    sku_id = str(it.get('id'))
                    if not jumbo_quote_is_local(it):
                        continue
                    price_raw = it.get('price')
                    if not price_raw or price_raw <= 0:
                        continue
                    list_price_raw = it.get('listPrice') or price_raw
                    prod, sku = sku_map.get(sku_id, (None, None))
                    if not prod or not sku: continue
                    try:
                        record = jumbo_record(prod, sku, price_raw / 100.0, list_price_raw / 100.0, branch, stamp)
                    except ValueError as error:
                        # Reject this offer without abandoning the rest of the search.
                        errors.append(f'{term} (SKU {sku_id}): {type(error).__name__}: {error}')
                        continue
                    if record:
                        p_obj, o_obj = record
                        products[p_obj['id']] = p_obj
                        observations[o_obj['id']] = o_obj
            time.sleep(0.2)
        except Exception as error:
            errors.append(f'{term}: {type(error).__name__}: {error}')
    
    if not observations:
        detail = '; '.join(errors[:3]) or 'respuesta vacía'
        raise ValueError(f'Jumbo: sin precios válidos ({detail.rstrip("; ")}); se conserva la última lectura')
    return list(products.values()), list(observations.values()), branch, errors


CARREFOUR_HOST = 'https://www.carrefour.com.ar'
CARREFOUR_SEARCH = f'{CARREFOUR_HOST}/api/catalog_system/pub/products/search'
CARREFOUR_SIM = f'{CARREFOUR_HOST}/api/checkout/pub/orderForms/simulation?RnbBehavior=0'
CARREFOUR_HEADERS = {
    'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36',
    'Accept': 'application/json',
    'Content-Type': 'application/json',
    'Accept-Language': 'es-AR,es;q=0.9',
}

CARREFOUR_BRANCH = {
    'id': 'carrefour_centro',
    'supermarket_id': 'carrefour',
    'name': 'Carrefour Hipermercado Neuquén Centro',
    'brand_name': 'Carrefour',
    'type': 'minorista',
    'address': 'Av. Coronel Olascoaga 350',
    'city': 'Neuquén',
    'postal_code': '8300',
    'lat': -38.95876,
    'lng': -68.05837,
    'opening_hours': 'Lun a Dom 8:00 a 22:00 hs',
    'logo_color': '#004f9f',
    'badge_bg': 'bg-blue-50',
    'badge_text': 'Carrefour Centro',
    'has_ecommerce': True,
    'ecommerce_url': CARREFOUR_HOST,
}

def carrefour_in_scope(product, name):
    norm = normalize(name)
    exclude_pattern = r'\b(espumador|cafetera|tostadora|pava electrica|licuadora|batidora|sarten|olla|cuchillo|tenedor|cuchara|colador|jarra|recipiente|hermetico|tupper|termo|mate|bombilla|balanza|taza|copa|vaso|organizador|almohada|toalla|sabana|acolchado|cortina|frazada|reloj|lampara|foco|cable|cargador|auricular|parlante|soporte|plancha|secarropas|lavarropas|heladera|microondas|freezer|anafe|cocina|horno|estufa|caloventor|ventilador|aire acondicionado|extractor|aspiradora|hidrolavadora|taladro|herramienta)\b'
    if re.search(exclude_pattern, norm):
        return False
    cats = [normalize(c) for c in product.get('categories', [])]
    for c in cats:
        if any(bad in c for bad in ('electro', 'tecno', 'bazar', 'hogar', 'ferreteria', 'jardin', 'automotor', 'juguete', 'colchone', 'libreria', 'indumentaria', 'textil')):
            return False
    return True

def parse_carrefour_record(product, sku, sim_item, branch, stamp):
    name = str(sku.get('name') or product.get('productName') or '').strip()
    if not name or not carrefour_in_scope(product, name):
        return None

    selling_price_cents = sim_item.get('sellingPrice')
    if selling_price_cents is None:
        return None
    try:
        current_price = valid_price(positive(selling_price_cents) / 100.0, name)
    except ValueError:
        return None

    regular_price_cents = sim_item.get('listPrice') or sim_item.get('price') or selling_price_cents
    try:
        regular_price = valid_price(positive(regular_price_cents) / 100.0, name)
    except ValueError:
        regular_price = current_price
    if regular_price < current_price:
        regular_price = current_price

    ean = str(sku.get('ean') or '').strip()
    ean_ok = valid_ean(ean)
    sku_id = str(sku.get('itemId') or '')
    pid = ('ean_' + ean) if ean_ok else ('carrefour_' + sku_id)

    norm = normalize(name)
    is_pack = bool(re.search(r'\b(pack|combo|kit)\b|\b\d+\s*[xu]\b', norm))
    if is_pack:
        return None
    unit, quantity, content = parse_size(norm) or ('unidad', 1, 'Unidad / presentación indicada')

    brand = str(product.get('brand') or '').strip() or 'Carrefour'
    images = sku.get('images', [])
    image_url = images[0].get('imageUrl', '') if images else ''

    prod_data = {
        'id': pid,
        'name': name.capitalize(),
        'brand': brand,
        'category': category(name),
        'image_url': image_url,
        'unit_measure': unit,
        'net_content_number': quantity,
        'net_content_str': content,
    }
    if ean_ok:
        prod_data['ean'] = ean

    source_url = str(product.get('link') or CARREFOUR_HOST)
    notes = 'Precio verificado para Neuquén Capital (CP 8300). Sucursales Neuquén Centro (Olascoaga 350) y Antártida (Antártida Arg. 3600).'
    if regular_price > current_price:
        disc_pct = round(((regular_price - current_price) / regular_price) * 100)
        notes += f' Publica {disc_pct}% de descuento sobre precio regular (${regular_price:g}).'

    obs = {
        'id': pid + '@' + branch['id'] + '@online',
        'product_id': pid,
        'supermarket_id': 'carrefour',
        'branch_id': branch['id'],
        'branch_name': branch['name'],
        'branch_address': branch['address'],
        'regular_price': regular_price,
        'current_price': current_price,
        'price_per_unit': round(current_price / quantity, 2),
        'unit_label': {'kg': '$ / kg', 'litro': '$ / L', 'unidad': '$ / u'}[unit],
        'query_date': stamp,
        'is_verified': True,
        'is_demo': False,
        'source_url': source_url,
        'source_name': 'Carrefour Argentina · tienda online Neuquén',
        'channel': 'online',
        'min_quantity': 1,
        'notes': notes,
        'source_sku': sku_id,
        'source_seller': '1',
    }
    if regular_price > current_price:
        obs['discount_percentage'] = round(((regular_price - current_price) / regular_price) * 100)
        obs['promo_label'] = 'Oferta Carrefour'

    return prod_data, obs

def collect_carrefour(stamp=None, terms=None, items_per_term=25):
    if stamp is None:
        stamp = datetime.now(timezone.utc).isoformat()
    branch = CARREFOUR_BRANCH
    target_terms = terms or TERMS + ['shampoo', 'dentifrico', 'atun', 'mayonesa', 'pure de tomate', 'mermelada', 'te', 'cacao', 'dulce de leche']
    candidates = {}
    errors = []

    for term in target_terms:
        try:
            url = f"{CARREFOUR_SEARCH}?ft={quote(term)}&_from=0&_to={items_per_term - 1}"
            req = Request(url, headers=CARREFOUR_HEADERS)
            with request_with_retry(req, timeout=12) as res:
                items_page = json.loads(res.read().decode('utf-8'))
            if not isinstance(items_page, list):
                continue
            for prod in items_page:
                for sku in prod.get('items', []):
                    sku_id = str(sku.get('itemId') or '')
                    if sku_id:
                        candidates[sku_id] = (prod, sku)
        except Exception as error:
            errors.append(f"Término '{term}': {type(error).__name__}: {error}")
        time.sleep(0.12)

    products = {}
    observations = {}
    sku_ids = list(candidates.keys())
    batch_size = 35

    for i in range(0, len(sku_ids), batch_size):
        batch = sku_ids[i:i + batch_size]
        sim_items = [{'id': s, 'quantity': 1, 'seller': '1'} for s in batch]
        sim_payload = {'items': sim_items, 'postalCode': '8300', 'country': 'ARG'}
        try:
            req_sim = Request(
                CARREFOUR_SIM,
                data=json.dumps(sim_payload).encode('utf-8'),
                headers=CARREFOUR_HEADERS
            )
            with request_with_retry(req_sim, timeout=18) as res_sim:
                sim_data = json.loads(res_sim.read().decode('utf-8'))
            for sim_it in sim_data.get('items', []):
                s_id = str(sim_it.get('id') or '')
                if s_id not in candidates:
                    continue
                if sim_it.get('availability') != 'available':
                    continue
                prod, sku = candidates[s_id]
                rec = parse_carrefour_record(prod, sku, sim_it, branch, stamp)
                if rec:
                    p, o = rec
                    products[p['id']] = p
                    observations[o['id']] = o
        except Exception as error:
            errors.append(f"Lote {i}-{i+batch_size}: {type(error).__name__}: {error}")
        time.sleep(0.15)

    if not observations:
        detail = '; '.join(errors[:3]) or 'sin cotizaciones'
        raise ValueError(f'Carrefour: sin cotizaciones válidas ({detail.rstrip("; ")}); se conserva la última lectura')

    return list(products.values()), list(observations.values()), branch, errors


def load_csv(path, now):
    products, observations = {}, []
    with open(path,newline='',encoding='utf-8-sig') as file:
        for line,row in enumerate(csv.DictReader(file),2):
            try:
                chain,ean = row['supermarket_id'].strip(),row['ean'].strip()
                if chain not in CHAINS or not valid_ean(ean): raise ValueError('Cadena o EAN/GTIN inválido')
                price,content,minimum = positive(row['price']),positive(row['net_content_number']),positive(row['min_quantity'])
                date = datetime.fromisoformat(row['observed_at'].replace('Z','+00:00'))
                if date.tzinfo is None or date>now: raise ValueError('Fecha futura o sin zona horaria')
                url = row['source_url'].strip()
                if urlparse(url).scheme!='https' or not urlparse(url).netloc: raise ValueError('Falta fuente HTTPS')
                if normalize(row['city'].strip()) not in ('neuquen','neuquen capital'): raise ValueError('Local fuera de Neuquén Capital')
                for key in ('branch_id','branch_name','branch_address','name','brand','net_content_str'):
                    if not row[key].strip(): raise ValueError('Campo vacío: '+key)
                if row['tax_included'].lower()!='true' or row['price_basis']!='unit' or not minimum.is_integer(): raise ValueError('Indicar precio unitario con impuestos y cantidad mínima entera')
                unit,channel = row['unit_measure'],row['channel']
                if unit not in ('kg','litro','unidad') or channel not in ('online','store'): raise ValueError('Unidad o canal inválido')
                pid,bid = 'ean_'+ean,chain+':'+row['branch_id']
                product = {'id':pid,'ean':ean,'name':row['name'],'brand':row['brand'],'category':row.get('category') or category(row['name']),'image_url':row.get('image_url',''),'unit_measure':unit,'net_content_number':content,'net_content_str':row['net_content_str']}
                if pid in products and products[pid]!=product: raise ValueError('Identidad de producto contradictoria')
                products[pid] = product
                observations.append({'id':pid+'@'+bid+'@'+channel,'product_id':pid,'supermarket_id':chain,'branch_id':bid,'branch_name':row['branch_name'],'branch_address':row['branch_address'],'regular_price':price,'current_price':price,'price_per_unit':round(price/content,2),'unit_label':{'kg':'$ / kg','litro':'$ / L','unidad':'$ / u'}[unit],'query_date':date.isoformat(),'is_verified':True,'is_demo':False,'source_url':url,'source_name':'Importación documentada','min_quantity':int(minimum),'channel':channel,'promo_condition':row.get('conditions') or None})
            except (KeyError,ValueError,TypeError) as error: raise ValueError(f'CSV línea {line}: {error}') from error
    if not observations: raise ValueError('CSV vacío')
    return list(products.values()),observations

def merge_observations(previous,incoming):
    result = {o['id']:o for o in previous}
    for obs in incoming:
        old = result.get(obs['id'])
        if old is None or datetime.fromisoformat(obs['query_date'])>=datetime.fromisoformat(old['query_date']): result[obs['id']] = obs
    return list(result.values())

FRESHNESS_HOURS = {'makro': 7 * 24}

def freshness_hours(chain):
    return FRESHNESS_HOURS.get(chain, 72)

def observation_is_usable(obs):
    """Mismas condiciones mínimas que priceIsUsable del frontend."""
    if not obs.get('is_verified') or obs.get('is_demo') or not obs.get('branch_id'):
        return False
    if obs.get('price_validation') == 'pending':
        return False
    price = obs.get('current_price')
    if not isinstance(price, (int, float)) or isinstance(price, bool) or price <= 0:
        return False
    return str(obs.get('source_url') or '').startswith('https://')

def report_sync_outcome(new_prices, sources, stamp, observations=None):
    """Clasifica la corrida contra lo que la app puede mostrar realmente.

    Devuelve 0 solo si todas las fuentes intentadas quedaron completas y con
    precios vigentes. 1 = error (nada recolectado, fuente caída o cadena sin
    precios vigentes). 2 = parcial (se recolectaron precios pero alguna fuente
    informó problemas). Un `partial` deja de ser un éxito silencioso.
    """
    attempted = {chain: value for chain, value in sources.items()
                 if value.get('last_attempt') == stamp}
    failed = {chain for chain, value in attempted.items() if value.get('status') == 'error'}
    incomplete = {chain for chain, value in attempted.items() if value.get('status') == 'partial'}
    stale = set()
    fresh_counts = {}
    if observations is not None:
        now = datetime.fromisoformat(stamp)
        for chain in attempted:
            limit = freshness_hours(chain) * 3600
            count = 0
            for obs in observations:
                if obs.get('supermarket_id') != chain:
                    continue
                if not observation_is_usable(obs):
                    continue
                try:
                    observed = datetime.fromisoformat(obs['query_date'])
                except (KeyError, TypeError, ValueError):
                    continue
                if 0 <= (now - observed).total_seconds() <= limit:
                    count += 1
            fresh_counts[chain] = count
            if count == 0:
                stale.add(chain)
    degraded = failed | incomplete | stale
    if not new_prices or failed or stale:
        status = 'error'
    elif incomplete:
        status = 'partial'
    else:
        status = 'ok'
    lines = ['## Sincronización de precios', '',
             f'Estado: **{status}**. Precios nuevos verificados: **{new_prices}**.', '']
    for chain, value in attempted.items():
        message = ' '.join(str(value.get('message', '')).splitlines())
        extra = ''
        if chain in stale:
            extra = ' Sin precios vigentes en el catálogo: la app no mostrará esta cadena.'
        elif chain in fresh_counts:
            extra = f' Precios vigentes en el catálogo: {fresh_counts[chain]}.'
        lines.append(f"- {chain}: {value.get('status')} — {message}{extra}")
        if chain in degraded and os.environ.get('GITHUB_ACTIONS') == 'true':
            # Escape workflow command data, including line breaks and percent signs.
            level = 'error' if status == 'error' else 'warning'
            detail = (chain + ': ' + message + extra).replace('%', '%25').replace('\r', '%0D').replace('\n', '%0A')
            print(f'::{level}::' + detail)
    lines += ['', 'Las fuentes sin lectura nueva conservan sus precios y fechas originales.']
    summary = os.environ.get('GITHUB_STEP_SUMMARY')
    if summary:
        with open(summary, 'a', encoding='utf8') as output:
            output.write('\n'.join(lines) + '\n')
    print(json.dumps({'sync_status': status, 'new_prices': new_prices,
                      'degraded_sources': sorted(degraded), 'stale_sources': sorted(stale),
                      'fresh_prices': fresh_counts}, ensure_ascii=False))
    return {'ok': 0, 'partial': 2, 'error': 1}[status]


def reconcile_products(products, existing, warnings):
    """Fusiona metadatos por EAN sin descartar el precio cuando falta la presentación.

    Solo se rechaza cuando ambas partes declaran presentaciones conocidas y distintas.
    Si una no declaró tamaño (unidad/1), se conserva la presentación comprobada.
    Los descartes por identidad se registran como avisos, no como fallos de recolección.
    """
    accepted = []
    for product in products:
        old = existing.get(product['id'])
        if old and old.get('ean') and product.get('ean') == old.get('ean'):
            same = all(old.get(k) == product.get(k) for k in ('unit_measure', 'net_content_number'))
            if same:
                product = old
            elif presentation_known(old) and presentation_known(product):
                warnings.append('Presentación contradictoria para ' + product['id'])
                continue
            elif presentation_known(old):
                # La presentación ya comprobada manda; el precio nuevo sigue siendo válido.
                product = old
            # Si la anterior no declaraba presentación, se adopta la nueva.
        accepted.append(product)
    return accepted


def keep_current(snapshot, now):
    """Una cotización por oferta, sin arrastrar precios vencidos ni productos huérfanos."""
    active = []
    for obs in snapshot['observations']:
        if not observation_is_usable(obs):
            continue
        chain = obs['supermarket_id']
        age = now - datetime.fromisoformat(obs['query_date'])
        if not timedelta() <= age <= timedelta(hours=freshness_hours(chain)):
            continue
        if chain == 'coto' and obs['current_price'] < obs['regular_price']:
            continue
        if chain == 'yaguar' and obs.get('price_validation') != 'local_unit_price':
            continue
        active.append(obs)
    valid_ids = {obs['product_id'] for obs in active}
    snapshot['observations'] = active
    snapshot['products'] = [p for p in snapshot['products'] if p['id'] in valid_ids]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--current-only', action='store_true',
                        help='Conservar solo las ofertas vigentes sin generar histórico')
    parser.add_argument('--csv',type=Path)
    parser.add_argument('--max-pages',type=int,default=3)
    parser.add_argument('--source', choices=['all','cooperativa_obrera','changomas','makro','vital','yaguar','la_anonima','coto','jumbo','carrefour'], default='all')
    parser.add_argument('--coope-terms', nargs='+', help='Consultas específicas de Coope')
    parser.add_argument('--mas-terms', nargs='+', help='Consultas acotadas para ampliar ChangoMás')
    parser.add_argument('--anonima-terms', nargs='+', help='Consultas específicas de La Anónima')
    parser.add_argument('--jumbo-terms', nargs='+', help='Consultas específicas de Jumbo')
    parser.add_argument('--carrefour-terms', nargs='+', help='Consultas específicas de Carrefour')
    args = parser.parse_args()
    now = datetime.now(timezone.utc); stamp = now.isoformat()
    snapshot = read_json(SNAPSHOT,{'products':[],'observations':[],'branches':[],'sources':{}})
    products,incoming,branches = [],[],snapshot.get('branches',[])
    if args.csv:
        products,incoming = load_csv(args.csv,now)
        existing = {p['id']: p for p in snapshot['products']}
        for product in products:
            old = existing.get(product['id'])
            if old and any(old.get(key) != product.get(key) for key in ('ean','name','brand','unit_measure','net_content_number')):
                raise ValueError('El CSV contradice la identidad ya importada: '+product['id'])
        for chain in {o['supermarket_id'] for o in incoming}: snapshot['sources'][chain] = {'status':'ok','last_attempt':stamp,'message':'Importación documentada; revisar fecha y condiciones.'}
    else:
        for chain,collector in [('cooperativa_obrera',lambda:collect_coope(stamp,args.max_pages,args.coope_terms)),('changomas',lambda:collect_mas(stamp,args.mas_terms)),('makro',lambda:collect_makro(stamp)),('vital',lambda:collect_vital(stamp)),('yaguar',lambda:collect_yaguar(stamp,TERMS,allow_sepa_fallback=True)),('la_anonima',lambda:collect_la_anonima(stamp,args.anonima_terms)),('coto',lambda:collect_coto(stamp,TERMS)),('jumbo',lambda:collect_jumbo(stamp,args.jumbo_terms)),('carrefour',lambda:collect_carrefour(stamp,args.carrefour_terms))]:
            if args.source not in ('all',chain): continue
            try:
                ps,obs,branch,errors=collector()
                existing={p['id']:p for p in snapshot['products']+products}
                warnings=[]
                accepted=reconcile_products(ps, existing, warnings)
                allowed={p['id'] for p in accepted}
                obs=[o for o in obs if o['product_id'] in allowed]
                if not obs: raise ValueError('No quedaron precios con identidad comprobada')
                products.extend(accepted);incoming.extend(obs)
                if branch:
                    branches = [branch if b['id'] == branch['id'] else b for b in branches] if any(b['id'] == branch['id'] for b in branches) else branches + [branch]
                snapshot['sources'][chain]={'status':'partial' if errors else 'ok','last_attempt':stamp,'last_success':stamp,'message':f'{len(obs)} precios consultados en {branch["name"] if branch else chain}.','errors':errors,'warnings':warnings}
            except Exception as error:
                snapshot['sources'][chain]={'status':'error','last_attempt':stamp,'last_success':snapshot.get('sources',{}).get(chain,{}).get('last_success'),'message':str(error)}
    for chain in CHAINS: snapshot['sources'].setdefault(chain,{'status':'pending','message':'Sin precios locales verificados. Pendiente conectar fuente o importar lista documentada.'})
    product_map = {p['id']:p for p in snapshot['products']}; product_map.update({p['id']:p for p in products})
    # Unify the per-unit price with the presentation finally adopted for the EAN.
    labels = {'kg':'$ / kg','litro':'$ / L','unidad':'$ / u'}
    for obs in incoming:
        product = product_map.get(obs.get('product_id'))
        if not product: continue
        try: quantity = float(product.get('net_content_number') or 1)
        except (TypeError, ValueError): continue
        if quantity <= 0: continue
        obs['price_per_unit'] = round(obs['current_price']/quantity, 2)
        obs['unit_label'] = labels.get(product.get('unit_measure'), '$ / u')
    merged = merge_observations(snapshot['observations'],incoming)
    snapshot.update(products=list(product_map.values()),observations=merged,branches=branches,last_attempt=stamp)
    if args.current_only:
        keep_current(snapshot, datetime.now(timezone.utc))
        history = []
        merged = snapshot['observations']
        if not incoming or not merged:
            raise SystemExit('Sin precios nuevos válidos para publicar.')
    else:
        history = read_json(HISTORY,[])
        keys = {(o['id'],o['query_date'],o['current_price']) for o in history}
        for obs in incoming:
            key = (obs['id'],obs['query_date'],obs['current_price'])
            if key not in keys: history.append(obs); keys.add(key)
        atomic_json(HISTORY,history)
    atomic_json(SNAPSHOT,snapshot)
    print(json.dumps({'products':len(snapshot['products']),'new_prices':len(incoming),'history':len(history),'sources':snapshot['sources']},ensure_ascii=False))
    code = report_sync_outcome(len(incoming), snapshot['sources'], stamp, merged)
    if code:
        # El flujo de solo vigentes puede publicar fuentes sanas ante fallos parciales.
        raise SystemExit(2 if args.current_only else code)

if __name__=='__main__': main()
