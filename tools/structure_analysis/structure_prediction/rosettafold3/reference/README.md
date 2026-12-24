# RF3 5VHT reference prediction

The [registered toolkit](../README.md) and this compatibility test use the [official Foundry example](https://github.com/RosettaCommons/foundry/blob/production/models/rf3/README.md). Both cases predict the same protein dimer. The only difference is whether the published alignment is supplied. No custom molecular input, extra file path, seed or model option is accepted.

## Local setup

Run from this directory in a dedicated Linux process with access to physical GPU 0. Use the existing Foundry environment for prediction. The MCP server can use a separate interpreter with `mcp==1.30.0` and Pydantic 2. Tested with Foundry 1.0.0 and an A100. See the parent [license](../license.yaml) before redistribution.

Provide these three unmodified files in `data/structure_analysis/structure_prediction/rosettafold3/assets` relative to the enzyme-tools root, or set `ROSETTAFOLD3_DATA` to their directory in a standalone copy. The worker verifies all three digests before loading weights.

- [RF3 latest checkpoint](https://files.ipd.uw.edu/pub/rf3/rf3_foundry_01_24_latest_remapped.ckpt)
- [5vht_from_json.json](https://raw.githubusercontent.com/RosettaCommons/foundry/production/models/rf3/tests/data/5vht_from_json.json)
- [5vht_A.a3m](https://raw.githubusercontent.com/RosettaCommons/foundry/production/models/rf3/tests/data/msas/5vht_A.a3m)

Set `RF3_PYTHON` to the absolute path of the Foundry Python executable. With that environment activated, run the following commands.

```bash
export RF3_PYTHON="$(command -v python)"
./install.sh --check
python single.py
python single.py --case without_msa
python batch.py
python single.py --device cpu
python batch.py --device cpu
```

Use `./install.sh --install` only in a new dedicated environment. It installs the pinned package and performs the same checks. The installer does not download the fixture or checkpoint.

## Python

```python
from api import predict_one, predict_batch
single = predict_one("with_msa")
batch = predict_batch()
for item in batch["items"]:
    print(item["case"], item["ptm"], item["meets_reference"], item["model"])
```

The batch makes one Foundry inference call with two named jobs. It loads the checkpoint once. The file lock serializes runs sharing the same output root. Run each job in a dedicated process because CUDA and Hydra use process-wide state.

## Local MCP

Run `python reference_server.py` using the MCP interpreter with `RF3_PYTHON` exported. This compatibility server uses the original CUDA key. For CPU or CUDA in the unified service use `rosettafold3` as described in the parent README. Use one of these argument objects.

```json
{"tool_key":"rf3_5vht","inputs":{"mode":"single","case":"with_msa"}}
```

```json
{"tool_key":"rf3_5vht","inputs":{"mode":"batch"}}
```

Run `python test_api.py` with the MCP interpreter to test both modes and invalid requests. The test uses real GPU inference. The worker timeout is 900 seconds including lock wait.

## Results

Each run creates a unique directory under `outputs/rosettafold3` or `ENZYME_OUTPUT_DIR`. Each item links its top-ranked CIF and JSON summary. The worker checks finite coordinates, chains A and B, 99 alpha carbons per chain and finite confidence values. The pTM, ipTM and overall pLDDT values use a 0–1 scale. A successful execution can still miss the official pTM > 0.8 benchmark. Check `result.passed` and each item's `meets_reference` separately from the envelope's `ok`. These are model confidence estimates.

## Local verification

Foundry 1.0.0 on an A100 produced the expected two chains in each case. The
single MCP call scored 0.9057 pTM with the alignment. The batch MCP call
scored 0.9069 with the alignment and 0.4778 without it. A separate unaligned
single run scored 0.4873. The strict integration test failed the unaligned
quality check. Keep the official pTM > 0.8 check enabled. Use the aligned
example for the validated single-case regression.
