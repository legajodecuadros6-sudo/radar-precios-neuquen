"""Pruebas unitarias para el colector SEPA Mayorista (Polars/Rust) y el respaldo híbrido."""
import importlib.util
import io
import json
from pathlib import Path
from unittest import TestCase, mock
from urllib.error import HTTPError
import zipfile

ROOT = Path(__file__).resolve().parents[1]

spec_sync = importlib.util.spec_from_file_location('sync_sepa_test', ROOT / 'scripts/scrapers/sync_verified_prices.py')
sync = importlib.util.module_from_spec(spec_sync)
spec_sync.loader.exec_module(sync)
sepa = sync.sepa_mayorista


def make_sepa_outer_zip(
    *,
    comercio_id='61',
    comercio_line='61|1|30589621499|HIPERMAYORISTA MAKRO S.A|HIPERMAYORISTA MAKRO|www.makro.com.ar|2026-12-03T05:30:43-03:00|0',
    sucursal_lines=(
        '61|1|17|neuquen|mayorista|teodoro planas|4141|-38.958933||(esq. el cholar)|neuquen|8300|neuquen|AR-Q|08:00 a 21:30',
        '61|1|4|olivos|mayorista|uzal|3500|-34.5||olivos|1636|buenos aires|AR-B|08:00 a 21:00',
    ),
    producto_rows=(
        '61|1|17|7790272001029|1|17790272001029|ACEITE DE GIRASOL NATURA 1.5 LT|NATURA|4250.00|3512.40|1|4250.00|3512.40||||||',
        '61|1|4|7790272001029|1|17790272001029|ACEITE DE GIRASOL NATURA 1.5 LT|NATURA|3900.00|3223.14|1|3900.00|3223.14||||||',
        '61|1|17|0000000003136|0|00000000000000|QUE.SARDO SANTA ROSA TROZ.X KG|SANTA ROSA|50384.15|41639.79|1|50384.15|41639.79||||||',
        '61|1|17|0000000099999|0|00000000000000|LAM.LEDVANCE LED DICROICA 5W|LEDVANCE|2098.96|1734.68|1|2098.96|1734.68||||||',
    ),
):
    inner_buf = io.BytesIO()
    with zipfile.ZipFile(inner_buf, 'w', zipfile.ZIP_DEFLATED) as iz:
        iz.writestr('comercio.csv', 'id_comercio|id_bandera|cuit|razon|bandera|web|ultima_actualizacion|v\n' + comercio_line + '\n')
        iz.writestr('sucursales.csv', 'id_comercio|id_bandera|id_sucursal|loc|tipo|calle|num|lat|lng|obs|ciudad|cp|prov|iso|h\n' + '\n'.join(sucursal_lines) + '\n')
        hdr = (
            '\ufeffid_comercio|id_bandera|id_sucursal|id_producto|productos_ean|id_dun_14|productos_descripcion|'
            'productos_marca|precio_unitario_bulto_por_unidad_venta_con_iva|precio_unitario_bulto_por_unidad_venta_sin_iva|'
            'unidad_venta|precio_bulto_con_iva|precio_bulto_sin_iva|'
            'productos_precio_unitario_con_iva_promo1|productos_precio_unitario_sin_iva_promo1|productos_leyenda_promo1|'
            'productos_precio_unitario_con_iva_promo2|productos_precio_unitario_sin_iva_promo2|productos_leyenda_promo2\n'
        )
        iz.writestr('productos.csv', hdr + '\n'.join(producto_rows) + '\n')
    outer_buf = io.BytesIO()
    with zipfile.ZipFile(outer_buf, 'w', zipfile.ZIP_DEFLATED) as oz:
        oz.writestr(f'2026-12-03/sepa_1_comercio-sepa-{comercio_id}_2026-12-03_09-05-11.zip', inner_buf.getvalue())
    return outer_buf.getvalue()


