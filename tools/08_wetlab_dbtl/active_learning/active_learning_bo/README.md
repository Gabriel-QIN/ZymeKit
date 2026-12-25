# Active Learning BO

![Active Learning BO Banner](assets/banner.jpg)

**Active Learning BO** closes the enzyme Design-Build-Test-Learn (DBTL) loop by training uncertainty-aware surrogate models on assayed Round-$N$ variants and selecting diverse, mechanistically constrained Round-$(N+1)$ candidate plates. It fuses sequence representations—either physicochemical substitution descriptors (hydrophobicity, molecular weight, net charge at pH 7, helix propensity, and positional summary), precomputed protein language model embeddings, or optional local `ESM-2` mean-pooled hidden states—with dry-lab zero-shot scores and optional calibrated `consensus_weights` from `zero_shot_calibrator`.

Before surrogate evaluation, any already-assayed duplicates and candidates mutating protected `locked_positions` are strictly filtered out. Over standardized feature vectors, Active Learning BO fits either a `GaussianProcessRegressor` with a composite `ConstantKernel * Matern(nu=1.5) + WhiteKernel` covariance function (`gp`) or a 100-tree `RandomForestRegressor` (`rf`) to estimate posterior mean $\mu(x)$ and epistemic uncertainty $\sigma(x)$. Eligible candidates are scored by Upper Confidence Bound (`ucb`), Expected Improvement (`ei`, $\alpha_{\text{EI}}(x) = (\mu(x) - y_{\text{best}} - \xi)\Phi(Z) + \sigma(x)\phi(Z)$ with $\xi = 0.01$), pure exploitation (`pure_exploitation`), or 3-objective non-dominated Pareto ranking (`multi_objective_pareto`) across target stability, activity fold-change, and soluble expression fold-change; greedy Maximal Marginal Relevance (MMR) then selects a diverse batch using the maximum of cosine feature similarity and mutation-position Jaccard overlap:

$$\alpha_{\text{UCB}}(x) = \mu(x) + \beta\,\sigma(x), \qquad x_{t} = \arg\max_{x \in \mathcal{U} \setminus \mathcal{S}} \left[ \lambda\,\tilde{\alpha}(x) - (1 - \lambda)\max_{s \in \mathcal{S}} \mathrm{sim}(x, s) \right]$$

where $\tilde{\alpha}(x) \in [0, 1]$ is the min-max normalized acquisition score, $\mathcal{S}$ is the already-selected plate subset, and $\lambda = \text{mmr\_lambda}$ balances predicted utility against sequence and site diversity.

In practical enzyme engineering campaigns—such as GH11 xylanase thermostability optimization with catalytic nucleophile/acid-base locks (`Glu78`, `Glu172`) or PETase engineering protecting the catalytic triad (`Ser160`, `Asp206`, `His237`)—Active Learning BO converts small wet-lab panels and dry-lab priors into balanced 8-to-96-well DNA synthesis plates that preserve essential catalytic chemistry while avoiding redundant single-site clustering.

**In ZymeKit:** The standalone wrapper runs locally with NumPy and scikit-learn (plus optional local PyTorch and Transformers when `embedding_backend` uses local `ESM-2` checkpoints from `ACTIVE_LEARNING_BO_DATA` or `ESM2_DATA`). Under `--ndjson`, it streams structured lifecycle events (`VALIDATING`, `READY_TO_EXECUTE`, `EXECUTING`, `EVALUATING`, `SUCCEEDED_FULL`, and `FAILED` on CLI error); when `output_dir` or `--out` is provided, it writes `round_next_plate_recommendations.csv`, `results.json`, and `events.ndjson` (plus `response.json` under `--ndjson`). Requesting `embedding_backend="esm2"` without configured local weights never triggers remote downloads and fails honestly with `code="WEIGHTS_MISSING"` (`INVALID_INPUT` or `EXECUTION_FAILED` for schema or execution errors).

## Installation & Model Weights

- **Check environment:** `bash install.sh --check`
- **Install Python dependencies:** `bash install.sh` (installs `numpy>=1.24` and `scikit-learn>=1.3` from `requirements.txt`).
- **Optional local ESM-2 weights:** No model weights are required for the `physicochemical` backend or precomputed `embedding` vectors. To run local `ESM-2` embeddings (`embedding_backend="esm2"`, or `"auto"` when all variants include sequences), install `torch` and `transformers` and set `ACTIVE_LEARNING_BO_DATA` or `ESM2_DATA` to a local checkpoint directory containing `config.json` and `.pt`/`.safetensors` weights. Checkpoints are loaded strictly with `local_files_only=True`.

## Quickstart

Run via the unified ZymeKit CLI:

```bash
python zymekit.py verify active_learning_bo
python zymekit.py run active_learning_bo --example
python zymekit.py run active_learning_bo --file tools/08_wetlab_dbtl/active_learning/active_learning_bo/examples/request.json
```

Run standalone from this toolkit directory (with optional artifact directory and NDJSON streaming):

```bash
cd tools/08_wetlab_dbtl/active_learning/active_learning_bo
python api.py --file examples/request.json
python api.py --file examples/request.json --out ./out --ndjson
```

