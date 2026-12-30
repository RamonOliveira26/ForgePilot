import os
import tempfile
import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from forgepilot.app import create_app


class Health(unittest.TestCase):
    def test_ready(self):
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ, FORGEPILOT_HOME=d):
            c = TestClient(create_app(),base_url="http://127.0.0.1:8071")
            self.assertTrue(c.get('/healthz').json()['alive'])
            self.assertEqual(c.get('/readyz').status_code, 200)
            with patch('os.access', return_value=False):
                self.assertEqual(c.get('/readyz').status_code, 503)

    def test_pair(self):
        from fastapi import HTTPException
        app = create_app()
        v = app.state.sessions
        origin = "http://127.0.0.1:8071"
        c = TestClient(app,base_url=origin)
        token = v.issue('alice','local','pair',())
        h = {'x-pairing':token,'origin':origin}
        self.assertEqual(c.post('/session',headers=h|{'origin':'https://other'}).status_code,403)
        result = c.post('/session',headers=h)
        self.assertIn('HttpOnly',result.headers['set-cookie'])
        self.assertEqual(c.post('/session',headers=h).status_code,403)
        self.assertRaises(HTTPException,v.require,c.cookies['fp'],'local','bridge','read')
        self.assertEqual(c.post('/logout',headers={'origin':origin,'x-csrf':result.json()['csrf']}).status_code,200)
        other = v.issue('a','p','bridge',('read',))
        self.assertRaises(HTTPException,v.require,other,'q','bridge','read')
        v.revoke(other)
        self.assertRaises(HTTPException,v.require,other,'p','bridge','read')
