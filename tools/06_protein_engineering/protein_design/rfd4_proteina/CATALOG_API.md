# RFD4-Proteina read-only catalog API

## Overview

The existing `rfd4_proteina` entry belongs to Protein Engineering / Protein Design.
The catalog client reads metadata and compares it with discovery over MCP stdio.
It reports catalog access separately from deployment. It never starts a model worker.

## Installation

Use the [service environment](../../../../environment.yml) from the repository root.
The client requires no toolkit installer. The examples use the existing service interpreter.

## Existing Environment

The local client and server ran under Python 3.11.18. The external CLI handoff
identifies package version 0.0.3. That version describes the reported package,
not a verified model revision. No changes were made to the external environment.

## Dependencies

The client uses the MCP Python SDK. Tests additionally use PyYAML and jsonschema.
The local test used MCP 1.30.0 and jsonschema 4.26.0. Model libraries, model files
and scientific data are outside the catalog client's dependencies.

## Configuration

The existing [MCP service](../../../../server.py) supplies discovery and metadata.
The [registry](../../../../tools/api.py) reads the historical record from
[links.yaml](links.yaml). No second key, worker profile or runtime configuration
is required. No new MCP endpoint is published.

## Input Format

Use the following arguments with `get_tool_info`.

```json
{"tool_key":"rfd4_proteina"}
```

For discovery, pass these arguments to `search_tools`.

```json
{"query":"rfd4_proteina","deployed_only":false}
```

## Output Format

Read `current.deployed` and `current.status` for current service availability.
Read `links.historical_record` for the operator's CLI report. Its
`archive_observation` contains file sizes recorded during the review.
No private location or coordinate data is returned. The read-only client
prints a JSON projection of these fields, with `catalog_access` set to
`ok` only after discovery and metadata agree.

## Parameter Reference

| Interface | Parameter | Type | Default | Meaning |
|---|---|---|---|---|
| `get_tool_info` | `tool_key` | string | required | Existing catalog identifier |
| `search_tools` | `query` | string | required | Exact key or search text |
| `search_tools` | `deployed_only` | boolean | true | Set to false to include unavailable entries |
| `search_tools` | `limit` | integer | 10 | Maximum number of matches |
| `inspect_catalog` | `client` | MCP ClientSession | required | Initialized session used for both read operations |

These parameters come from the local server and [client](catalog_health.py).
No model input or generation parameter contract is exposed.

## Environment Variables

The local client launches the stdio service with an empty `CUDA_VISIBLE_DEVICES`.
It accepts no model path, credentials or device override.

## Resource Requirements

Catalog requests run on CPU. They do not load a checkpoint or inspect GPU resources.
No inference resource requirements were measured.

## Error Handling

If a key is absent, duplicated or inconsistent across discovery and metadata,
the script exits with code 1 and returns `catalog_access="error"`. The current
unavailable entry is a valid catalog response. The MCP scheduler rejects execution
with `isError=true`, `ok=false`, `code="BACKEND_UNAVAILABLE"`, `field="tool_key"`
and `retryable=false`. The [audit schema](audit.schema.json) describes the
captured rejection, including the associated request key.

## Validation Records

| Evidence | Result | Scope |
|---|---|---|
| Local stdio discovery | One key, absent from the deployed-only search | Live catalog |
| Metadata | Historical fields matched the local source | Live catalog |
| Explicit request and bundled example | Both rejected with structured errors | No inference |
| Unified Python and CLI | Both rejected execution | No inference |
| Archived files | Log 2,352 bytes and CIF 149,937 bytes | File sizes only |
| Historical CLI | Exit code 0 and successful CIF parsing reported by operator | No independent rerun or structural validation |
| Model environment, dependencies, weight integrity and GPU | Unverified | Outside catalog scope |
| MCP model inference | Unavailable | No successful inference recorded |

Run the read-only client and the [stdio test](test_catalog_health.py) from the project root.

```bash
tool=tools/protein_engineering/protein_design/rfd4_proteina
data/runtime/python -B "$tool/catalog_health.py"
data/runtime/python -B "$tool/test_catalog_health.py"
```

## Troubleshooting

The default search omits unavailable tools. Include unavailable keys and compare
`current.deployed` with the catalog result. If history is missing, check that
the local checkout contains the corresponding metadata file. File sizes alone
cannot establish integrity or successful inference.

## Reference

[Toolkit README](README.md) · [Source and history](links.yaml) ·
[MCP API standard](../../../../enzyme-tools-MCP-SPEC.md) ·
[Local verification procedure](../../../../VERIFICATION.md)
