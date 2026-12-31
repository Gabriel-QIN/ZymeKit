import json
import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import api


class PrimeApiTest(unittest.TestCase):
    def test_unsupported_metal(self):
        res = api.call(pdb_path=__file__, metal="AU")
        self.assertFalse(res["ok"])
        self.assertEqual(res["code"], "INVALID_INPUT")

    def test_missing_file(self):
        res = api.call(pdb_path="/nonexistent/12ca.cif", metal="ZN")
        self.assertFalse(res["ok"])
        self.assertEqual(res["code"], "INVALID_INPUT")

    def test_supported_metals_count(self):
        self.assertEqual(len(api.SUPPORTED_METALS), 14)
        self.assertIn("ZN", api.SUPPORTED_METALS)


if __name__ == "__main__":
    unittest.main()
