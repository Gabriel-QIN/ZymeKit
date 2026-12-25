# Metagenomic Dark Matter Mining (Module 09)

End-to-end linear-time metagenomic funnel for discovering novel, foldable, catalytically intact enzyme families beyond the `<30%` sequence-identity twilight zone.

| Tool | Subcategory | Role |
|---|---|---|
| `pyrodigal_orf` | `orf_prediction` | Prokaryotic/metagenomic ORF calling & `partial=00` completeness gating |
| `linclust_ultrafast` | `sequence_clustering` | $O(N)$ MMseqs2 `easy-linclust` redundancy reduction & dark cluster stats |
| `prostt5_3di_search` | `remote_homology` | ProstT5 sequence-to-3Di structural alphabet search (`hmmsearch --max` fallback) |
| `merizo_domain_split` | `domain_segmentation` | Signal peptide, linker & catalytic core domain segmentation |
| `operon_pul_context` | `genomic_context` | Flanking `+/-5` ORF PUL (`SusC/SusD`/GH) & PET operon scanning |
| `dark_matter_novelty_auditor` | `novelty_auditing` | 4-tier novelty x `core_pLDDT` quadrant & catalytic geometry gate |
