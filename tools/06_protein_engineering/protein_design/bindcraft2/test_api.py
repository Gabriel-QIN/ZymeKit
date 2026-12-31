#!/usr/bin/env python3
"""Unit tests for the standalone BindCraft2 API wrapper."""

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


class BindCraft2ApiTest(unittest.TestCase):
    def test_describe(self) -> None:
        proc = subprocess.run(
            [sys.executable, str(API_PATH), "--describe"],
            capture_output=True,
            text=True,
            check=True,
        )
        data = json.loads(proc.stdout)
        self.assertEqual(data["tool"], "bindcraft2")
        self.assertIn("schema", data)
        self.assertIn("inputs", data["schema"])
        self.assertIn("outputs", data["schema"])

    def test_check_returns_ready_status(self) -> None:
        proc = subprocess.run(
            [sys.executable, str(API_PATH), "--check"],
            capture_output=True,
            text=True,
            check=False,
        )
        data = json.loads(proc.stdout)
        self.assertEqual(data["tool"], "bindcraft2")
        self.assertTrue(data["ready"], f"Expected ready=True, got: {data}")
        self.assertTrue(data["upstream_present"])
        self.assertTrue(data["alphafold2_weights_present"])
        self.assertTrue(data["proteinmpnn_weights_present"])
        self.assertEqual(proc.returncode, 0)

    def test_build_campaign_config_with_target_pdb(self) -> None:
        cfg = api._build_campaign_config(
            {
                "target_pdb": "target.pdb",
                "target_chain": "A",
                "target_hotspot_residues": "54,56",
                "binder_lengths": [60, 80],
                "binder_name": "test_binder",
                "number_of_final_designs": 2,
                "forced_targeting": True,
            },
            Path("/tmp/bc2_test"),
        )
        self.assertEqual(cfg["modality"], "binder")
        self.assertEqual(cfg["binder_lengths"], [60, 80])
        self.assertEqual(cfg["targets"][0]["chains"], "A")
        self.assertEqual(cfg["targets"][0]["hotspots"], "54,56")
        self.assertTrue(cfg["forced_targeting"])

    def test_cpu_device_rejected(self) -> None:
        res = api.call(target="hPDL1", binder_lengths=[60, 80], device="cpu")
        self.assertFalse(res["ok"])
        self.assertEqual(res["code"], "BACKEND_UNAVAILABLE")

    def test_missing_backend_returns_unavailable(self) -> None:
        with mock.patch.object(api, "_check_backend", return_value={"ready": False}):
            with mock.patch.dict("os.environ", {"CUDA_VISIBLE_DEVICES": "GPU-00000000-0000-0000-0000-000000000000"}):
                res = api.call(target="hPDL1", binder_lengths=[60, 80], device="cuda")
        self.assertFalse(res["ok"])
        self.assertEqual(res["code"], "BACKEND_UNAVAILABLE")

    def test_example_request_valid(self) -> None:
        req = json.loads((TOOL_DIR / "examples" / "request.json").read_text(encoding="utf-8"))
        self.assertEqual(req["device"], "cuda")
        self.assertIn("target", req)


if __name__ == "__main__":
    unittest.main()
