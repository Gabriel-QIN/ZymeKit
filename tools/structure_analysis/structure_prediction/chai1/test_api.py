#!/usr/bin/env python3
"""Unit tests for the standalone Chai-1 API wrapper."""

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


class Chai1ApiTest(unittest.TestCase):
    def test_describe(self) -> None:
        proc = subprocess.run(
            [sys.executable, str(API_PATH), "--describe"],
            capture_output=True,
            text=True,
            check=True,
        )
        data = json.loads(proc.stdout)
        self.assertEqual(data["tool"], "chai1")
        self.assertIn("schema", data)
        self.assertIn("inputs", data["schema"])
        self.assertIn("outputs", data["schema"])

    def test_check_ready(self) -> None:
        status = api._check_backend()
        self.assertEqual(status["tool"], "chai1")
        self.assertTrue(status["ready"], f"Expected Chai-1 backend ready, got: {status}")

    def test_prepare_fasta_protein_and_ligand(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            fa = api._prepare_fasta(
                work_dir=Path(tmpdir),
                sequence="MLSDEDFKAVF",
                ligand_smiles="CCO",
            )
            content = fa.read_text(encoding="utf-8")
            self.assertIn(">protein|name=target_protein", content)
            self.assertIn("MLSDEDFKAVF", content)
            self.assertIn(">ligand|name=target_ligand", content)
            self.assertIn("CCO", content)

    def test_cpu_rejected(self) -> None:
        res = api.call(sequence="MLSDEDFKAVF", device="cpu")
        self.assertFalse(res["ok"])
        self.assertEqual(res["code"], "BACKEND_UNAVAILABLE")

    def test_missing_backend_returns_unavailable(self) -> None:
        with mock.patch.object(api, "_check_backend", return_value={"ready": False}):
            res = api.call(sequence="MLSDEDFKAVF", device="cuda:0")
        self.assertFalse(res["ok"])
        self.assertEqual(res["code"], "BACKEND_UNAVAILABLE")


if __name__ == "__main__":
    unittest.main()
