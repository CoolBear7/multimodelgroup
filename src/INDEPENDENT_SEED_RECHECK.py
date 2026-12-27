"""Independent statistical recheck for conformal gate and archived baselines.

Reads frozen case_metrics.csv files only.  It does not alter paper or slide
artifacts and writes machine-readable and Markdown reports under
INDEPENDENT_SEED_RECHECK.
"""
from __future__ import annotations

import csv
import itertools
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "INDEPENDENT_SEED_RECHECK"
BOOTSTRAP = 100_000
PERMUTATIONS = 200_000
SEEDS = [17, 20261226, 424242, 8675309, 1000003]

BLOCKS = {
    "v3_002": {
        "gate": ROOT / "PhysExplore_V2_Research_Handoff/PhysExplore/runs/v3_002/results/conformal_fusion_gate_v2/case_metrics.csv",
        "cross025": ROOT / "PhysExplore_V2_Research_Handoff/PhysExplore/runs/v3_002/results/cross_observation_calibrator/case_metrics.csv",
        "fixed": ROOT / "PhysExplore_V2_Research_Handoff/PhysExplore/runs/v3_002/results/alt_spatial_multiplicative_weight/case_metrics.csv",
    },
    "v3_003": {
        "gate": ROOT / "PhysExplore_V2_Research_Handoff/PhysExplore/runs/v3_003/results/conformal_fusion_gate_v2/case_metrics.csv",
        "cross025": ROOT / "PhysExplore_V2_Research_Handoff/PhysExplore/runs/v3_003/results/cross_observation_calibrator/case_metrics.csv",
        "fixed": ROOT / "PhysExplore_V2_Research_Handoff/PhysExplore/runs/v3_003/results/alt_spatial_multiplicative_weight/case_metrics.csv",
    },
    "b1": {
        "gate": ROOT / "risk_aware_b1_confirmation_tmp/results/conformal_fusion_gate_v2/case_metrics.csv",
        "cross025": ROOT / "risk_aware_b1_confirmation_tmp/results/cross_observation/case_metrics.csv",
        "fixed": ROOT / "risk_aware_b1_confirmation_tmp/results/multiplicative/case_metrics.csv",
    },
}


def read_metrics(path: Path) -> dict[str, float]:
    with path.open(newline="", encoding="utf-8") as h:
        return {r["episode_id"]: float(r["program_rmse"]) for r in csv.DictReader(h)}


def bootstrap_mean(vals: np.ndarray, seed: int, n: int = BOOTSTRAP) -> tuple[float, float]:
    rng = np.random.default_rng(seed)
    means = np.empty(n, dtype=np.float64)
    chunk = 10_000
    for start in range(0, n, chunk):
        m = min(chunk, n - start)
        means[start:start + m] = vals[rng.integers(0, len(vals), size=(m, len(vals)))].mean(axis=1)
    return float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))


def exact_sign_p(diff: np.ndarray, observed: float) -> float | None:
    nz = diff[np.abs(diff) > 1e-8]
    if len(nz) > 20:
        return None
    if not len(nz):
        return 1.0
    vals = []
    for signs in itertools.product((-1.0, 1.0), repeat=len(nz)):
        # Keep the original episode denominator. Exact ties remain zero in
        # every sign flip and should still contribute to the paired mean.
        vals.append(float(np.sum(nz * np.asarray(signs)) / len(diff)))
    return float(np.mean(np.asarray(vals) <= observed + 1e-15))


def permutation_p(diff: np.ndarray, seed: int, n: int = PERMUTATIONS) -> dict[str, float | str]:
    observed = float(np.mean(diff))
    nz = diff[np.abs(diff) > 1e-8]
    p_exact = exact_sign_p(diff, observed)
    if p_exact is not None:
        return {"observed_mean": observed, "one_sided_p_better": p_exact,
                "method": "exact_sign_flip_nonzero"}
    rng = np.random.default_rng(seed)
    count = 0
    for start in range(0, n, 10_000):
        m = min(10_000, n - start)
        signs = rng.choice(np.array([-1.0, 1.0]), size=(m, len(nz)))
        stats = (signs * nz[None, :]).sum(axis=1) / len(diff)
        count += int(np.count_nonzero(stats <= observed + 1e-15))
    return {"observed_mean": observed, "one_sided_p_better": float((count + 1) / (n + 1)),
            "method": f"MonteCarlo_sign_flip_{n}"}


