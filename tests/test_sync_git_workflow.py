"""La corrida escribe en PostgreSQL sin versionar catálogos ni históricos."""
from pathlib import Path
import unittest


class SyncWorkflowTests(unittest.TestCase):
    def test_persistence_is_database_only(self):
        workflow = (Path(__file__).resolve().parents[1] / '.github/workflows/sync-prices.yml').read_text()
        self.assertIn('contents: read', workflow)
        self.assertNotIn('git push', workflow)
        self.assertNotIn('upload-artifact', workflow)
        read = workflow.index('current.py read')
        collect = workflow.index('sync_verified_prices.py --current-only')
        publish = workflow.index('current.py publish')
        self.assertLess(read, collect)
        self.assertLess(collect, publish)
        self.assertIn("github.ref == 'refs/heads/main'", workflow)
