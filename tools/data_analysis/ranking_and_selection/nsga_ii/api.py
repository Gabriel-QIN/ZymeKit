"""Minimize a ZDT benchmark or linear objectives over [0,1]. Each coefficient row defines one objective. Return approximate nondominated solutions."""

from __future__ import annotations

import json
import sys
from contextlib import redirect_stdout
from functools import wraps


def run(
    problem: str,
    coefficients: list[list[float]] | None = None,
    seed: int = 1,
    population: int = 40,
    generations: int = 40,
) -> dict:
    """Minimize a ZDT benchmark or linear objectives over [0,1]. Each coefficient row defines one objective. Return approximate nondominated solutions."""
    if (problem == "linear") != (coefficients is not None):
        raise ValueError("Provide coefficients only for linear problems")
    if problem not in ["zdt1", "zdt2", "zdt3", "linear"]:
        raise ValueError("Invalid problem")
    if type(seed) is not int or not 0 <= seed <= 100000:
        raise ValueError("Invalid seed")
    if type(population) is not int or not 8 <= population <= 100:
        raise ValueError("Invalid population")
    if type(generations) is not int or not 2 <= generations <= 300:
        raise ValueError("Invalid generations")
    import numpy as np

    from pymoo.algorithms.moo.nsga2 import NSGA2
    from pymoo.core.problem import Problem
    from pymoo.optimize import minimize
    from pymoo.problems import get_problem

    if problem == "linear":
        if not 2 <= len(coefficients) <= 10 or not 2 <= len(coefficients[0]) <= 32:
            raise ValueError(
                "Linear optimization supports 2-10 objectives and 2-32 variables"
            )
        for row in coefficients:
            if len(row) != len(coefficients[0]) or any(
                type(c) not in (int, float) or not -1e9 <= c <= 1e9 for c in row
            ):
                raise ValueError(
                    "Expected equal-width coefficient rows with values in [-1e9, 1e9]."
                )
        matrix = np.asarray(coefficients, dtype=float)

        class Linear(Problem):
            def _evaluate(self, x, out, *args, **kwargs):
                out["F"] = x @ matrix.T

        task = Linear(n_var=matrix.shape[1], n_obj=len(matrix), xl=0, xu=1)
    else:
        task = get_problem(problem)
    res = minimize(
        task,
        NSGA2(pop_size=population),
        ("n_gen", generations),
        seed=seed,
    )
    if (
        res.F is None
        or res.X is None
        or not np.isfinite(res.F).all()
        or not np.isfinite(res.X).all()
    ):
        raise RuntimeError("NSGA-II did not produce finite solutions.")
    return {"objectives": res.F.tolist(), "solutions": res.X.tolist()}


@wraps(run)
def call(*args, **kwargs) -> dict:
    try:
        if len(args) == 1 and isinstance(args[0], dict) and not kwargs:
            kwargs = args[0]
            args = ()
        return {"ok": True, "tool": "nsga_ii", "result": run(*args, **kwargs)}
    except Exception as exc:
        return {"ok": False, "tool": "nsga_ii", "error": str(exc)}


if __name__ == "__main__":
    with redirect_stdout(sys.stderr):
        try:
            request = json.load(sys.stdin)
            if not isinstance(request, dict):
                raise ValueError("Expected a JSON object.")
            response = call(**request)
        except ValueError as exc:
            response = {"ok": False, "tool": "nsga_ii", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
