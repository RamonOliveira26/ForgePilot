import unittest
import tempfile
from jsonschema import ValidationError
from forgepilot.protocol import Path, bundle, verify, validate, json


class Protocol(unittest.TestCase):
    def test_contract(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            h = bundle(p)
            self.assertEqual(h,bundle(p))
            self.assertTrue(verify(Path('contracts/v1'), h))
            for name,obj in json.loads((p/'examples.json').read_text()).items():
                validate(name,obj)
                for extra in [{'command':'run'}, {'version':2}, {'request_id':'/private'}]:
                    self.assertRaises(ValidationError, validate, name, obj | extra)
            (p/'schemas.json').write_text('{}')
            self.assertFalse(verify(p,h))
