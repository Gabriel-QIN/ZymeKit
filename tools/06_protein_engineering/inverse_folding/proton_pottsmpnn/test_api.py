"""Standalone tests for the Proton-PottsMPNN toolkit wrapper."""

import json
import sys
import unittest
from pathlib import Path

TOOL_DIR = Path(__file__).resolve().parent
if str(TOOL_DIR) not in sys.path:
    sys.path.insert(0, str(TOOL_DIR))

import api  # noqa: E402


class TestProtonPottsMPNNAPI(unittest.TestCase):
    def test_describe_no_side_effects(self) -> None:
        info = api.describe()
        self.assertEqual(info["tool_id"], "proton_pottsmpnn")
        self.assertIn("design_ph", info["modes"])
        self.assertIn("label", info["modes"])
        self.assertEqual(info["schema"]["tool_id"], "proton_pottsmpnn")

    def test_missing_input_returns_error(self) -> None:
        res = api.run(pdb_path=str(TOOL_DIR / "does_not_exist.pdb"))
        self.assertEqual(res["status"], "ERROR")
        self.assertEqual(res["error_code"], "INPUT_NOT_FOUND")

    def test_schema_valid_json(self) -> None:
        schema = json.loads((TOOL_DIR / "schema.json").read_text(encoding="utf-8"))
        self.assertIn("inputs", schema)
        self.assertIn("outputs", schema)
        self.assertIn("pdb_path", schema["inputs"]["required"])


if __name__ == "__main__":
    unittest.main()
