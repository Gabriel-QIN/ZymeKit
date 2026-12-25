"""Standalone zero-shot dry-lab vs wet-lab calibration and epistasis auditor."""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import math
import statistics
import sys
from pathlib import Path
from typing import Any

TOOL_DIR = Path(__file__).resolve().parent
_TOOL_KEY = "zero_shot_calibrator"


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


def _resolve_path(raw: str) -> Path:
    cand = Path(raw).expanduser()
    if cand.is_file():
        return cand.resolve()
    if not cand.is_absolute():
        rel = TOOL_DIR / cand
        if rel.is_file():
            return rel.resolve()
    raise FileNotFoundError(f"Normalized assay file not found: {raw}")


def _extract_records(
    assay_records: list[dict[str, Any]] | None,
    normalized_assay_path: str | None,
) -> list[dict[str, Any]]:
    if assay_records is not None and normalized_assay_path is not None:
        raise ValueError("Provide either 'assay_records' or 'normalized_assay_path', not both.")
    if assay_records is not None:
        if not isinstance(assay_records, list) or not assay_records:
            raise ValueError("assay_records must be a non-empty list.")
        return [dict(r) for r in assay_records]
    if normalized_assay_path is not None:
        p = _resolve_path(normalized_assay_path)
        data = json.loads(p.read_text(encoding="utf-8"))
        if isinstance(data, dict) and isinstance(data.get("normalized_records"), list):
            return [dict(r) for r in data["normalized_records"]]
        if isinstance(data, list):
            return [dict(r) for r in data]
        raise ValueError("normalized_assay_path JSON must contain 'normalized_records' or a list.")
    raise ValueError("Provide either 'assay_records' or 'normalized_assay_path'.")


