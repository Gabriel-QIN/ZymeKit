#!/usr/bin/env python3
"""Unit tests for the standalone PLACER API wrapper."""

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


class PlacerApiTest(unittest.TestCase):
    def test_describe(self) -> None:
        proc = subprocess.run(
            [sys.executable, str(API_PATH), "--describe"],
            capture_output=True,
            text=True,
            check=True,
        )
        data = json.loads(proc.stdout)
        self.assertEqual(data["tool"], "placer")
        self.assertIn("schema", data)
        self.assertIn("inputs", data["schema"])
        self.assertIn("outputs", data["schema"])

    def test_check_ready(self) -> None:
        status = api._check_backend()
        self.assertEqual(status["tool"], "placer")
        self.assertTrue(status["ready"], f"Expected PLACER backend ready, got: {status}")
        self.assertTrue(status["weights_present"])

    def test_cpu_rejected(self) -> None:
        res = api.call(input_pdb="examples/dnHEM1.pdb", device="cpu")
        self.assertFalse(res["ok"])
        self.assertEqual(res["code"], "BACKEND_UNAVAILABLE")

    def test_missing_backend_returns_unavailable(self) -> None:
        with mock.patch.object(api, "_check_backend", return_value={"ready": False}):
            res = api.call(input_pdb="examples/dnHEM1.pdb", device="cuda")
        self.assertFalse(res["ok"])
        self.assertEqual(res["code"], "BACKEND_UNAVAILABLE")

    def test_example_request_valid(self) -> None:
        req = json.loads((TOOL_DIR / "examples" / "request.json").read_text(encoding="utf-8"))
        self.assertEqual(req["rerank"], "prmsd")
        self.assertIn("input_pdb", req)


if __name__ == "__main__":
    unittest.main()
