# Reaction Informatics

Reaction fingerprints, atom mapping, enzyme–reaction retrieval, and cheminformatics.

| Tool | Key | Capability | Devices | Description |
|---|---|---|---|---|
| [SelenzymeRF](selenzymerf/README.md) | `selenzymerf` | Local inference | CPU | SelenzymeRF ranks candidate enzymes for a query reaction SMILES using atom-mapped fragment similarity, or looks up MetaNetX reaction cross-references. |
| [ClipZyme](clipzyme/README.md) | `clipzyme` | Local inference | CPU · GPU | ClipZyme encodes atom-mapped reaction SMILES into 1,280-dimensional contrastive embeddings to rank candidate enzymes from a local screening index. |
| [Reaction2EC](reaction2ec/README.md) | `reaction2ec` | Database lookup | CPU | Reaction2EC maps reaction SMILES or Rhea identifiers to EC numbers offline using local Rhea reaction tables and component-trigram similarity. |
| [EnzymeCAGE](enzymecage/README.md) | `enzymecage` | Local inference | CPU · GPU | EnzymeCAGE scores enzyme-reaction compatibility over precomputed GVP pocket, ESM-C, and DRFP feature bundles using a pretrained geometric model. |
| [Reaction2Enzyme](reaction2enzyme/README.md) | `reaction2enzyme` | Database lookup | CPU | Reaction2Enzyme retrieves UniProt enzyme accessions from reaction SMILES or Rhea IDs offline using local Rhea tables and component-trigram matching. |
| [RXNMapper](rxnmapper/README.md) | `rxnmapper` | Local inference | CPU · GPU | RXNMapper performs unsupervised atom-to-atom mapping on a reaction SMILES using an ALBERT Transformer and returns the mapped reaction and confidence. |
| [DRFP](drfp/README.md) | `drfp` | Local inference | CPU | DRFP computes an alignment-free binary differential reaction fingerprint from a single reaction SMILES with configurable width and radius options. |
| [RXNFP](rxnfp/README.md) | `rxnfp` | Local inference | CPU · GPU | RXNFP encodes a reaction SMILES into a 256-dimensional BERT fingerprint or returns ranked softmax reaction class scores over 50 classes. |
| [RDKit](rdkit/README.md) | `rdkit` | Local inference | CPU | RDKit parses a single inline SMILES or SDF record to compute its molecular formula, average molecular mass, and optional exact monoisotopic mass. |
