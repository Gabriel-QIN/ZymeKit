# Reaction Informatics

Reaction fingerprints, atom mapping, enzyme-reaction retrieval, and cheminformatics.

| Tool | Key | Capability | Devices | Description |
|---|---|---|---|---|
| [SelenzymeRF](selenzymerf/README.md) | `selenzymerf` | Local inference | CPU | Retrieve and rank candidate enzymes for a query reaction SMILES using SelenzymeRF (RXNMapper atom mapping plus Morgan and reacting-fragment similarity), or look up one MetaNetX reaction with operation='lookup_reaction'. |
| [ClipZyme](clipzyme/README.md) | `clipzyme` | Local inference | CPU · GPU | Encode an atom-mapped biochemical reaction with pretrained CLIPZyme and rank candidate enzymes from the screening index by cosine similarity. |
| [Reaction2EC](reaction2ec/README.md) | `reaction2ec` | Database lookup | CPU | Search EC numbers by Rhea reaction SMILES (exact and similarity-ranked against rhea-reaction-smiles.tsv) or look up exact EC cross-references by Rhea identifier. |
| [EnzymeCAGE](enzymecage/README.md) | `enzymecage` | Local inference | CPU · GPU | Score enzyme-reaction compatibility pairs using pretrained EnzymeCAGE (GVP geometric pocket + ESM-C 600M + DRFP features). |
| [Reaction2Enzyme](reaction2enzyme/README.md) | `reaction2enzyme` | Database lookup | CPU | Search UniProt enzyme accessions by Rhea reaction SMILES (exact and similarity-ranked against rhea-reaction-smiles.tsv) or look up exact accessions by Rhea identifier. |
| [RXNMapper](rxnmapper/README.md) | `rxnmapper` | Local inference | CPU · GPU | Map atoms in one supplied reaction SMILES with RXNMapper. Report the actual ALBERT device. |
| [DRFP](drfp/README.md) | `drfp` | Local inference | CPU | Compute a binary DRFP reaction fingerprint with selectable width, radius, ring, rooting and hydrogen options. |
| [RXNFP](rxnfp/README.md) | `rxnfp` | Local inference | CPU · GPU | Compute a 256-element RXNFP fingerprint by default or classify one reaction SMILES with task=classify. The classifier returns ranked numeric class IDs and softmax scores over 50 outputs. |
| [RDKit](rdkit/README.md) | `rdkit` | Local inference | CPU | Calculate molecular formula and average mass with RDKit from one inline SMILES or SDF record. Exact mass and isotope-aware formulas are optional. |
