import contextlib
import importlib.util
import io
import os
from datetime import datetime, timezone
from pathlib import Path
import tempfile
import unittest
from unittest import mock
from urllib.error import HTTPError, URLError

spec = importlib.util.spec_from_file_location('sync_outcome', Path(__file__).resolve().parents[1] / 'scripts/scrapers/sync_verified_prices.py')
sync = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sync)


class SyncOutcomeTests(unittest.TestCase):
    def test_failed_sources_preserve_data_but_mark_run_failed(self):
        now = datetime.now(timezone.utc).isoformat()
        old = {'id': 'old@makro', 'product_id': 'old', 'supermarket_id': 'makro', 'query_date': '2026-11-01T00:00:00+00:00', 'current_price': 100}
        new = {'id': 'new@coope', 'product_id': 'new', 'supermarket_id': 'cooperativa_obrera', 'query_date': now, 'current_price': 200}
        with tempfile.TemporaryDirectory() as directory, contextlib.ExitStack() as stack:
            snap, history, summary = [Path(directory) / name for name in ('snapshot.json', 'history.json', 'summary.md')]
            sync.atomic_json(snap, {'products': [{'id': 'old'}], 'observations': [old], 'branches': [], 'sources': {}})
            sync.atomic_json(history, [old])
            stack.enter_context(mock.patch.object(sync, 'SNAPSHOT', snap))
            stack.enter_context(mock.patch.object(sync, 'HISTORY', history))
            stack.enter_context(mock.patch.dict(os.environ, {'GITHUB_STEP_SUMMARY': str(summary), 'GITHUB_ACTIONS': 'true'}))
            stack.enter_context(mock.patch('sys.argv', ['sync']))
            for name in ('coope', 'mas', 'makro', 'vital', 'yaguar', 'la_anonima', 'coto', 'jumbo', 'carrefour'):
                kwargs = {'return_value': ([{'id': 'new'}], [new], None, [])} if name == 'coope' else {'side_effect': ValueError('Fuente no disponible')}
                stack.enter_context(mock.patch.object(sync, 'collect_' + name, **kwargs))
            with contextlib.redirect_stdout(io.StringIO()) as output:
                with self.assertRaises(SystemExit) as raised:
                    sync.main()
            self.assertEqual(raised.exception.code, 1)
            self.assertEqual(sync.read_json(history, []), [old, new])
            self.assertEqual(sync.read_json(snap, {})['observations'], [old, new])
            self.assertEqual(sync.read_json(snap, {})['sources']['makro']['status'], 'error')
            self.assertIn('**error**', summary.read_text())
            self.assertIn('makro: error', summary.read_text())
            self.assertIn('::error::makro:', output.getvalue())

    def test_no_new_prices_remains_failure(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertEqual(sync.report_sync_outcome(0, {}, 'now'), 1)

    def test_old_errors_do_not_degrade_current_success(self):
        sources = {'makro': {'status': 'error', 'last_attempt': 'yesterday'}, 'coto': {'status': 'ok', 'last_attempt': 'now'}}
        with mock.patch.dict(os.environ, {}, clear=True), contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertEqual(sync.report_sync_outcome(3, sources, 'now'), 0)
        self.assertIn('"sync_status": "ok"', output.getvalue())

    def test_partial_source_is_not_reported_as_success(self):
        with mock.patch.dict(os.environ, {}, clear=True), contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertEqual(sync.report_sync_outcome(3, {'coto': {'status': 'partial', 'last_attempt': 'now'}}, 'now'), 2)
        self.assertIn('"sync_status": "partial"', output.getvalue())

    def test_failed_source_marks_error_even_with_new_prices(self):
        with mock.patch.dict(os.environ, {}, clear=True), contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertEqual(sync.report_sync_outcome(3, {'yaguar': {'status': 'error', 'last_attempt': 'now'}}, 'now'), 1)
        self.assertIn('"sync_status": "error"', output.getvalue())

    def test_chain_without_fresh_prices_marks_error(self):
        stamp = datetime.now(timezone.utc).isoformat()
        observations = [{'id': 'p@coto', 'product_id': 'p', 'supermarket_id': 'coto', 'query_date': '2026-01-01T00:00:00+00:00', 'current_price': 10}]
        with mock.patch.dict(os.environ, {}, clear=True), contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertEqual(sync.report_sync_outcome(3, {'coto': {'status': 'ok', 'last_attempt': stamp}}, stamp, observations), 1)
        self.assertIn('"stale_sources": ["coto"]', output.getvalue())


class PresentationReconciliationTests(unittest.TestCase):
    def test_presentation_warnings_do_not_mark_source_partial(self):
        now = datetime.now(timezone.utc).isoformat()
        existing = {'id': 'ean_1', 'ean': '1', 'unit_measure': 'litro', 'net_content_number': 2.25}
        contradictory = {'id': 'ean_1', 'ean': '1', 'unit_measure': 'litro', 'net_content_number': 1.5}
        valid = {'id': 'ean_2', 'ean': '2', 'unit_measure': 'litro', 'net_content_number': 1.0}
        observation = {'id': 'ean_2@coto_185@online', 'product_id': 'ean_2', 'supermarket_id': 'coto',
                       'branch_id': 'coto_185', 'query_date': now, 'current_price': 100,
                       'is_verified': True, 'is_demo': False, 'source_url': 'https://www.cotodigital.com.ar/x'}
        with tempfile.TemporaryDirectory() as directory, contextlib.ExitStack() as stack:
            snap = Path(directory) / 'snapshot.json'
            sync.atomic_json(snap, {'products': [existing], 'observations': [], 'branches': [], 'sources': {}})
            stack.enter_context(mock.patch.object(sync, 'SNAPSHOT', snap))
            stack.enter_context(mock.patch.object(sync, 'HISTORY', Path(directory) / 'history.json'))
            stack.enter_context(mock.patch.dict(os.environ, {}, clear=True))
            stack.enter_context(mock.patch('sys.argv', ['sync', '--source', 'coto']))
            stack.enter_context(mock.patch.object(sync, 'collect_coto', return_value=([contradictory, valid], [observation], None, [])))
            with contextlib.redirect_stdout(io.StringIO()):
                sync.main()
            sources = sync.read_json(snap, {})['sources']
            self.assertEqual(sources['coto']['status'], 'ok')
            self.assertEqual(sources['coto']['warnings'], ['Presentación contradictoria para ean_1'])
            self.assertEqual([o['product_id'] for o in sync.read_json(snap, {})['observations']], ['ean_2'])

    def test_local_size_abbreviations_are_parsed(self):
        self.assertEqual(sync.parse_size('arroz parboil vanguardia paq 1 kgm'), ('kg', 1.0, '1 kgm'))
        self.assertEqual(sync.parse_size('postre exquisita 80 grm'), ('kg', 0.08, '80 grm'))
        self.assertEqual(sync.parse_size('gaseosa 2,25 lts'), ('litro', 2.25, '2,25 lts'))
        self.assertEqual(sync.parse_size('agua 500 ml'), ('litro', 0.5, '500 ml'))
        self.assertIsNone(sync.parse_size('pan lactal'))

    def test_missing_size_is_not_a_contradiction(self):
        known = {'id': 'ean_1', 'ean': '1', 'unit_measure': 'litro', 'net_content_number': 2.25}
        unknown = {'id': 'ean_1', 'ean': '1', 'unit_measure': 'unidad', 'net_content_number': 1}
        errors = []
        self.assertEqual(sync.reconcile_products([unknown], {'ean_1': known}, errors), [known])
        self.assertEqual(errors, [])
        errors = []
        self.assertEqual(sync.reconcile_products([known], {'ean_1': unknown}, errors), [known])
        self.assertEqual(errors, [])

    def test_two_known_and_different_presentations_are_rejected(self):
        first = {'id': 'ean_1', 'ean': '1', 'unit_measure': 'litro', 'net_content_number': 2.25}
        second = {'id': 'ean_1', 'ean': '1', 'unit_measure': 'litro', 'net_content_number': 1.5}
        errors = []
        self.assertEqual(sync.reconcile_products([second], {'ean_1': first}, errors), [])
        self.assertEqual(errors, ['Presentación contradictoria para ean_1'])


class NetworkRetryAndValidationTests(unittest.TestCase):
    def test_valid_price_accepts_plausible_amounts(self):
        self.assertEqual(sync.valid_price(0.5, 'azúcar'), 0.5)
        self.assertEqual(sync.valid_price(1549.99, 'leche'), 1549.99)
        self.assertEqual(sync.valid_price(5_000_000.0, 'electro'), 5_000_000.0)
        self.assertEqual(sync.valid_price('1250', 'fideos'), 1250.0)

    def test_valid_price_rejects_anomalies(self):
        with self.assertRaises(ValueError):
            sync.valid_price(0.49, 'micro-centavos')
        with self.assertRaises(ValueError):
            sync.valid_price(0.0, 'gratis')
        with self.assertRaises(ValueError):
            sync.valid_price(-150.0, 'negativo')
        with self.assertRaises(ValueError):
            sync.valid_price(5_000_001.0, 'desborde')
        with self.assertRaises(ValueError):
            sync.valid_price('invalido', 'texto')

    def test_request_with_retry_succeeds_on_first_try(self):
        dummy_res = mock.MagicMock()
        with mock.patch.object(sync, 'urlopen', return_value=dummy_res) as mock_url:
            res = sync.request_with_retry('https://example.com/api', timeout=10)
            self.assertEqual(res, dummy_res)
            self.assertEqual(mock_url.call_count, 1)

    def test_request_with_retry_recovers_from_transient_error(self):
        dummy_res = mock.MagicMock()
        err_502 = HTTPError('https://example.com/api', 502, 'Bad Gateway', {}, None)
        with mock.patch.object(sync, 'urlopen', side_effect=[err_502, dummy_res]) as mock_url, \
             mock.patch('time.sleep') as mock_sleep:
            res = sync.request_with_retry('https://example.com/api', timeout=10, max_retries=2, backoff_factor=0.01)
            self.assertEqual(res, dummy_res)
            self.assertEqual(mock_url.call_count, 2)
            self.assertEqual(mock_sleep.call_count, 1)

    def test_request_with_retry_does_not_retry_non_retryable_status(self):
        err_404 = HTTPError('https://example.com/api', 404, 'Not Found', {}, None)
        with mock.patch.object(sync, 'urlopen', side_effect=err_404) as mock_url, \
             mock.patch('time.sleep') as mock_sleep:
            with self.assertRaises(HTTPError) as ctx:
                sync.request_with_retry('https://example.com/api', timeout=10, max_retries=2)
            self.assertEqual(ctx.exception.code, 404)
            self.assertEqual(mock_url.call_count, 1)
            self.assertEqual(mock_sleep.call_count, 0)

    def test_request_with_retry_exhausts_retries(self):
        err_503 = HTTPError('https://example.com/api', 503, 'Service Unavailable', {}, None)
        with mock.patch.object(sync, 'urlopen', side_effect=err_503) as mock_url, \
             mock.patch('time.sleep') as mock_sleep:
            with self.assertRaises(HTTPError):
                sync.request_with_retry('https://example.com/api', timeout=10, max_retries=3, backoff_factor=0.001)
            self.assertEqual(mock_url.call_count, 3)
            self.assertEqual(mock_sleep.call_count, 2)



class CurrentPricesTests(unittest.TestCase):
    def test_only_current_quotes_and_referenced_products_are_kept(self):
        now = datetime.now(timezone.utc)
        old = (now - sync.timedelta(days=4)).isoformat()
        price = dict(current_price=10, is_verified=True, branch_id='nqn',
                     source_url='https://example.org/precio', query_date=old)
        data = {'products': [{'id': 'a'}, {'id': 'b'}],
                'observations': [dict(price, supermarket_id='makro', product_id='a'),
                                 dict(price, supermarket_id='jumbo', product_id='b')]}
        sync.keep_current(data, now)
        self.assertEqual(data['products'], [{'id': 'a'}])
        self.assertEqual(len(data['observations']), 1)
        self.assertEqual(data['observations'][0]['query_date'], old)
