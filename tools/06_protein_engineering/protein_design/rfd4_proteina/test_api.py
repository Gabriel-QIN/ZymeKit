#!/usr/bin/env python3
"""Standalone tests for the RFD4-Proteina toolkit API."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import api  # noqa: E402


class TestRFD4ProteinaAPI(unittest.TestCase):
    def test_missing_contig_and_inputs_json(self) -> None:
        res = api.call(device="cuda")
        self.assertFalse(res["ok"])
        self.assertEqual(res["code"], "INVALID_INPUT")

    def test_invalid_device_cpu_rejected(self) -> None:
        res = api.call(contig="50-50", device="cpu")
        self.assertFalse(res["ok"])
        self.assertEqual(res["code"], "BACKEND_UNAVAILABLE")

    def test_missing_binary_reports_unavailable(self) -> None:
        with mock.patch.object(api, "_find_rfd4_bin", return_value=None):
            res = api.call(input_structure="examples/1crn.cif", contig="15-15,A10-14,30-30", device="cuda")
        self.assertFalse(res["ok"])
        self.assertEqual(res["code"], "BACKEND_UNAVAILABLE")

    def test_example_request_valid(self) -> None:
        req = json.loads((HERE / "examples" / "request.json").read_text(encoding="utf-8"))
        self.assertEqual(req["input_structure"], "examples/1crn.cif")
        self.assertTrue((HERE / req["input_structure"]).is_file())
        self.assertEqual(req["device"], "cuda")

    def test_local_binary_and_checkpoint_present(self) -> None:
        self.assertIsNotNone(api._find_rfd4_bin(), "rfd4-generate binary should be discoverable")
        self.assertIsNotNone(api._find_ckpt_dir(), "RFD4_PROTEINA_DATA checkpoint should be discoverable")


if __name__ == "__main__":
    unittest.main()
