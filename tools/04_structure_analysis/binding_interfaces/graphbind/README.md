# GraphBind

![GraphBind Banner](assets/banner.jpg)

**GraphBind** is a hierarchical graph neural network (`MetaBind_MultiEdges`) for predicting protein binding residues across seven ligand categories: nucleic acids (**DNA**, **RNA**), divalent metal ions (**Ca²⁺**, **Mg²⁺**, **Mn²⁺**), and small-molecule cofactors (**ATP**, **HEME**).

Each residue is represented as a node inside a local spatial context graph (radius cutoff 10 Å, context window 15 Å or 20 Å depending on the ligand) combining structural geometry, DSSP secondary structure, and evolutionary profiles (PSSM from PSI-BLAST and HMM from HHblits).

## Local Assets & Environment

This standalone wrapper reuses the existing local GraphBind deployment without duplicating weights or databases:

- **GraphBind checkout & 7 pretrained models**: set `GRAPHBIND_ROOT` (defaults to `upstream/`)
- **Conda environment**: set `GRAPHBIND_ENV` (Python 3.7, PyTorch 1.4 CPU, PyTorch Geometric 1.4.3)
- **Cached example features**: `examples/6ama_features` (`6ama.pdb`)
- **NR BLAST database**: set `GRAPHBIND_PSIBLAST_DB` (and optionally `GRAPHBIND_HHBLITS_DB`)
- **UniRef90 HHblits database**: override with `GRAPHBIND_HHBLITS_DB` (must point to an HHblits `*_a3m.ffdata` / `*_hhm.ffdata` index prefix when running arbitrary new PDBs from scratch)

## Input Modes

1. **Precomputed feature directory (`feature_dir`)**: Runs the real GraphBind PyTorch Geometric GNN models directly on existing `<query_id>.resfea`, `<query_id>_psepos_SC.pkl`, and `<query_id>.df` files. Used by `examples/request.json` and `test_api.py`.
2. **Full PDB structure (`pdb` or `pdb_path`)**: Runs `prediction.py` end-to-end (DSSP, PSI-BLAST against NR, HHblits against an HHblits ffdata index, graph construction, and GNN scoring). Requires both `GRAPHBIND_PSIBLAST_DB` and `GRAPHBIND_HHBLITS_DB` to point to valid indexes.

## Quickstart

```bash
bash install.sh --check
"$GRAPHBIND_ENV/bin/python" api.py < examples/request.json
"$GRAPHBIND_ENV/bin/python" example.py
```

## Notes & Limitations

- Inference runs on **CPU** in the dedicated Python 3.7 / PyTorch 1.4 CPU environment (`device: "cpu"`).
- Arbitrary-PDB end-to-end runs require an HHblits-formatted `*_a3m.ffdata`/`*_hhm.ffdata` database prefix (note that the local `uniref90_hhblits` directory currently stores an MMseqs2 `sequence_db` index rather than an HHblits ffdata index, so `feature_dir` mode is the verified fast path until an HHblits ffdata index is attached).
- Upstream code is GPLv3; pretrained model weights are CC BY 4.0 per the local deployment README.