Programmatic Python execution:

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result["recommended_count"], result["excluded_catalytic_count"])
```

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `observed_variants` | `array<object>` | Yes | — | Assayed training variants ($\ge 4$ non-blank items) with `variant_id`, observed `target_metric`, and optional `mutations`, `sequence`, `embedding`, or `zero_shot_scores`. |
| `candidate_pool` | `array<object>` | Yes | — | Untested candidate pool ($\ge 1$ item) with `variant_id`, `mutations`, and optional `sequence`, `embedding`, or `zero_shot_scores`. |
| `target_metric` | `string` | No | `'delta_tm_celsius'` | Target measured property to optimize: `'delta_tm_celsius'`, `'tm_celsius'`, `'activity_fold_change'`, `'soluble_fold_change'`, or `'soluble_expression'`. |
| `surrogate_model` | `string` | No | `'gp'` | Surrogate regressor: `'gp'` (Gaussian Process) or `'rf'` (Ensemble Random Forest). |
| `acquisition` | `string` | No | `'ucb'` | Bayesian acquisition strategy: `'ucb'`, `'ei'`, `'pure_exploitation'`, or `'multi_objective_pareto'`. |
| `beta` | `number` | No | `1.5` | Exploration weight $\beta$ (`0.0` to `10.0`) for UCB acquisition. |
| `n_recommendations` | `integer` | No | `8` | Number of next-round plate recommendations to select (`1` to `96`). |
| `locked_positions` | `array<integer> \| null` | No | `null` | 1-based catalytic residue positions protected from mutation (e.g., `[78, 172]` for GH xylanase or `[160, 206, 237]` for PETase). |
| `mmr_lambda` | `number` | No | `0.7` | Trade-off between normalized acquisition score (`1.0`) and MMR diversity penalty (`0.0`). |
| `embedding_backend` | `string` | No | `'auto'` | Sequence embedding strategy: `'auto'`, `'physicochemical'`, or local `'esm2'`. |
| `consensus_weights` | `object \| null` | No | `null` | Optional `consensus_weights` mapping from `zero_shot_calibrator`. |
| `output_dir` | `string \| null` | No | `null` | Optional directory to write `round_next_plate_recommendations.csv`, `results.json`, and `events.ndjson`. |

| Output Field | Type | Description |
|---|---|---|
| `tool` | `string` | Fixed tool identifier (`'active_learning_bo'`). |
| `target_metric` | `string` | Target property optimized by the surrogate model. |
| `surrogate_model` | `string` | Surrogate model used (`'gp'` or `'rf'`). |
| `acquisition` | `string` | Acquisition strategy applied. |
| `embedding_backend_used` | `string` | Resolved representation backend (`'precomputed_plm'`, `'esm2_local'`, or `'physicochemical_zeroshot'`). |
| `observed_count` | `integer` | Count of valid non-blank observed variants used for surrogate training. |
| `candidate_pool_count` | `integer` | Total candidate records provided in `candidate_pool`. |
| `catalytic_locked_positions` | `array<integer>` | Sorted 1-based catalytic positions protected during candidate screening. |
| `excluded_catalytic_count` | `integer` | Number of candidates rejected for mutating locked catalytic residues. |
| `excluded_catalytic_candidates` | `array<object>` | Detailed rejection entries (`variant_id`, `mutations`, `violated_positions`, `reason`). |
| `recommended_count` | `integer` | Number of variants selected for the next experimental plate. |
| `recommendations` | `array<object>` | Ranked next-round recommendations (`plate_rank`, `variant_id`, `mutations`, `gp_mean_mu`, `gp_uncertainty_sigma`, `acquisition_score`, `pareto_front`, `catalytic_lock_passed`, `selected`). |
| `all_candidates_scored` | `array<object>` | Surrogate predictions and selection flags across all eligible candidates. |
| `lifecycle_events` | `array<object>` | Ordered stage telemetry records (`event`, `tool`, `stage`, `detail`, `ts`). |

## Limitations & Troubleshooting

- **Minimum training & candidate data:** Requires at least 4 valid non-blank observed variants and at least 1 eligible candidate remaining after duplicate and catalytic-lock filtering.
- **Missing ESM-2 weights:** Forcing `embedding_backend="esm2"` without `ACTIVE_LEARNING_BO_DATA` or `ESM2_DATA` pointing to a valid local checkpoint directory returns `ok=False` with `code="WEIGHTS_MISSING"`.
- **Multi-objective Pareto prerequisites:** Secondary surrogates for `activity_fold_change` and `soluble_fold_change` are fit when at least 4 observed variants report those fields; otherwise candidate-level `activity_prior` or `solubility_prior` (default `0.0`) are used.

## Sources & Citation

**Source**:
- https://github.com/Gabriel-QIN/ZymeKit
- https://scikit-learn.org/stable/modules/gaussian_process.html

**License**: Apache-2.0

**Citation**:
```bibtex
@article{srinivas2012information,
  title = {Information-Theoretic Regret Bounds for Gaussian Process Optimization in the Bandit Setting},
  author = {Srinivas, Niranjan and Krause, Andreas and Kakade, Sham M. and Seeger, Matthias W.},
  journal = {IEEE Transactions on Information Theory},
  year = {2012},
  volume = {58},
  number = {5},
  pages = {3250--3265},
  doi = {10.1109/TIT.2011.2182033}
}

@article{romero2013navigating,
  title = {Navigating the protein fitness landscape with Gaussian processes},
  author = {Romero, Philip A. and Krause, Andreas and Arnold, Frances H.},
  journal = {Proceedings of the National Academy of Sciences},
  year = {2013},
  volume = {110},
  number = {3},
  pages = {E193--E201},
  doi = {10.1073/pnas.1215251110}
}

@inproceedings{carbonell1998use,
  title = {The Use of MMR, Diversity-Based Reranking for Reordering Documents and Producing Summaries},
  author = {Carbonell, Jaime and Goldstein, Jade},
  booktitle = {Proceedings of the 21st Annual International ACM SIGIR Conference on Research and Development in Information Retrieval (SIGIR '98)},
  year = {1998},
  pages = {335--336},
  doi = {10.1145/290941.291025}
}
```
