# ZymeKit Core Skills Library

Categorized, reusable agent skills serving as core scientific and engineering knowledge for **ZymeKit** and **ZymeScientist**.

All skills follow the standard `SKILL.md` format (YAML frontmatter `name` + `description` + concise actionable playbooks and copy-pasteable commands) and are symlinked into both `~/.gemini/config/skills/` and `ZymeSci_Agent_dev/skills/`.

## Categories

### 1. Literature & Preprint Search (`01_literature_and_search/`)
| Skill | Purpose |
| --- | --- |
| [`bio-literature-search`](01_literature_and_search/bio-literature-search/SKILL.md) | Live bioRxiv/medRxiv, PubMed, Europe PMC, Semantic Scholar & OpenAlex retrieval, citation graphs, and anti-hallucination DOI/metric verification. |

### 2. Databases & Structural Retrieval (`02_databases_and_retrieval/`)
| Skill | Purpose |
| --- | --- |
| [`uniprot-pdb-retrieval`](02_databases_and_retrieval/uniprot-pdb-retrieval/SKILL.md) | CLI/API retrieval from UniProtKB, RCSB PDB, AlphaFold DB, and the local 26-database ZymeKit MCP registry, including residue-numbering hygiene. |

### 3. Visualization & Publication Plotting (`03_visualization_and_plotting/`)
| Skill | Purpose |
| --- | --- |
| [`pymol-chimerax-rendering`](03_visualization_and_plotting/pymol-chimerax-rendering/SKILL.md) | Reproducible PyMOL (`.pml`) & UCSF ChimeraX (`.cxc`) ray-traced 3D active-site rendering, catalytic triad sticks, H-bond dashes, and pLDDT coloring. |
| [`nature-figure`](03_visualization_and_plotting/nature-figure/SKILL.md) | Manuscript-grade scientific figures in Python/R aligned with CNS submission standards. |
| [`scientific-plotting-python-r`](03_visualization_and_plotting/scientific-plotting-python-r/SKILL.md) | Multi-panel Matplotlib/Seaborn/ggplot2 plotting with tight scaling, label repulsion, and vector exports. |
| [`protein-structure-plotting`](03_visualization_and_plotting/protein-structure-plotting/SKILL.md) | PyMOL multi-candidate comparisons + Biotite 2D pLDDT and Cα–Cα contact-map diagnostics. |
| [`msa-sequence-logo-plotting`](03_visualization_and_plotting/msa-sequence-logo-plotting/SKILL.md) | Multiple Sequence Alignment (MSA), Shannon-entropy sequence logos (bits), and conservation tracks. |
| [`phylogenetics-evolution-plotting`](03_visualization_and_plotting/phylogenetics-evolution-plotting/SKILL.md) | Rectangular/radial phylogenetic trees, trait heatmaps, bootstrap markers, and SSN/ASR figures. |

### 4. Compute, Clusters & Environments (`04_compute_and_environments/`)
| Skill | Purpose |
| --- | --- |
| [`slurm-conda-ops`](04_compute_and_environments/slurm-conda-ops/SKILL.md) | Local multi-GPU & Slurm queue monitoring, OOM/`GLIBCXX`/CUDA log triage, and isolated Conda/Mamba environment lifecycle management. |

### 5. Scientific Rigor & Research Writing (`05_scientific_rigor_and_writing/`)
| Skill | Purpose |
| --- | --- |
| [`scientific-pipeline-auditor`](05_scientific_rigor_and_writing/scientific-pipeline-auditor/SKILL.md) | Mandatory audit for sequence deduplication/leakage, silent `try-except` swallowing, mock/placeholder data, statistical test validity, and reproducibility. |
| [`rebuttal-response-writer`](05_scientific_rigor_and_writing/rebuttal-response-writer/SKILL.md) | CNS peer-review rebuttal workflow: atomic comment decomposition, wet-lab vs computational triage, dignified non-sycophantic point-by-point responses. |
| [`research-progress-brief`](05_scientific_rigor_and_writing/research-progress-brief/SKILL.md) | High-density weekly brief and lab-meeting PPT outline distiller (`Core Conclusions -> Key Metrics -> Blockers & Next-Week Plan`). |

### 6. Tool Release & MCP Engineering (`06_tool_release_and_mcp/`)
| Skill | Purpose |
| --- | --- |
| [`bio-tool-release-manager`](06_tool_release_and_mcp/bio-tool-release-manager/SKILL.md) | Standardized README, API/MCP schema sync, secret/private-path audit, semantic versioning, changelog, and GitHub release notes. |

## Related ZymeScientist Workflow Skills

Core end-to-end enzyme engineering workflow skills remain maintained under [`../../skills/`](../../skills/):
- `zymescientist-database-selection`
- `zymescientist-enzyme-mining`
- `zymescientist-function-prediction`
- `zymescientist-local-tools`
- `zymescientist-mutation-prediction`
- `zymescientist-sequence-redesign`
- `zymescientist-structure-prediction`
- `zymescientist-workflow-planning`