def summarize_pair(a: dict[str, float], b: dict[str, float], name: str, seed_offset: int) -> dict:
    keys = sorted(set(a) & set(b))
    av = np.asarray([a[k] for k in keys], dtype=np.float64)
    bv = np.asarray([b[k] for k in keys], dtype=np.float64)
    d = av - bv
    c = {"strict_improvement_gate_lt_comparator": int(np.sum(d < -1e-8)),
         "ties_abs_le_1e-8": int(np.sum(np.abs(d) <= 1e-8)),
         "strict_worsening_gate_gt_comparator": int(np.sum(d > 1e-8))}
    cis = [bootstrap_mean(d, s + seed_offset) for s in SEEDS]
    c.update({"n": len(d), "mean_delta_gate_minus_comparator": float(d.mean()),
              "min_delta": float(d.min()), "max_delta": float(d.max()),
              "bootstrap_ci_by_seed": [{"seed": s + seed_offset, "lower_95": x[0], "upper_95": x[1]} for s, x in zip(SEEDS, cis)],
              "bootstrap_ci_envelope": {"lower_min": float(min(x[0] for x in cis)), "lower_max": float(max(x[0] for x in cis)),
                                         "upper_min": float(min(x[1] for x in cis)), "upper_max": float(max(x[1] for x in cis))},
              "bootstrap_upper_exact_zero_count": int(sum(x[1] == 0.0 for x in cis)),
              "bootstrap_zero_mass_if_all_zero_draw": float((c["ties_abs_le_1e-8"] / len(d)) ** len(d)),
              "paired_sign_flip": permutation_p(d, 9_000_000 + seed_offset),
              "delta_values": d.tolist()})
    return c


def main() -> None:
    OUT.mkdir(exist_ok=True)
    report = {"method": "independent_seed_recheck", "bootstrap_replicates": BOOTSTRAP,
              "permutation_replicates": PERMUTATIONS, "seeds": SEEDS, "blocks": {}}
    for block, paths in BLOCKS.items():
        data = {k: read_metrics(p) for k, p in paths.items()}
        gate = data["gate"]
        b = {"n": len(gate), "episode_ids": sorted(gate), "method_rmse": {}}
        for name, vals in data.items():
            arr = np.asarray([vals[k] for k in sorted(vals)], dtype=np.float64)
            cis = [bootstrap_mean(arr, s + 100_000 * (list(data).index(name) + 1)) for s in SEEDS]
            b["method_rmse"][name] = {"mean": float(arr.mean()), "bootstrap_ci_by_seed": [{"seed": s + 100_000 * (list(data).index(name) + 1), "lower_95": x[0], "upper_95": x[1]} for s, x in zip(SEEDS, cis)], "bootstrap_ci_envelope": {"lower_min": min(x[0] for x in cis), "lower_max": max(x[0] for x in cis), "upper_min": min(x[1] for x in cis), "upper_max": max(x[1] for x in cis)}}
        b["gate_vs_cross025"] = summarize_pair(gate, data["cross025"], "cross025", 200_000)
        b["gate_vs_fixed"] = summarize_pair(gate, data["fixed"], "fixed", 300_000)
        report["blocks"][block] = b
    (OUT / "INDEPENDENT_SEED_RECHECK_RESULTS.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    lines = ["# Independent seed recheck", "", f"Bootstrap replicates per seed: {BOOTSTRAP}. Seeds: {SEEDS}.", "All CIs are percentile bootstrap CIs over episode-level `program_rmse`. Paired deltas are gate minus comparator. Sign-flip p-values test whether the gate is better (negative delta) under a paired null.", ""]
    for block, b in report["blocks"].items():
        lines += [f"## {block} (n={b['n']})", "", "| comparison | mean delta | strict better | tie | strict worse | bootstrap 95% envelope | exact-zero upper CIs | sign-flip p (better) |", "|---|---:|---:|---:|---:|---|---:|---:|"]
        for label, key in [("gate vs cross025", "gate_vs_cross025"), ("gate vs fixed", "gate_vs_fixed")]:
            x = b[key]
            e = x["bootstrap_ci_envelope"]
            lines.append(f"| {label} | {x['mean_delta_gate_minus_comparator']:.9f} | {x['strict_improvement_gate_lt_comparator']} | {x['ties_abs_le_1e-8']} | {x['strict_worsening_gate_gt_comparator']} | [{e['lower_min']:.9f}, {e['upper_max']:.9f}] | {x['bootstrap_upper_exact_zero_count']}/{len(SEEDS)} | {x['paired_sign_flip']['one_sided_p_better']:.6f} ({x['paired_sign_flip']['method']}) |")
        lines += ["", f"For gate vs cross025, the all-zero-draw mass implied by exact ties is {b['gate_vs_cross025']['bootstrap_zero_mass_if_all_zero_draw']:.6g}. A 97.5th percentile of exactly 0 therefore reflects a boundary caused by ties and finite episode count, not a positive margin.", ""]
    (OUT / "INDEPENDENT_SEED_RECHECK_AUDIT.md").write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
