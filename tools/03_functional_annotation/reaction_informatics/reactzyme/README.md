# ReactZyme

**ReactZyme** is an enzyme–reaction prediction and retrieval benchmark pairing protein encoders (ESM-2, SaProt) with molecular/reaction encoders (Uni-Mol, MAT) across time-, sequence-, and molecule-split Rhea/UniProt datasets.

## Local Asset Status (`BLOCKED` — missing trained checkpoint and datasets)

This wrapper strictly checks local asset readiness and refuses to fabricate predictions or perform automatic remote downloads.

**Present locally:**
- Upstream source checkout: set `REACTZYME_SOURCE_DIR` (defaults to `upstream/`)
- Pretrained generic backbone encoders (set `REACTZYME_ENCODER_DIR`):
  - `esm2_t30_150M_UR50D.pt`
  - `MAT-pretrained_weights.pt`
  - `mol_pre_no_h_220816.pt`
  - `pocket_pre_220816.pt`
  - `SaProt_650M_PDB/pytorch_model.bin`

**Missing locally (required for real inference):**
- Target model directory `data/` is empty by default until checkpoints are downloaded.
- No trained ReactZyme enzyme–reaction matching checkpoint (`REACTZYME_CHECKPOINT` / `ZYMEFORGE_REACTZYME_CHECKPOINT`) exists on disk.
- No processed dataset tables (`cleaned_uniprot_rhea.tsv`, `rhea_molecules.tsv`) exist under `REACTZYME_DATA_DIR`.

## Environment Variables

- `REACTZYME_SOURCE_DIR`: path to `WillHua127--ReactZyme` source checkout
- `REACTZYME_ENCODER_DIR`: path to pretrained backbone encoders
- `REACTZYME_CHECKPOINT` (or `ZYMEFORGE_REACTZYME_CHECKPOINT`): path to trained matching checkpoint
- `REACTZYME_DATA_DIR`: path to directory containing `cleaned_uniprot_rhea.tsv` and `rhea_molecules.tsv`

## Quickstart

```bash
bash install.sh --check
python api.py < examples/request.json
```
