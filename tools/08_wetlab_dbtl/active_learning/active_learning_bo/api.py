"""Standalone PLM-embedding + Bayesian Optimization active learning recommender."""

from __future__ import annotations

import argparse
import csv
import datetime as _dt
import json
import math
import os
import re
import sys
from pathlib import Path
from typing import Any

TOOL_DIR = Path(__file__).resolve().parent
_TOOL_KEY = "active_learning_bo"
_MUT_RE = re.compile(r"^([ACDEFGHIKLMNPQRSTVWY])(\d{1,5})([ACDEFGHIKLMNPQRSTVWY])$")

# Normalized Kyte-Doolittle hydrophobicity, normalized molecular weight, net charge pH 7, helix propensity
_AA_PROP: dict[str, tuple[float, float, float, float]] = {
    "A": (0.70, 0.11, 0.0, 1.42), "C": (0.78, 0.36, 0.0, 0.70), "D": (0.11, 0.44, -1.0, 1.01),
    "E": (0.11, 0.55, -1.0, 1.51), "F": (0.81, 0.69, 0.0, 1.13), "G": (0.46, 0.00, 0.0, 0.57),
    "H": (0.14, 0.61, 0.1, 1.00), "I": (1.00, 0.43, 0.0, 1.08), "K": (0.07, 0.55, 1.0, 1.16),
    "L": (0.92, 0.43, 0.0, 1.21), "M": (0.71, 0.57, 0.0, 1.45), "N": (0.11, 0.44, 0.0, 0.67),
    "P": (0.32, 0.31, 0.0, 0.57), "Q": (0.11, 0.54, 0.0, 1.11), "R": (0.00, 0.76, 1.0, 0.98),
    "S": (0.41, 0.23, 0.0, 0.77), "T": (0.42, 0.34, 0.0, 0.83), "V": (0.97, 0.32, 0.0, 1.06),
    "W": (0.40, 1.00, 0.0, 1.08), "Y": (0.36, 0.82, 0.0, 0.69),
}


def _emit_event(events: list[dict[str, Any]], stage: str, detail: str, stream_ndjson: bool = False) -> None:
    ev = {
        "event": "STAGE",
        "tool": _TOOL_KEY,
        "stage": stage,
        "detail": detail,
        "ts": _dt.datetime.now(_dt.timezone.utc).isoformat(),
    }
    events.append(ev)
    if stream_ndjson:
        print(json.dumps(ev, allow_nan=False), flush=True)


