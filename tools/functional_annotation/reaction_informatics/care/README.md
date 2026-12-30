# CARE (CREEP)

**CARE** is a benchmark suite for the classification and retrieval of enzymes, introducing **CREEP** (*Contrastive Reaction-EnzymE Pretraining*) for aligning reaction SMILES, protein sequences (ProtT5), and text descriptions (SciBERT) in a shared 256-dimensional latent space.

## Local Asset Status (`BLOCKED` until missing checkpoints are provided)

This wrapper strictly validates all required local checkpoints and refuses to fabricate predictions or perform automatic remote downloads.

**Present locally:**
- Source checkout: set `CARE_SOURCE_DIR` (defaults to `upstream/`)
- Small projection & facilitator heads (`easy_split`, `medium_split`, `hard_split`):
  set `CARE_WEIGHTS_DIR` to `.../task2_baselines/CREEP/output/{easy,medium,hard}_split/`
  (`protein2latent_model.pth`, `reaction2latent_model.pth`, `text2latent_model.pth`, `protein2reaction_facilitator_model.pth`, `reaction2protein_facilitator_model.pth`)
- Base ProtT5 encoder: set `CARE_PROTT5_DIR` to `Rostlab/prot_t5_xl_uniref50`

**Missing locally (required for real inference):**
- Target directory `data/` is empty by default until weights are downloaded.
- Fine-tuned backbone weights per split: `protein_model.pth`, `reaction_model.pth`, `text_model.pth`.
- Base reaction encoder: `CREEP/data/pretrained_rxnfp` (`vocab.txt` and BERT weights).
- Reference datasets & EC cluster centers: `processed_data/EC_list.txt` and `representations/all_ECs_cluster_centers.npy`.

## Environment Variables

- `CARE_SOURCE_DIR`: path to `jsunn-y--CARE` repository checkout
- `CARE_WEIGHTS_DIR`: path to `task2_baselines/CREEP/output` directory containing `{easy,medium,hard}_split/`
- `CARE_RXNFP_DIR`: path to `pretrained_rxnfp` directory
- `CARE_DATA_DIR`: path to `processed_data` directory containing `EC_list.txt`
- `CARE_PROTT5_DIR`: path to `Rostlab/prot_t5_xl_uniref50`

## Quickstart

```bash
bash install.sh --check
python api.py < examples/request.json
```
