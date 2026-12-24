# Reaction Informatics

Part of **[Functional Annotation](../README.md)**.

Reaction informatics represents chemical transformations computationally using SMILES, atom mappings, fingerprints, and learned embeddings. **Reaction–enzyme matching** maps substrates and chemical reactions to candidate EC numbers and enzyme sequences.

## Tools

| Tool | Key | Summary |
|---|---|---|
| [clipzyme](clipzyme/README.md) | `clipzyme` | Encode an atom-mapped biochemical reaction with pretrained CLIPZyme and rank candidate enzymes from the screening ind... |
| [drfp](drfp/README.md) | `drfp` | Compute a binary DRFP reaction fingerprint with selectable width, radius, ring, rooting and hydrogen options. |
| [enzymecage](enzymecage/README.md) | `enzymecage` | Score enzyme-reaction compatibility pairs using pretrained EnzymeCAGE (GVP geometric pocket + ESM-C 600M + DRFP featu... |
| [rdkit](rdkit/README.md) | `rdkit` | Calculate molecular formula and average mass with RDKit from one inline SMILES or SDF record. Exact mass and isotope-... |
| [reaction2ec](reaction2ec/README.md) | `reaction2ec` | Search EC numbers by Rhea reaction SMILES (exact and similarity-ranked against rhea-reaction-smiles.tsv) or look up e... |
| [reaction2enzyme](reaction2enzyme/README.md) | `reaction2enzyme` | Search UniProt enzyme accessions by Rhea reaction SMILES (exact and similarity-ranked against rhea-reaction-smiles.ts... |
| [reaction_catalog](reaction_catalog/README.md) | `reaction_catalog` | Group the record IDs in one small-molecule TSV table by their supplied text labels. Preserve first-seen order. |
| [reaction_exact](reaction_exact/README.md) | `reaction_exact` | Deduplicate supplied small-molecule reaction SMILES by text and return first-occurrence line numbers. Optional compar... |
| [reaction_similarity](reaction_similarity/README.md) | `reaction_similarity` | Compare two small-molecule reaction strings with character n-gram Jaccard similarity. This is a text comparison only. |
| [rxnfp](rxnfp/README.md) | `rxnfp` | Compute a 256-element RXNFP fingerprint by default or classify one reaction SMILES with task=classify. The classifier... |
| [rxnmapper](rxnmapper/README.md) | `rxnmapper` | Map atoms in one supplied reaction SMILES with RXNMapper. Report the actual ALBERT device. |
| [selenzymerf](selenzymerf/README.md) | `selenzymerf` | Retrieve and rank candidate enzymes for a query reaction SMILES using SelenzymeRF (RXNMapper atom mapping plus Morgan... |