def _norm_cdf(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def _norm_pdf(x: float) -> float:
    return math.exp(-0.5 * x * x) / math.sqrt(2.0 * math.pi)


def _parse_mutations(val: Any) -> list[str]:
    if val is None:
        return []
    if isinstance(val, list):
        return [str(x).strip().upper() for x in val if str(x).strip()]
    s = str(val).strip()
    if not s or s.upper() in {"WT", "NONE", "NA", "-"}:
        return []
    return [t.strip().upper() for t in re.split(r"[,;/+\s]+", s) if t.strip()]


def _extract_positions(muts: list[str]) -> set[int]:
    pos: set[int] = set()
    for m in muts:
        match = _MUT_RE.fullmatch(m)
        if match:
            pos.add(int(match.group(2)))
    return pos


def _resolve_esm2_dir() -> Path | None:
    for env_key in ("ACTIVE_LEARNING_BO_DATA", "ESM2_DATA"):
        raw = os.environ.get(env_key, "").strip()
        if raw and Path(raw).is_dir():
            p = Path(raw)
            if (p / "config.json").is_file() or any(p.glob("*.pt")) or any(p.glob("*.safetensors")):
                return p
    return None


def _featurize_variants(
    items: list[dict[str, Any]],
    score_keys: list[str],
    consensus_weights: dict[str, Any] | None,
    embedding_backend: str,
) -> tuple[Any, str]:
    import numpy as np

    backend_used = "physicochemical_zeroshot"
    esm_vecs: dict[str, list[float]] = {}
    all_have_pre = all(isinstance(it.get("embedding"), list) and len(it["embedding"]) > 0 for it in items)
    if all_have_pre:
        backend_used = "precomputed_plm"
    elif embedding_backend == "esm2" or (embedding_backend == "auto" and all(isinstance(it.get("sequence"), str) and len(it["sequence"]) >= 10 for it in items) and _resolve_esm2_dir() is not None):
        esm_dir = _resolve_esm2_dir()
        if esm_dir is None:
            raise RuntimeError("WEIGHTS_MISSING: ESM-2 weights directory not configured in ACTIVE_LEARNING_BO_DATA or ESM2_DATA.")
        if all(isinstance(it.get("sequence"), str) and len(it["sequence"]) >= 10 for it in items):
            import torch
            from transformers import AutoModel, AutoTokenizer

            tok = AutoTokenizer.from_pretrained(str(esm_dir), local_files_only=True)
            mod = AutoModel.from_pretrained(str(esm_dir), local_files_only=True).eval()
            with torch.no_grad():
                for it in items:
                    seq = re.sub(r"\s+", "", str(it["sequence"])).upper()
                    enc = tok(seq, return_tensors="pt", truncation=True, max_length=1022)
                    out = mod(**enc).last_hidden_state[0, 1:-1, :].mean(dim=0).cpu().numpy().tolist()
                    esm_vecs[str(it["variant_id"])] = [float(x) for x in out[:32]]
            backend_used = "esm2_local"

    feats: list[list[float]] = []
    for it in items:
        vid = str(it["variant_id"])
        vec: list[float] = []
        if vid in esm_vecs:
            vec.extend(esm_vecs[vid])
        elif isinstance(it.get("embedding"), list) and it["embedding"]:
            vec.extend(float(x) for x in it["embedding"][:64])
        else:
            muts = _parse_mutations(it.get("mutations"))
            seq = str(it.get("sequence") or "").upper()
            d_hydro = 0.0
            d_mw = 0.0
            d_chg = 0.0
            d_hel = 0.0
            pos_mean = 0.0
            for m in muts:
                match = _MUT_RE.fullmatch(m)
                if match:
                    wt_a, p_s, mut_a = match.groups()
                    p0 = _AA_PROP.get(wt_a, (0.5, 0.5, 0.0, 1.0))
                    p1 = _AA_PROP.get(mut_a, (0.5, 0.5, 0.0, 1.0))
                    d_hydro += p1[0] - p0[0]
                    d_mw += p1[1] - p0[1]
                    d_chg += p1[2] - p0[2]
                    d_hel += p1[3] - p0[3]
                    pos_mean += int(p_s) / 300.0
            n_m = float(len(muts))
            pos_mean = pos_mean / max(1.0, n_m)
            seq_hydro = sum(_AA_PROP.get(c, (0.5, 0.5, 0.0, 1.0))[0] for c in seq) / max(1, len(seq)) if seq else 0.5
            vec.extend([n_m, d_hydro, d_mw, d_chg, d_hel, pos_mean, seq_hydro])

        zmap = it.get("zero_shot_scores") or {}
        cal_sum = 0.0
        for sk in score_keys:
            sv = float(zmap.get(sk, 0.0)) if isinstance(zmap, dict) else 0.0
            vec.append(sv)
            if consensus_weights and sk in consensus_weights:
                w = float(consensus_weights[sk].get("standardized_weight", 0.0)) if isinstance(consensus_weights[sk], dict) else float(consensus_weights[sk])
                cal_sum += w * sv
        vec.append(cal_sum)
        feats.append(vec)

    return np.array(feats, dtype=float), backend_used


def _pareto_ranks(objectives: list[tuple[float, float, float]]) -> list[int]:
    """Compute 1-based non-dominated Pareto front ranks (higher is better for all 3 objectives)."""
    n = len(objectives)
    remaining = set(range(n))
    ranks = [n] * n
    cur_rank = 1
    while remaining:
        front: list[int] = []
        rem_list = sorted(remaining)
        for i in rem_list:
            oi = objectives[i]
            dominated = False
            for j in rem_list:
                if i == j:
                    continue
                oj = objectives[j]
                if all(oj[d] >= oi[d] for d in range(3)) and any(oj[d] > oi[d] for d in range(3)):
                    dominated = True
                    break
            if not dominated:
                front.append(i)
        for i in front:
            ranks[i] = cur_rank
            remaining.remove(i)
        cur_rank += 1
    return ranks


def run(
    observed_variants: list[dict[str, Any]],
    candidate_pool: list[dict[str, Any]],
    target_metric: str = "delta_tm_celsius",
    surrogate_model: str = "gp",
    acquisition: str = "ucb",
    beta: float = 1.5,
    n_recommendations: int = 8,
    locked_positions: list[int] | None = None,
    mmr_lambda: float = 0.7,
    embedding_backend: str = "auto",
    consensus_weights: dict[str, Any] | None = None,
    output_dir: str | None = None,
    _stream_ndjson: bool = False,
) -> dict[str, Any]:
    """Train GP or Ensemble RF surrogate on assayed variants and select diverse next-round plate recommendations."""
    import numpy as np
    from sklearn.ensemble import RandomForestRegressor
    from sklearn.gaussian_process import GaussianProcessRegressor
    from sklearn.gaussian_process.kernels import ConstantKernel, Matern, WhiteKernel
    from sklearn.preprocessing import StandardScaler

    events: list[dict[str, Any]] = []
    _emit_event(events, "VALIDATING", "Validating observed panel, candidate pool, and catalytic site lock.", _stream_ndjson)

    if surrogate_model not in {"gp", "rf"}:
        raise ValueError("surrogate_model must be 'gp' or 'rf'.")
    if acquisition not in {"ucb", "ei", "pure_exploitation", "multi_objective_pareto"}:
        raise ValueError("acquisition must be 'ucb', 'ei', 'pure_exploitation', or 'multi_objective_pareto'.")
    if embedding_backend not in {"auto", "physicochemical", "esm2"}:
        raise ValueError("embedding_backend must be 'auto', 'physicochemical', or 'esm2'.")
    if not isinstance(observed_variants, list) or len(observed_variants) < 4:
        raise ValueError("observed_variants must contain at least 4 assayed variants.")
    if not isinstance(candidate_pool, list) or len(candidate_pool) < 1:
        raise ValueError("candidate_pool must contain at least 1 candidate variant.")
    if type(n_recommendations) is not int or not 1 <= n_recommendations <= 96:
        raise ValueError("n_recommendations must be between 1 and 96.")

    obs_clean: list[dict[str, Any]] = []
    for r in observed_variants:
        if r.get("control_role") == "blank":
            continue
        if r.get(target_metric) is None or not math.isfinite(float(r[target_metric])):
            continue
        obs_clean.append(dict(r))
    if len(obs_clean) < 4:
        raise ValueError(f"Need at least 4 observed variants with '{target_metric}'.")

    locked_set = {int(p) for p in (locked_positions or [])}
    excluded_catalytic: list[dict[str, Any]] = []
    eligible_pool: list[dict[str, Any]] = []
    observed_ids = {str(r["variant_id"]) for r in obs_clean}

    for cand in candidate_pool:
        vid = str(cand.get("variant_id") or "").strip()
        if not vid:
            raise ValueError("Every candidate in candidate_pool requires variant_id.")
        if vid in observed_ids:
            continue
        muts = _parse_mutations(cand.get("mutations"))
        pos_hit = sorted(locked_set & _extract_positions(muts))
        if pos_hit:
            excluded_catalytic.append(
                {
                    "variant_id": vid,
                    "mutations": muts,
                    "violated_positions": pos_hit,
                    "reason": f"Mutates locked catalytic position(s): {pos_hit}",
                }
            )
        else:
            c_copy = dict(cand)
            c_copy["mutations"] = muts
            eligible_pool.append(c_copy)

    if not eligible_pool:
        raise ValueError("No eligible candidates remain after catalytic lock and duplicate filtering.")

    score_keys_set: set[str] = set()
    for it in obs_clean + eligible_pool:
        if isinstance(it.get("zero_shot_scores"), dict):
            score_keys_set.update(str(k) for k in it["zero_shot_scores"].keys())
    score_keys = sorted(score_keys_set)

    _emit_event(events, "READY_TO_EXECUTE", f"Featurizing {len(obs_clean)} observed + {len(eligible_pool)} eligible candidates.", _stream_ndjson)
    _emit_event(events, "EXECUTING", f"Fitting {surrogate_model.upper()} surrogate and evaluating {acquisition} acquisition.", _stream_ndjson)

    all_items = obs_clean + eligible_pool
    X_all, backend_used = _featurize_variants(all_items, score_keys, consensus_weights, embedding_backend)
    X_obs = X_all[: len(obs_clean)]
    X_cand = X_all[len(obs_clean) :]

    y_obs = np.array([float(r[target_metric]) for r in obs_clean], dtype=float)
    y_best = float(np.max(y_obs))

    scaler = StandardScaler()
    X_obs_s = scaler.fit_transform(X_obs)
    X_cand_s = scaler.transform(X_cand)

    def _fit_predict(X_tr: Any, y_tr: Any, X_te: Any) -> tuple[Any, Any]:
        if surrogate_model == "gp":
            kernel = ConstantKernel(1.0, (1e-2, 1e2)) * Matern(length_scale=1.0, nu=1.5) + WhiteKernel(noise_level=0.1, noise_level_bounds=(1e-4, 10.0))
            gp = GaussianProcessRegressor(kernel=kernel, normalize_y=True, n_restarts_optimizer=2, random_state=42)
            gp.fit(X_tr, y_tr)
            mu, sigma = gp.predict(X_te, return_std=True)
            return mu, np.maximum(sigma, 1e-6)
        rf = RandomForestRegressor(n_estimators=100, random_state=42, min_samples_leaf=2)
        rf.fit(X_tr, y_tr)
        tree_preds = np.stack([est.predict(X_te) for est in rf.estimators_], axis=0)
        return np.mean(tree_preds, axis=0), np.maximum(np.std(tree_preds, axis=0), 1e-6)

    mu_arr, sigma_arr = _fit_predict(X_obs_s, y_obs, X_cand_s)

    # Secondary models when multi_objective_pareto requested
    act_mu = None
    sol_mu = None
    if acquisition == "multi_objective_pareto":
        act_rows = [(i, float(r["activity_fold_change"])) for i, r in enumerate(obs_clean) if r.get("activity_fold_change") is not None]
        sol_rows = [(i, float(r["soluble_fold_change"])) for i, r in enumerate(obs_clean) if r.get("soluble_fold_change") is not None]
        if len(act_rows) >= 4:
            act_mu, _ = _fit_predict(X_obs_s[[i for i, _ in act_rows]], np.array([v for _, v in act_rows]), X_cand_s)
        if len(sol_rows) >= 4:
            sol_mu, _ = _fit_predict(X_obs_s[[i for i, _ in sol_rows]], np.array([v for _, v in sol_rows]), X_cand_s)

    acq_scores: list[float] = []
    for i in range(len(eligible_pool)):
        mu = float(mu_arr[i])
        sig = float(sigma_arr[i])
        if acquisition == "ucb":
            acq_scores.append(mu + float(beta) * sig)
        elif acquisition == "pure_exploitation":
            acq_scores.append(mu)
        elif acquisition == "ei":
            imp = mu - y_best - 0.01
            z = imp / sig
            ei = imp * _norm_cdf(z) + sig * _norm_pdf(z)
            acq_scores.append(max(0.0, ei))
        else:
            # Will combine Pareto rank + UCB tie-break
            acq_scores.append(mu + 0.5 * float(beta) * sig)

    pareto_ranks: list[int] | None = None
    if acquisition == "multi_objective_pareto":
        objs: list[tuple[float, float, float]] = []
        for i in range(len(eligible_pool)):
            t_val = float(mu_arr[i])
            a_val = float(act_mu[i]) if act_mu is not None else float(eligible_pool[i].get("activity_prior", 0.0))
            s_val = float(sol_mu[i]) if sol_mu is not None else float(eligible_pool[i].get("solubility_prior", 0.0))
            objs.append((t_val, a_val, s_val))
        pareto_ranks = _pareto_ranks(objs)
        for i, pr in enumerate(pareto_ranks):
            acq_scores[i] = float(-pr * 100.0) + acq_scores[i]

    _emit_event(events, "EVALUATING", "Applying MMR sequence-cluster diversity constraint to select next plate.", _stream_ndjson)

    # MMR diversity selection over normalized acquisition score & mutation-site/feature similarity
    acq_min, acq_max = min(acq_scores), max(acq_scores)
    acq_span = max(1e-9, acq_max - acq_min)
    norms = np.linalg.norm(X_cand_s, axis=1, keepdims=True)
    norms[norms < 1e-9] = 1.0
    X_unit = X_cand_s / norms

    pos_sets = [_extract_positions(c["mutations"]) for c in eligible_pool]
    selected_idx: list[int] = []
    remaining = list(range(len(eligible_pool)))
    target_n = min(n_recommendations, len(eligible_pool))

    while len(selected_idx) < target_n and remaining:
        best_i = remaining[0]
        best_mmr = -1e18
        for idx in remaining:
            rel = (acq_scores[idx] - acq_min) / acq_span
            if not selected_idx:
                sim = 0.0
            else:
                cos_sim = float(np.max(X_unit[idx] @ X_unit[selected_idx].T))
                jacc_sim = 0.0
                if pos_sets[idx]:
                    for sj in selected_idx:
                        if pos_sets[sj]:
                            jacc_sim = max(jacc_sim, len(pos_sets[idx] & pos_sets[sj]) / len(pos_sets[idx] | pos_sets[sj]))
                sim = max(cos_sim, jacc_sim)
            score_mmr = float(mmr_lambda) * rel - (1.0 - float(mmr_lambda)) * sim
            if score_mmr > best_mmr:
                best_mmr = score_mmr
                best_i = idx
        selected_idx.append(best_i)
        remaining.remove(best_i)

    recommendations: list[dict[str, Any]] = []
    for rank, idx in enumerate(selected_idx, start=1):
        cand = eligible_pool[idx]
        recommendations.append(
            {
                "plate_rank": rank,
                "variant_id": cand["variant_id"],
                "mutations": cand["mutations"],
                "gp_mean_mu": round(float(mu_arr[idx]), 4),
                "gp_uncertainty_sigma": round(float(sigma_arr[idx]), 4),
                "acquisition_score": round(float(acq_scores[idx]), 4),
                "pareto_front": pareto_ranks[idx] if pareto_ranks else None,
                "catalytic_lock_passed": True,
                "selected": True,
            }
        )

    all_candidates_scored = [
        {
            "variant_id": eligible_pool[i]["variant_id"],
            "mutations": eligible_pool[i]["mutations"],
            "gp_mean_mu": round(float(mu_arr[i]), 4),
            "gp_uncertainty_sigma": round(float(sigma_arr[i]), 4),
            "acquisition_score": round(float(acq_scores[i]), 4),
            "selected": i in selected_idx,
        }
        for i in range(len(eligible_pool))
    ]

    result: dict[str, Any] = {
        "tool": _TOOL_KEY,
        "target_metric": target_metric,
        "surrogate_model": surrogate_model,
        "acquisition": acquisition,
        "embedding_backend_used": backend_used,
        "observed_count": len(obs_clean),
        "candidate_pool_count": len(candidate_pool),
        "catalytic_locked_positions": sorted(locked_set),
        "excluded_catalytic_count": len(excluded_catalytic),
        "excluded_catalytic_candidates": excluded_catalytic,
        "recommended_count": len(recommendations),
        "recommendations": recommendations,
        "all_candidates_scored": all_candidates_scored,
        "lifecycle_events": events,
    }

    _emit_event(
        events,
        "SUCCEEDED_FULL",
        f"Selected {len(recommendations)} diverse next-round variants ({len(excluded_catalytic)} blocked by catalytic lock).",
        _stream_ndjson,
    )

    if output_dir is not None:
        out_path = Path(output_dir).expanduser().resolve()
        out_path.mkdir(parents=True, exist_ok=True)
        with (out_path / "round_next_plate_recommendations.csv").open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(
                handle,
                fieldnames=[
                    "plate_rank",
                    "variant_id",
                    "mutations",
                    "gp_mean_mu",
                    "gp_uncertainty_sigma",
                    "acquisition_score",
                    "pareto_front",
                    "catalytic_lock_passed",
                ],
            )
            writer.writeheader()
            for rec in recommendations:
                row_copy = dict(rec)
                row_copy["mutations"] = ";".join(rec["mutations"])
                row_copy.pop("selected", None)
                writer.writerow(row_copy)
        (out_path / "results.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")
        (out_path / "events.ndjson").write_text("\n".join(json.dumps(e, allow_nan=False) for e in events) + "\n", encoding="utf-8")

    return result


def call(**kwargs: Any) -> dict[str, Any]:
    try:
        return {"ok": True, "tool": _TOOL_KEY, "result": run(**kwargs)}
    except RuntimeError as exc:
        msg = str(exc)
        code = "WEIGHTS_MISSING" if "WEIGHTS_MISSING" in msg else "EXECUTION_FAILED"
        return {"ok": False, "tool": _TOOL_KEY, "code": code, "error": msg}
    except (ValueError, FileNotFoundError, TypeError) as exc:
        return {"ok": False, "tool": _TOOL_KEY, "code": "INVALID_INPUT", "error": str(exc)}


def _main() -> None:
    parser = argparse.ArgumentParser(description="ZymeKit active_learning_bo CLI")
    parser.add_argument("--file", dest="file_path")
    parser.add_argument("--out", dest="out_dir")
    parser.add_argument("--ndjson", action="store_true")
    args, _ = parser.parse_known_args()
    try:
        if args.file_path:
            payload = json.loads(Path(args.file_path).read_text(encoding="utf-8"))
        elif not sys.stdin.isatty():
            payload = json.load(sys.stdin)
        else:
            raise ValueError("Provide JSON input via --file or stdin.")
        if not isinstance(payload, dict):
            raise TypeError("Expected a JSON object.")
        if args.out_dir and "output_dir" not in payload:
            payload["output_dir"] = args.out_dir
        if args.ndjson:
            payload["_stream_ndjson"] = True
        response = call(**payload)
    except (TypeError, ValueError, OSError, RecursionError) as exc:
        response = {"ok": False, "tool": _TOOL_KEY, "code": "INVALID_INPUT", "error": str(exc)}
        if args.ndjson:
            print(json.dumps({"event": "STAGE", "tool": _TOOL_KEY, "stage": "FAILED", "detail": str(exc)}), flush=True)
    if args.ndjson:
        if args.out_dir:
            out_path = Path(args.out_dir).expanduser().resolve()
            out_path.mkdir(parents=True, exist_ok=True)
            (out_path / "response.json").write_text(json.dumps(response, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    else:
        print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)


if __name__ == "__main__":
    _main()
