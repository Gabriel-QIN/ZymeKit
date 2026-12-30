#!/usr/bin/env python3
"""Unit tests for the standalone RFdiffusionAA API wrapper."""

from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

TOOL_DIR = Path(__file__).resolve().parent
API_PATH = TOOL_DIR / "api.py"
sys.path.insert(0, str(TOOL_DIR))

import api  # noqa: E402


class RfdiffusionAaApiTest(unittest.TestCase):
    def test_describe(self) -> None:
        proc = subprocess.run(
            [sys.executable, str(API_PATH), "--describe"],
            capture_output=True,
            text=True,
            check=True,
        )
        data = json.loads(proc.stdout)
        self.assertEqual(data["tool"], "rfdiffusion_aa")
        self.assertIn("schema", data)
        self.assertIn("inputs", data["schema"])
        self.assertIn("outputs", data["schema"])

    def test_check_ready(self) -> None:
        status = api._check_backend()
        self.assertEqual(status["tool"], "rfdiffusion_aa")
        self.assertTrue(status["ready"], f"Expected RFdiffusionAA backend ready, got: {status}")
        self.assertTrue(status["weights_present"])
        self.assertTrue(status["rf2aa_present"])

    def test_format_contigs_override(self) -> None:
        self.assertEqual(api._format_contigs_override(["60-60"]), "contigmap.contigs=['60-60']")
        self.assertEqual(
            api._format_contigs_override(["10-60,A84-87,10-60"]),
            "contigmap.contigs=['10-60,A84-87,10-60']",
        )

    def test_cpu_rejected(self) -> None:
        res = api.call(input_pdb="examples/7v11.pdb", ligand="OQO", contigs=["60-60"], device="cpu")
        self.assertFalse(res["ok"])
        self.assertEqual(res["code"], "BACKEND_UNAVAILABLE")

    def test_missing_backend_returns_unavailable(self) -> None:
        with mock.patch.object(api, "_check_backend", return_value={"ready": False}):
            res = api.call(input_pdb="examples/7v11.pdb", ligand="OQO", contigs=["60-60"], device="cuda")
        self.assertFalse(res["ok"])
        self.assertEqual(res["code"], "BACKEND_UNAVAILABLE")


if __name__ == "__main__":
    unittest.main()
