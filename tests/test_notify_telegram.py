import contextlib
import importlib.util
import io
import json
import os
from datetime import datetime, timezone, timedelta
from pathlib import Path
import tempfile
import unittest
from unittest import mock
from urllib.error import HTTPError, URLError

spec = importlib.util.spec_from_file_location('notify_telegram', Path(__file__).resolve().parents[1] / 'scripts/notify_telegram.py')
notify = importlib.util.module_from_spec(spec)
spec.loader.exec_module(notify)


class NotifyTelegramTests(unittest.TestCase):
    def test_format_date_arg(self):
        self.assertEqual(notify.format_date_arg(''), 'Sin fecha')
        self.assertEqual(notify.format_date_arg(None), 'Sin fecha')
        # 2026-11-28 15:00:00 UTC = 12:00:00 ART (UTC-3)
        res = notify.format_date_arg('2026-11-28T15:00:00+00:00')
        self.assertIn('28/11/2026 12:00:00 hs (ART)', res)

    def test_observation_is_usable(self):
        valid = {
            'is_verified': True,
            'is_demo': False,
            'branch_id': 'coope_1',
            'current_price': 150.0,
            'source_url': 'https://example.com'
        }
        self.assertTrue(notify.observation_is_usable(valid))
        self.assertFalse(notify.observation_is_usable({**valid, 'is_verified': False}))
        self.assertFalse(notify.observation_is_usable({**valid, 'is_demo': True}))
        self.assertFalse(notify.observation_is_usable({**valid, 'branch_id': ''}))
        self.assertFalse(notify.observation_is_usable({**valid, 'price_validation': 'pending'}))
        self.assertFalse(notify.observation_is_usable({**valid, 'current_price': 0}))
        self.assertFalse(notify.observation_is_usable({**valid, 'current_price': -10}))
        self.assertFalse(notify.observation_is_usable({**valid, 'current_price': True}))
        self.assertFalse(notify.observation_is_usable({**valid, 'source_url': 'http://insecure.com'}))

    def test_build_report_missing_catalog(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            orig_cwd = os.getcwd()
            try:
                os.chdir(tmpdir)
                with mock.patch.dict(os.environ, {'WORKFLOW_STATUS': ''}):
                    rep = notify.build_report()
                    self.assertIn('No se encontró el archivo del catálogo', rep)

                with mock.patch.dict(os.environ, {'WORKFLOW_STATUS': 'failure', 'GITHUB_RUN_URL': 'https://github.com/runs/1'}):
                    rep = notify.build_report()
                    self.assertIn('Alerta de Supervisor', rep)
                    self.assertIn('FAILURE', rep)
                    self.assertIn('https://github.com/runs/1', rep)
            finally:
                os.chdir(orig_cwd)

    def test_build_report_classification(self):
        now = datetime.now(timezone.utc).isoformat()
        sample_catalog = {
            'last_attempt': now,
            'products': [{'id': '1'}],
            'observations': [
                {
                    'id': 'obs_1',
                    'supermarket_id': 'cooperativa_obrera',
                    'branch_id': 'coope_1',
                    'is_verified': True,
                    'is_demo': False,
                    'current_price': 100,
                    'source_url': 'https://coope.com',
                    'query_date': now
                }
            ],
            'sources': {
                'cooperativa_obrera': {'status': 'ok', 'message': '10 precios consultados'},
                'coto': {'status': 'partial', 'message': '50 precios consultados', 'errors': ['recorte']},
                'la_anonima': {'status': 'error', 'message': 'HTTP 403 Forbidden'}
            }
        }
        with tempfile.TemporaryDirectory() as tmpdir:
            orig_cwd = os.getcwd()
            try:
                os.chdir(tmpdir)
                os.makedirs('src/data', exist_ok=True)
                with open('src/data/live-prices.json', 'w', encoding='utf-8') as f:
                    json.dump(sample_catalog, f)

                rep = notify.build_report()
                self.assertIn('Atención:', rep)
                self.assertIn('Coope Obrera:* ✅ OK', rep)
                self.assertIn('Coto:* 🟡 Parcial', rep)
                self.assertIn('La Anónima:* 🔴 Error', rep)
                # Coto y La Anónima no tienen observaciones en sample_catalog, por ende no tienen precios vigentes:
                self.assertIn('sin precios vigentes', rep)
            finally:
                os.chdir(orig_cwd)

    def test_send_telegram_success_and_retry(self):
        mock_response = mock.MagicMock()
        mock_response.__enter__.return_value = mock_response
        mock_response.read.return_value = json.dumps({'ok': True}).encode('utf-8')

        with mock.patch('urllib.request.urlopen', return_value=mock_response) as mock_url:
            ok = notify.send_telegram('fake_token', 'fake_chat', 'Hola')
            self.assertTrue(ok)
            self.assertEqual(mock_url.call_count, 1)

        err_429 = HTTPError('https://api.telegram.org', 429, 'Too Many Requests', {}, None)
        with mock.patch('urllib.request.urlopen', side_effect=[err_429, mock_response]) as mock_url, \
             mock.patch('time.sleep') as mock_sleep:
            ok = notify.send_telegram('fake_token', 'fake_chat', 'Hola', max_retries=2, backoff_factor=0.01)
            self.assertTrue(ok)
            self.assertEqual(mock_url.call_count, 2)
            self.assertEqual(mock_sleep.call_count, 1)


if __name__ == '__main__':
    unittest.main()
