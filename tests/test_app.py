import os
import tempfile
import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from forgepilot.app import create_app


class Health(unittest.TestCase):
    def test_ready(self):
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ, FORGEPILOT_HOME=d):
            c = TestClient(create_app())
            self.assertTrue(c.get('/healthz').json()['alive'])
            self.assertEqual(c.get('/readyz').status_code, 200)
            with patch('os.access', return_value=False):
                self.assertEqual(c.get('/readyz').status_code, 503)
