# Local models, data and dependencies

This directory follows the [tool catalog](../tools/README.md). It gives each operation a stable location for the files used by its configured worker. The only distributed file here is this guide. Keep model files, private snapshots, local configuration and environment links on the machine that runs them.

## Build the mirror

Start in the project root with the [service environment](../environment.yml) active. First select working installations in [local.json](../CONTRIBUTING.md#environments). Prefer a compatible existing Conda environment. Follow each toolkit's installation guide for missing components or licensed files.

```bash
python tools/api.py resources plan
python tools/api.py resources sync
python tools/api.py resources check
python tools/api.py info pca
```

`plan` reports how many links are missing and lists conflicts. `sync` creates directories and links only. It leaves the original installations and large files in place. `check` returns a nonzero exit code when required links are missing or conflict with the configuration. Repeat any command with canonical keys, for example `python tools/api.py resources check pca mafft`. Run a full sync once to create the validation interpreter link. Records with only a README or source lock still have a directory. A matching link does not establish model execution.

## Layout

The path after `data/` matches the path after `tools/`. A historical-only key uses `data/legacy/<id>/`. An explicitly registered [local extension](../extensions/README.md) uses `data/extensions/<module>/<category>/<id>/`. For instance, PCA lives at `data/data_analysis/embedding_analysis/pca/`. Check `api.info(key)["data"]` for the relative path.

| Entry within a toolkit | What it points to |
|---|---|
| `README.md`, `source.lock.json` | Package instructions and the pinned source inventory, when present |
| `dependencies/requirements*.txt` | Default, CUDA and optional test dependencies |
| `dependencies/python`, `dependencies/cuda_python` | Configured CPU and optional CUDA launchers |
| `dependencies/environment`, `dependencies/cuda_environment` | Existing Conda or virtual environment roots, when identifiable |
| `dependencies/ptxas` | Selected CUDA assembler for compatible workers |
| `bin/` | Declared native programs or executable wrappers |
| `assets/` | Individual weight, vocabulary, configuration, database or support files used by the operation |
| `variants/<name>/` | Files for a declared optional release |
| `sdk/cpu/`, `sdk/cuda/` | Resource directories inside existing SDK installations |
| `reference/` | A separate interpreter, input files or exports for offline reference tests |

The runtime uses matching asset links. It keeps the configured interpreter and executable locations so virtual environments and relative launcher paths resolve correctly. When an optional variant link is stale the worker uses the configured original. Run `resources check` before changing a worker. The reference area is separate from the default operation and never adds a callable MCP method.

## Configure another machine

1. Read the toolkit's `README.md`, `license.yaml` and `schema.json`. Obtain any authorized data separately. The schema's `assets`, `optional_assets`, `asset_subdirectories`, `variant_assets`, `package_assets` and `binaries` describe the files the mirror can locate.
2. Set absolute paths in the ignored `local.json`. Keep a separate `python` for each incompatible environment. Shared compatible installations can use the same path. Model and database roots may live on another filesystem.
3. Review the plan and sync. A conflicting existing file, broken link or linked intermediate directory stops the affected operation. Inspect the conflicting path locally and correct either its source or the profile. Sync never overwrites an existing link or deletes user data.
4. Run the [verification checks](../VERIFICATION.md) for the selected keys. Restart stdio or run `api.refresh()` in a Python process after changing local configuration. Recheck affected workers whenever an asset, launcher, driver or dependency changes.

A complete local mirror can contain sensitive paths and data. Restrict access to authorized users. Keep the private `local-tools.json` registry and `runtime/python` validation launcher local. Exclude this tree's contents except this guide from archives and avoid following links during packaging.
