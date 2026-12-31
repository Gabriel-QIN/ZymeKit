#!/usr/bin/env python3
"""Tests for the standalone FoldX toolkit."""

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import api

HERE = Path(__file__).resolve().parent
SAMPLE_PDB = HERE / "examples" / "1ubi.pdb"


class TestFoldXAPI(unittest.TestCase):
    def test_unsupported_operation(self):
        res = api.run({"operation": "invalid_op", "pdb_path": str(SAMPLE_PDB)})
        self.assertEqual(res["status"], "error")
        self.assertIn("Unsupported operation", res["error"])

    def test_missing_binary_error(self):
        with mock.patch.object(api, "resolve_foldx_bin", return_value=None):
            res = api.run(
                {
                    "operation": "build_model",
                    "pdb_path": str(SAMPLE_PDB),
                    "mutations": ["MA1A"],
                }
            )
        self.assertEqual(res["status"], "error")
        self.assertEqual(res["error_type"], "missing_binary")
        self.assertIn("https://foldxsuite.crg.eu/", res["error"])
        self.assertIn("~/foldx/foldx", res["error"])

    def test_build_model_real(self):
        if api.resolve_foldx_bin() is None:
            self.skipTest("FoldX binary not installed")
        res = api.run(
            {
                "operation": "build_model",
                "pdb_path": str(SAMPLE_PDB),
                "mutations": ["MA1A", "QA2E"],
                "number_of_runs": 1,
            }
        )
        self.assertEqual(res["status"], "ok", res)
        self.assertEqual(len(res["results"]), 2)
        self.assertIsInstance(res["results"][0]["ddg"], float)
        self.assertIsInstance(res["results"][1]["ddg"], float)

    def test_stability_real(self):
        if api.resolve_foldx_bin() is None:
            self.skipTest("FoldX binary not installed")
        res = api.run({"operation": "stability", "pdb_path": str(SAMPLE_PDB)})
        self.assertEqual(res["status"], "ok", res)
        self.assertIsInstance(res["total_energy"], float)

    def test_repair_pdb_real(self):
        if api.resolve_foldx_bin() is None:
            self.skipTest("FoldX binary not installed")
        with tempfile.TemporaryDirectory() as tmp:
            res = api.run(
                {
                    "operation": "repair_pdb",
                    "pdb_path": str(SAMPLE_PDB),
                    "output_dir": tmp,
                }
            )
            self.assertEqual(res["status"], "ok", res)
            self.assertTrue(Path(res["repaired_pdb"]).is_file())

    def test_unified_call_example(self):
        if api.resolve_foldx_bin() is None:
            self.skipTest("FoldX binary not installed")
        import json
        req = json.loads((HERE / "examples" / "request.json").read_text(encoding="utf-8"))
        res = api.call(**req)
        self.assertTrue(res["ok"], res)
        self.assertEqual(res["tool"], "foldx")
        self.assertEqual(res["result"]["operation"], "build_model")
        self.assertEqual(len(res["result"]["results"]), 2)


if __name__ == "__main__":
    unittest.main()
