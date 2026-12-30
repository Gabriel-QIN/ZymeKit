#!/usr/bin/env python3
"""Unit and integration tests for the standalone Folddisco API wrapper."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

TOOL_DIR = Path(__file__).resolve().parent
API_PATH = TOOL_DIR / "api.py"
sys.path.insert(0, str(TOOL_DIR))

import api  # noqa: E402


class FolddiscoApiTest(unittest.TestCase):
    def test_describe(self) -> None:
        proc = subprocess.run(
            [sys.executable, str(API_PATH), "--describe"],
            capture_output=True,
            text=True,
            check=True,
        )
        data = json.loads(proc.stdout)
        self.assertEqual(data["tool"], "folddisco")
        self.assertIn("schema", data)
        self.assertIn("inputs", data["schema"])
        self.assertIn("outputs", data["schema"])

    def test_missing_backend_returns_unavailable(self) -> None:
        with mock.patch.object(api, "_check_backend", return_value={"ready": False, "cli_path": None}):
            res = api.call(
                operation="index_and_query",
                pdb_dir=str(TOOL_DIR / "examples" / "pdbs"),
                query_pdb=str(TOOL_DIR / "examples" / "pdbs" / "1AMY.pdb"),
                motif_residues="A179,A204,A289",
            )
        self.assertFalse(res["ok"])
        self.assertEqual(res["code"], "BACKEND_UNAVAILABLE")

    def test_example_index_and_query(self) -> None:
        status = api._check_backend()
        self.assertTrue(status["ready"], f"Folddisco backend must be installed for tests: {status}")
        req = json.loads((TOOL_DIR / "examples" / "request.json").read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as tmpdir:
            req["out_dir"] = tmpdir
            res = api.call(**req)
        self.assertTrue(res["ok"], f"Folddisco call failed: {res}")
        result = res["result"]
        self.assertEqual(result["operation"], "index_and_query")
        self.assertGreaterEqual(result["n_hits"], 1)
        top = result["hits"][0]
        self.assertIn("1AMY.pdb", str(top.get("tid", "")))
        self.assertEqual(top.get("node_count"), 3)
        self.assertAlmostEqual(float(top.get("rmsd", 99.0)), 0.0, places=3)


if __name__ == "__main__":
    unittest.main()