class SepaMayoristaTests(TestCase):
    def setUp(self):
        sepa._OUTER_ZIP_CACHE.clear()

    def test_makro_sepa_filters_neuquen_branch_ean_and_excludes_bazaar_and_weighed(self):
        zbytes = make_sepa_outer_zip()
        products, obs, branch, errors = sepa.collect_makro_sepa(
            '2026-12-03T20:00:00+00:00',
            lambda url, timeout=30: b'',
            sync._sepa_helpers(),
            outer_zip_bytes=zbytes,
        )
        self.assertIsNone(branch)
        self.assertEqual(errors, [])
        self.assertEqual(len(products), 1)
        self.assertEqual(products[0]['id'], 'ean_7790272001029')
        self.assertEqual(products[0]['ean'], '7790272001029')
        self.assertEqual(products[0]['unit_measure'], 'litro')
        self.assertEqual(products[0]['net_content_number'], 1.5)
        self.assertEqual(obs[0]['current_price'], 4250.0)
        self.assertEqual(obs[0]['query_date'], '2026-12-03T05:30:43-03:00')
        self.assertEqual(obs[0]['branch_id'], 'makro_neuquen')
        self.assertEqual(obs[0]['min_quantity'], 1)

    def test_yaguar_sepa_handles_bulk_bundles_direct_discounts_and_multibuy_notes(self):
        zbytes = make_sepa_outer_zip(
            comercio_id='64',
            comercio_line='64|1|30629642672|YAGUAR SA|MAYORISTA YAGUAR|www.yaguar.com.ar|2026-12-03T01:00:00-03:00|1',
            sucursal_lines=('64|1|8|Neuquen|Mayorista|Ruta 22 y Alumine|0|-38.959068|-68.037130|neuquen|8300',),
            producto_rows=(
                # Bulto x6 ('Llevando 6 unidades...')
                '64|1|8|0000000007410|0|7791813421368|GAS.PASO DE LOS TOROS TONICA 1,5LT|PASO DE LOS TOROS|2676.32|2211.84|6|16057.92|13271.04||||||',
                # Descuento directo 30% en 1 unidad
                '64|1|8|7790895000997|1|17790895000997|GASEOSA COCA COLA 2.25 LT|COCA COLA|6000.00|4958.68|1|6000.00|4958.68|4200.00|3471.07|Descuento 30,00 o/o|||',
                # Promo por cantidad ('LLeva 4 Paga 3'): conserva unitario y detalla condición en notes (Regla D4)
                '64|1|8|0000000008888|0|00000000000000|YERBA PLAYADITO 1 KG|PLAYADITO|4800.00|3966.94|1|4800.00|3966.94|3600.00|2975.21|LLeva 4 Paga 3|||',
            ),
        )
        products, obs, branch, _ = sepa.collect_yaguar_sepa(
            '2026-12-03T20:00:00+00:00',
            lambda url, timeout=30: b'',
            sync._sepa_helpers(),
            outer_zip_bytes=zbytes,
        )
        self.assertEqual(branch['id'], 'yaguar_neuquen')
        by_pid = {o['product_id']: o for o in obs}

        # 1. Bulto de 6: bulto_qty=6 -> no adopta DUN de caja como EAN unitario, usa yaguar_7410 y min_quantity=6
        bulk = by_pid['yaguar_7410']
        self.assertEqual(bulk['min_quantity'], 6)
        self.assertEqual(bulk['quantity_multiple'], 6)
        self.assertEqual(bulk['current_price'], 2676.32)
        self.assertIn('Llevando 6 unidades', bulk['notes'])
        self.assertEqual(bulk['price_validation'], 'local_unit_price')

        # 2. Descuento directo 30%
        direct = by_pid['ean_7790895000997']
        self.assertEqual(direct['regular_price'], 6000.0)
        self.assertEqual(direct['current_price'], 4200.0)
        self.assertEqual(direct['discount_percentage'], 30)
        self.assertEqual(direct['promo_label'], 'Oferta Yaguar')

        # 3. Promo 'LLeva 4 Paga 3': current_price sigue en 4800 (1 u) y la condición figura en notes
        multi = by_pid['yaguar_8888']
        self.assertEqual(multi['current_price'], 4800.0)
        self.assertNotIn('discount_percentage', multi)
        self.assertIn('LLeva 4 Paga 3', multi['notes'])

    def test_rejects_expired_sepa_package(self):
        zbytes = make_sepa_outer_zip(
            comercio_line='61|1|30589621499|HIPERMAYORISTA MAKRO S.A|HIPERMAYORISTA MAKRO|www.makro.com.ar|2026-11-15T05:30:43-03:00|0'
        )
        with self.assertRaisesRegex(ValueError, 'vencida'):
            sepa.collect_makro_sepa('2026-12-03T20:00:00+00:00', lambda u, timeout=30: b'', sync._sepa_helpers(), outer_zip_bytes=zbytes)

    def test_yaguar_automatically_falls_back_to_sepa_on_cloudflare_403(self):
        zbytes = make_sepa_outer_zip(
            comercio_id='64',
            comercio_line='64|1|30629642672|YAGUAR SA|MAYORISTA YAGUAR|www.yaguar.com.ar|2026-12-03T01:00:00-03:00|1',
            sucursal_lines=('64|1|8|Neuquen|Mayorista|Ruta 22 y Alumine|0|-38.959068|-68.037130|neuquen|8300',),
            producto_rows=('64|1|8|7790895000997|1|17790895000997|GASEOSA COCA COLA 2.25 LT|COCA COLA|6000.00|4958.68|1|6000.00|4958.68||||||',),
        )
        ckan_payload = json.dumps({'result': {'resources': [{'url': 'https://datos.gob.example/sepa_jueves.zip', 'last_modified': '2026-12-03'}]}}).encode()
        err_403 = HTTPError('https://yaguar.com.ar/neuquen/wp-json/', 403, 'Forbidden', {}, None)
        with mock.patch.object(sync, 'yagu_json', side_effect=err_403), \
             mock.patch.object(sync, '_fetch_sepa_bytes', side_effect=[ckan_payload, zbytes]):
            products, obs, branch, errors = sync.collect_yaguar('2026-12-03T20:00:00+00:00', terms=['coca'], allow_sepa_fallback=True)
        self.assertEqual(len(products), 1)
        self.assertEqual(obs[0]['product_id'], 'ean_7790895000997')
        self.assertEqual(branch['id'], 'yaguar_neuquen')
        self.assertEqual(errors, [])

    def test_polars_and_csv_fallback_produce_identical_rows(self):
        csv_bytes = (
            b'id_comercio|id_sucursal|id_producto\n'
            b'61|17|100\n'
            b'61|4|200\n'
        )
        rows_default = sepa.filter_branch_rows_polars(csv_bytes, '17')
        with mock.patch.object(sepa, 'pl', None):
            rows_fallback = sepa.filter_branch_rows_polars(csv_bytes, '17')
        self.assertEqual(rows_default, rows_fallback)
        self.assertEqual(len(rows_default), 1)
        self.assertEqual(rows_default[0]['id_producto'], '100')