def run(
    assay_records: list[dict[str, Any]] | None = None,
    normalized_assay_path: str | None = None,
    drylab_scores: dict[str, dict[str, float]] | None = None,
    target_metric: str = "delta_tm_celsius",
    regression_method: str = "ridge",
    top_k: int = 5,
    cv_folds: int = 5,
    higher_is_better_tools: dict[str, bool] | None = None,
    output_dir: str | None = None,
    _stream_ndjson: bool = False,
) -> dict[str, Any]:
    """Benchmark zero-shot predictors against wet-lab assays, fit calibrated consensus weights, and audit epistasis."""
    import numpy as np
    from scipy.stats import pearsonr, spearmanr
    from sklearn.linear_model import LogisticRegression, RidgeCV
    from sklearn.model_selection import KFold, StratifiedKFold
    from sklearn.preprocessing import StandardScaler
    from sklearn.svm import LinearSVR

    events: list[dict[str, Any]] = []
    _emit_event(events, "VALIDATING", "Validating assay records, dry-lab scores, and regression configuration.", _stream_ndjson)

    if target_metric not in {"delta_tm_celsius", "tm_celsius", "activity_fold_change", "soluble_fold_change", "soluble_expression"}:
        raise ValueError(f"Unsupported target_metric: {target_metric}")
    if regression_method not in {"ridge", "rank_svm", "logistic"}:
        raise ValueError("regression_method must be 'ridge', 'rank_svm', or 'logistic'.")
    if type(top_k) is not int or not 1 <= top_k <= 50:
        raise ValueError("top_k must be an integer between 1 and 50.")
    if type(cv_folds) is not int or not 2 <= cv_folds <= 10:
        raise ValueError("cv_folds must be an integer between 2 and 10.")

    rows = _extract_records(assay_records, normalized_assay_path)
    valid_rows = [
        r for r in rows
        if r.get("control_role") != "blank" and r.get(target_metric) is not None and math.isfinite(float(r[target_metric]))
    ]
    if len(valid_rows) < 6:
        raise ValueError(f"Need at least 6 non-blank variants with finite '{target_metric}', got {len(valid_rows)}.")

    # Collect per-variant zero-shot predictions from either explicit drylab_scores or embedded 'zero_shot_scores'
    per_var_scores: dict[str, dict[str, float]] = {}
    tool_names_set: set[str] = set()
    for r in valid_rows:
        vid = str(r["variant_id"])
        combined: dict[str, float] = {}
        embedded = r.get("zero_shot_scores")
        if isinstance(embedded, dict):
            for tk, tv in embedded.items():
                if tv is not None and math.isfinite(float(tv)):
                    combined[str(tk)] = float(tv)
        if drylab_scores and vid in drylab_scores and isinstance(drylab_scores[vid], dict):
            for tk, tv in drylab_scores[vid].items():
                if tv is not None and math.isfinite(float(tv)):
                    combined[str(tk)] = float(tv)
        per_var_scores[vid] = combined
        tool_names_set.update(combined.keys())

    tool_names = sorted(tool_names_set)
    if not tool_names:
        raise ValueError("No dry-lab zero-shot tool scores found in drylab_scores or record['zero_shot_scores'].")

    _emit_event(events, "READY_TO_EXECUTE", f"Aligned {len(valid_rows)} variants across {len(tool_names)} zero-shot predictors.", _stream_ndjson)
    _emit_event(events, "EXECUTING", f"Running {regression_method} {cv_folds}-fold CV calibration and computing per-tool metrics.", _stream_ndjson)

    y_vals = np.array([float(r[target_metric]) for r in valid_rows], dtype=float)
    vids = [str(r["variant_id"]) for r in valid_rows]
    k_eff = min(top_k, len(valid_rows))
    true_top_idx = set(np.argsort(-y_vals)[:k_eff].tolist())

    # Impute missing tool score cleanly with column median only if sparse; check full presence first
    X_raw = np.zeros((len(valid_rows), len(tool_names)), dtype=float)
    for j, tname in enumerate(tool_names):
        col_vals = [per_var_scores[vid][tname] for vid in vids if tname in per_var_scores[vid]]
        if not col_vals:
            raise ValueError(f"Predictor '{tname}' has no values.")
        med = float(statistics.median(col_vals))
        for i, vid in enumerate(vids):
            X_raw[i, j] = per_var_scores[vid].get(tname, med)

    # Polarity orientation: if higher_is_better_tools provided, respect it; otherwise note SaProtDG / ThermoMPNN (ddG lower=better)
    default_lower_better = {"saprotdg", "thermompnn", "foldx"}
    X_oriented = X_raw.copy()
    tool_metrics: list[dict[str, Any]] = []
    for j, tname in enumerate(tool_names):
        col = X_raw[:, j]
        if higher_is_better_tools and tname in higher_is_better_tools:
            orient = 1.0 if higher_is_better_tools[tname] else -1.0
        elif tname.lower() in default_lower_better:
            orient = -1.0
        else:
            orient = 1.0
        col_dir = col * orient
        X_oriented[:, j] = col_dir

        if np.std(col_dir) < 1e-12:
            rho, sp_p, r_val, rmse_val = 0.0, 1.0, 0.0, float(np.sqrt(np.mean((y_vals - col_dir) ** 2)))
        else:
            sp_res = spearmanr(col_dir, y_vals)
            pr_res = pearsonr(col_dir, y_vals)
            rho = 0.0 if math.isnan(float(sp_res.statistic)) else float(sp_res.statistic)
            sp_p = 1.0 if math.isnan(float(sp_res.pvalue)) else float(sp_res.pvalue)
            r_val = 0.0 if math.isnan(float(pr_res.statistic)) else float(pr_res.statistic)
            # Affine-rescaled RMSE vs target so raw units (e.g. MPNN log-likelihood vs Celsius) are comparable cleanly
            slope, intercept = np.polyfit(col_dir, y_vals, 1)
            rmse_val = float(np.sqrt(np.mean((y_vals - (slope * col_dir + intercept)) ** 2)))

        pred_top = set(np.argsort(-col_dir)[:k_eff].tolist())
        hit_rate = len(pred_top & true_top_idx) / k_eff
        tool_metrics.append(
            {
                "tool": tname,
                "orientation": "higher_is_better" if orient > 0 else "lower_is_better_inverted",
                "spearman_rho": round(rho, 4),
                "spearman_pvalue": round(sp_p, 6),
                "pearson_r": round(r_val, 4),
                "calibrated_rmse": round(rmse_val, 4),
                "top_k_hit_rate": round(hit_rate, 4),
                "top_k": k_eff,
            }
        )

    tool_metrics.sort(key=lambda m: m["spearman_rho"], reverse=True)
    pre_best = tool_metrics[0]

    # Cross-validated ensemble calibration
    n_splits = min(cv_folds, len(valid_rows))
    oof_preds = np.zeros(len(valid_rows), dtype=float)

    if regression_method == "logistic":
        median_y = float(np.median(y_vals))
        y_bin = (y_vals > median_y).astype(int)
        if len(set(y_bin.tolist())) < 2:
            y_bin[int(np.argmax(y_vals))] = 1
            y_bin[int(np.argmin(y_vals))] = 0
        min_cls = min(int(np.sum(y_bin == 0)), int(np.sum(y_bin == 1)))
        splits = max(2, min(n_splits, min_cls))
        splitter = StratifiedKFold(n_splits=splits, shuffle=True, random_state=42)
        for tr, va in splitter.split(X_oriented, y_bin):
            scaler = StandardScaler()
            Xtr = scaler.fit_transform(X_oriented[tr])
            Xva = scaler.transform(X_oriented[va])
            clf = LogisticRegression(C=1.0, max_iter=1000, random_state=42)
            clf.fit(Xtr, y_bin[tr])
            oof_preds[va] = clf.predict_proba(Xva)[:, 1]
        full_scaler = StandardScaler()
        full_X = full_scaler.fit_transform(X_oriented)
        full_model = LogisticRegression(C=1.0, max_iter=1000, random_state=42).fit(full_X, y_bin)
        raw_weights = full_model.coef_[0]
    else:
        kf = KFold(n_splits=n_splits, shuffle=True, random_state=42)
        for tr, va in kf.split(X_oriented):
            scaler = StandardScaler()
            Xtr = scaler.fit_transform(X_oriented[tr])
            Xva = scaler.transform(X_oriented[va])
            if regression_method == "rank_svm":
                model = LinearSVR(C=1.0, random_state=42, max_iter=5000)
                model.fit(Xtr, y_vals[tr])
            else:
                model = RidgeCV(alphas=np.logspace(-2, 3, 20))
                model.fit(Xtr, y_vals[tr])
            oof_preds[va] = model.predict(Xva)
        full_scaler = StandardScaler()
        full_X = full_scaler.fit_transform(X_oriented)
        if regression_method == "rank_svm":
            full_model = LinearSVR(C=1.0, random_state=42, max_iter=5000).fit(full_X, y_vals)
            raw_weights = full_model.coef_
        else:
            full_model = RidgeCV(alphas=np.logspace(-2, 3, 20)).fit(full_X, y_vals)
            raw_weights = full_model.coef_

    sp_cv = spearmanr(oof_preds, y_vals)
    pr_cv = pearsonr(oof_preds, y_vals)
    cv_rho = 0.0 if math.isnan(float(sp_cv.statistic)) else float(sp_cv.statistic)
    cv_r = 0.0 if math.isnan(float(pr_cv.statistic)) else float(pr_cv.statistic)
    cv_top = set(np.argsort(-oof_preds)[:k_eff].tolist())
    cv_hit_rate = len(cv_top & true_top_idx) / k_eff
    if regression_method == "logistic":
        slope, intercept = np.polyfit(oof_preds, y_vals, 1) if np.std(oof_preds) > 1e-12 else (0.0, float(np.mean(y_vals)))
        cv_rmse = float(np.sqrt(np.mean((y_vals - (slope * oof_preds + intercept)) ** 2)))
    else:
        cv_rmse = float(np.sqrt(np.mean((y_vals - oof_preds) ** 2)))

    abs_sum = float(np.sum(np.abs(raw_weights))) or 1.0
    consensus_weights = {
        tname: {
            "standardized_weight": round(float(raw_weights[j]), 4),
            "normalized_importance": round(float(abs(raw_weights[j]) / abs_sum), 4),
        }
        for j, tname in enumerate(tool_names)
    }

    _emit_event(events, "EVALUATING", "Auditing multi-point epistasis (synergistic vs antagonistic site pairs).", _stream_ndjson)

    # Epistasis audit: single-mutant sum vs observed multi-mutant effect
    single_map: dict[str, float] = {}
    for r in valid_rows:
        muts = r.get("mutations") or []
        if len(muts) == 1:
            single_map[str(muts[0]).upper()] = float(r[target_metric])

    epistasis_findings: list[dict[str, Any]] = []
    for i, r in enumerate(valid_rows):
        muts = [str(m).upper() for m in (r.get("mutations") or [])]
        if len(muts) < 2:
            continue
        if not all(m in single_map for m in muts):
            continue
        expected_add = sum(single_map[m] for m in muts)
        observed = float(r[target_metric])
        epistasis = observed - expected_add
        cls_label = "positive_epistasis" if epistasis > 0.25 else ("negative_epistasis" if epistasis < -0.25 else "near_additive")
        epistasis_findings.append(
            {
                "variant_id": r["variant_id"],
                "mutations": muts,
                "single_mutant_values": {m: round(single_map[m], 4) for m in muts},
                "expected_additive": round(expected_add, 4),
                "observed": round(observed, 4),
                "epistasis_epsilon": round(epistasis, 4),
                "classification": cls_label,
                "model_oof_prediction": round(float(oof_preds[i]), 4),
            }
        )

    calibrated_variants = [
        {
            "variant_id": vids[i],
            "observed": round(float(y_vals[i]), 4),
            "calibrated_oof_prediction": round(float(oof_preds[i]), 4),
            "best_uncalibrated_tool": pre_best["tool"],
            "best_uncalibrated_score": round(float(per_var_scores[vids[i]].get(pre_best["tool"], 0.0)), 4),
            "mutations": valid_rows[i].get("mutations") or [],
        }
        for i in range(len(valid_rows))
    ]

    result: dict[str, Any] = {
        "tool": _TOOL_KEY,
        "target_metric": target_metric,
        "regression_method": regression_method,
        "num_variants": len(valid_rows),
        "cv_folds_used": n_splits,
        "pre_calibration_best_tool": pre_best["tool"],
        "pre_calibration_best_spearman": pre_best["spearman_rho"],
        "cv_calibrated_spearman": round(cv_rho, 4),
        "cv_calibrated_pearson": round(cv_r, 4),
        "cv_calibrated_rmse": round(cv_rmse, 4),
        "cv_top_k_hit_rate": round(cv_hit_rate, 4),
        "spearman_gain": round(cv_rho - float(pre_best["spearman_rho"]), 4),
        "tool_metrics": tool_metrics,
        "consensus_weights": consensus_weights,
        "epistasis_count": len(epistasis_findings),
        "positive_epistasis_count": sum(1 for e in epistasis_findings if e["classification"] == "positive_epistasis"),
        "negative_epistasis_count": sum(1 for e in epistasis_findings if e["classification"] == "negative_epistasis"),
        "epistasis_findings": epistasis_findings,
        "calibrated_variants": calibrated_variants,
        "lifecycle_events": events,
    }

    _emit_event(
        events,
        "SUCCEEDED_FULL",
        f"Calibrated {len(tool_names)} predictors: pre={pre_best['spearman_rho']:.3f} -> CV={cv_rho:.3f} (epistasis pairs={len(epistasis_findings)}).",
        _stream_ndjson,
    )

    if output_dir is not None:
        out_path = Path(output_dir).expanduser().resolve()
        out_path.mkdir(parents=True, exist_ok=True)
        (out_path / "calibration_report.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")
        (out_path / "results.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")
        (out_path / "events.ndjson").write_text("\n".join(json.dumps(e, allow_nan=False) for e in events) + "\n", encoding="utf-8")

    return result


def call(**kwargs: Any) -> dict[str, Any]:
    try:
        return {"ok": True, "tool": _TOOL_KEY, "result": run(**kwargs)}
    except RuntimeError as exc:
        return {"ok": False, "tool": _TOOL_KEY, "code": "EXECUTION_FAILED", "error": str(exc)}
    except (ValueError, FileNotFoundError, TypeError) as exc:
        return {"ok": False, "tool": _TOOL_KEY, "code": "INVALID_INPUT", "error": str(exc)}


def _main() -> None:
    parser = argparse.ArgumentParser(description="ZymeKit zero_shot_calibrator CLI")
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
