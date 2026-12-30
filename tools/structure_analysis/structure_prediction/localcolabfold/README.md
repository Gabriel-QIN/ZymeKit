# LocalColabFold

![LocalColabFold Banner](assets/banner.jpg)

Local protein monomer and multimer structure prediction using [LocalColabFold](https://github.com/YoshitakaMo/localcolabfold) (`colabfold_batch`) with optional offline MMseqs2 database search (`colabfold_search`).

## Local assets

- Repository: set `LOCALCOLABFOLD_REPO_DIR` (defaults to `upstream/`)
- Environment: set `LOCALCOLABFOLD_BIN` (`colabfold_batch`, `colabfold_search`, `mmseqs`)
- Weights: set `LOCALCOLABFOLD_DATA_DIR` / `COLABFOLD_DATA_DIR` (AlphaFold2 monomer, pTM, and multimer_v3 `params/`)
- Databases: set `LOCALCOLABFOLD_DB_DIR` / `COLABFOLD_DB_DIR` (`uniref30_2302_db`, `colabfold_envdb_202108_db`, `pdb`)

Override defaults with `LOCALCOLABFOLD_BIN`, `LOCALCOLABFOLD_DATA_DIR`, and `LOCALCOLABFOLD_DB_DIR`.

## Usage

```bash
CUDA_VISIBLE_DEVICES=0 "$LOCALCOLABFOLD_BIN/python" api.py < examples/request.json
```

For offline MSA-guided prediction, set `"msa_mode": "mmseqs2_local"`.

## Files

- `api.py` — standalone CLI and Python API (`run`, `call`)
- `schema.json` — JSON Schema input definition
- `install.sh` — environment check and installer script
- `requirements.txt` — Python package notes
- `example.py` — runnable example script
- `examples/request.json` — minimal single-sequence prediction request
- `test_api.py` — standalone validation and inference tests
