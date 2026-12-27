"""Episode-level selective safety gate exploration.

The selector consumes only the frozen public fixture and source-record
parameters.  For each candidate it computes three leave-one-observation-out
(LOO) errors.  The cross025 LOO error vector is the safety bound.  A candidate
can be adopted only when none of its errors exceeds the corresponding cross025
error and at least k folds are strictly better than cross025.
The two values of k (2 and 3) are evaluated independently.  Ties always fall
back to cross025.

No paper, slide, or delivery artifact is touched.  Fresh records and scorer
outputs are written below EPISODE_SELECTIVE_SAFETY_* directories.
"""
from __future__ import annotations

import csv
import json
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np

from cross_observation_calibrator import calibrate as cal025
from nested_calibration_search import calibrate as cal05
from uncertainty_aware_fusion import calibrate as calunc
from public_candidate_ensemble import load


ROOT = Path(__file__).resolve().parent
PROJECT = ROOT / "PhysExplore_V2_Research_Handoff" / "PhysExplore"
B1 = ROOT / "risk_aware_b1_confirmation_tmp"
SOURCE_V3 = "alt_spatial_multiplicative_weight"
SOURCE_B1 = "sol_soft_gate_b1"
METHOD = "episode_selective_safety"
BOOTSTRAP = 20000
EPS = 1e-12

OUT_RECORDS = ROOT / "EPISODE_SELECTIVE_SAFETY_RECORDS"
OUT_RESULTS = ROOT / "EPISODE_SELECTIVE_SAFETY_RESULTS"
OUT_DETAILS = ROOT / "EPISODE_SELECTIVE_SAFETY_DETAILS"

GAIN_CODE = '''def predict(action, params):
    base = nominal(action)
    k_field = base * params["gain_k"]
    s_field = base + params["bias_s"]
    prediction = params["alpha"] * k_field + (1.0 - params["alpha"]) * s_field
    return prediction + params.get("cross_offset", 0.0) + params.get("cross_basecorr", 0.0) * base
'''
MASK_CODE = '''def predict(action, params):
    base = nominal(action)
    Y, X = np.indices((28, 28), dtype=np.float32)
    mask = np.exp(-((X - params["cx"]) ** 2 + (Y - params["cy"]) ** 2) / params["width"])
    k_field = base * (1.0 + params["factor"] * mask)
    s_field = base + params["bias"] * mask
    prediction = params["alpha"] * k_field + (1.0 - params["alpha"]) * s_field
    return prediction + params.get("cross_offset", 0.0) + params.get("cross_basecorr", 0.0) * base
'''


def candidate_fits(row: dict, source_params: dict) -> tuple[dict[str, dict], list[str]]:
    """Return all candidate parameters and their public LOO diagnostics."""
    funcs = (
        ("cross025", lambda r, s: cal025(r, s)),
        ("limit05", lambda r, s: cal05(r, s, "limit_0.5")),
        ("uncertainty", calunc),
    )
    candidates: dict[str, dict] = {}
    order: list[str] = []
    for name, fn in funcs:
        params, details = fn(row, source_params)
        errors = np.asarray(details.get("cross_fit_errors", details.get("errors")), dtype=float)
        candidates[name] = {
            "params": params,
            "errors": errors,
            "q_max": float(np.max(errors)),
            "loo_mean": float(np.mean(errors)),
        }
        order.append(name)
    return candidates, order


def choose(candidates: dict[str, dict], order: list[str], min_coverage: int) -> tuple[str, dict]:
    """Apply the pre-declared safety gate and return the chosen candidate."""
    cross = candidates["cross025"]
    radius = float(cross["q_max"])
    cross_errors = np.asarray(cross["errors"], dtype=float)
    diagnostics = []
    eligible = []
    for name in order:
        item = candidates[name]
        errors = np.asarray(item["errors"], dtype=float)
        within = errors <= radius + EPS
        foldwise_within = errors <= cross_errors + EPS
        coverage = int(np.sum(within))
        strict_q_dominance = bool(item["q_max"] < radius - EPS)
        strict_fold_count = int(np.sum(errors < cross_errors - EPS))
        # Safety is foldwise. A candidate cannot compensate for an unsafe fold
        # with a better error on another fold.
        is_eligible = name != "cross025" and bool(np.all(foldwise_within)) and strict_fold_count >= min_coverage
        if is_eligible:
            eligible.append(name)
        diagnostics.append({
            "candidate": name,
            "errors": errors.tolist(),
            "q_max": float(item["q_max"]),
            "loo_mean": float(item["loo_mean"]),
            "within_cross025_bound": within.tolist(),
            "within_cross025_foldwise": foldwise_within.tolist(),
            "coverage_count": coverage,
            "coverage_fraction": float(coverage / len(errors)),
            "strict_q_dominance": strict_q_dominance,
            "strict_fold_count": strict_fold_count,
            "strict_foldwise_dominance": bool(np.all(errors < cross_errors - EPS)),
            "eligible": bool(is_eligible),
        })
    if eligible:
        chosen = min(eligible, key=lambda name: (candidates[name]["q_max"], candidates[name]["loo_mean"], order.index(name)))
        switched = True
    else:
        chosen = "cross025"
        switched = False
    return chosen, {
        "chosen": chosen,
        "switched": switched,
        "cross025_radius": radius,
        "cross025_errors": np.asarray(cross["errors"], dtype=float).tolist(),
        "min_coverage_count": int(min_coverage),
        "min_coverage_fraction": float(min_coverage / 3.0),
        "strict_dominance_definition": "all candidate errors <= corresponding cross025 errors and at least k folds are strictly lower",
        "safety_definition": "candidate LOO errors must not exceed corresponding cross025 LOO errors",
        "candidates": diagnostics,
        "private_truth_used": False,
        "heldout_target_used": False,
    }


def reset(path: Path) -> None:
    if path.exists():
        shutil.rmtree(path)
    path.mkdir(parents=True, exist_ok=True)


def case_metrics(path: Path) -> dict[str, float]:
    with (path / "case_metrics.csv").open(newline="", encoding="utf-8") as handle:
        return {row["episode_id"]: float(row["program_rmse"]) for row in csv.DictReader(handle)}


def paired_ci(ours: dict[str, float], other: dict[str, float], seed: int) -> dict:
    ids = sorted(set(ours) & set(other))
    delta = np.asarray([ours[eid] - other[eid] for eid in ids], dtype=float)
    rng = np.random.default_rng(seed)
    draws = rng.integers(0, len(delta), size=(BOOTSTRAP, len(delta)))
    means = delta[draws].mean(axis=1)
    return {
        "n": int(len(delta)),
        "mean_delta_method_minus_cross025": float(delta.mean()),
        "ci95": [float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))],
        "improved_count": int(np.sum(delta < -EPS)),
        "tied_count": int(np.sum(np.abs(delta) <= EPS)),
        "worsened_count": int(np.sum(delta > EPS)),
        "episode_deltas": {eid: float(v) for eid, v in zip(ids, delta)},
    }


def run_block(variant: str, min_coverage: int, block: str, cfg: dict) -> dict:
    records = OUT_RECORDS / variant / block
    results = OUT_RESULTS / variant / block
    details_dir = OUT_DETAILS / variant / block
    reset(records)
    reset(results)
    reset(details_dir)
    fixture = load(cfg["fixture"])
    rows = []
    counts = {"cross025": 0, "limit05": 0, "uncertainty": 0}
    strict_counts = {"limit05": 0, "uncertainty": 0}
    source_actions = {}
    for source_path in sorted(cfg["source"].glob("test_*.json")):
        rec = json.loads(source_path.read_text(encoding="utf-8"))
        eid = rec["episode_id"]
        source_params = dict(rec["round3"]["final_model"].get("params", {}))
        source_actions[eid] = (rec["action_id"], rec["action_index"])
        candidates, order = candidate_fits(fixture[eid], source_params)
        chosen, gate = choose(candidates, order, min_coverage)
        counts[chosen] += 1
        for d in gate["candidates"]:
            if d["candidate"] != "cross025" and d["strict_q_dominance"]:
                strict_counts[d["candidate"]] += 1
        params = candidates[chosen]["params"]
        r3 = rec["round3"]
        r3.setdefault("update", {}).update({"episode_selective_safety": gate})
        r3["final_model"] = {"params": params, "code": MASK_CODE if "factor" in source_params else GAIN_CODE}
        rec["round3"] = r3
        rec["round3_raw"] = json.dumps(r3, ensure_ascii=False)
        rec["runner"] = dict(rec.get("runner", {}), method=f"{METHOD}_{variant}",
                              fixture_only_selector=True, private_data_read_during_policy=False,
                              heldout_target_used_for_selection=False, action_frozen=True,
                              safety_bound="cross025_foldwise_loo_errors", min_coverage_count=min_coverage,
                              strict_dominance="all_foldwise_leq_and_at_least_k_strictly_lower")
        (records / source_path.name).write_text(json.dumps(rec, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        rows.append({"episode_id": eid, **gate})
    (details_dir / "per_episode.json").write_text(json.dumps(rows, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    subprocess.run([sys.executable, str(cfg["score"]), "--data", str(cfg["data"]), "--records", str(records),
                    "--out", str(results), "--seed", str(cfg["seed"]), "--bootstrap", "5000"], check=True)
    subprocess.run([sys.executable, str(cfg["verify"]), "--data", str(cfg["data"]), "--records", str(records),
                    "--results", str(results)], check=True)
    metrics = json.loads((results / "metrics.json").read_text(encoding="utf-8"))
    ours = case_metrics(results)
    cross = case_metrics(cfg["cross025"])
    action_unchanged = all(
        (json.loads(p.read_text(encoding="utf-8"))["action_id"], json.loads(p.read_text(encoding="utf-8"))["action_index"])
        == source_actions[json.loads(p.read_text(encoding="utf-8"))["episode_id"]]
        for p in records.glob("test_*.json")
    )
    return {
        "variant": variant,
        "min_coverage_count": min_coverage,
        "block": block,
        "seed": cfg["seed"],
        "n": len(ours),
        "program_rmse": float(metrics["program_rmse_mean_valid"]),
        "action_rmse": float(metrics["action_value"]["agent_mean_rmse"]),
        "validity": metrics["scientific_loop"],
        "action_unchanged": action_unchanged,
        "gate_counts": counts,
        "strict_dominance_counts": strict_counts,
        "adoption_count": int(len(ours) - counts["cross025"]),
        "adoption_rate": float((len(ours) - counts["cross025"]) / len(ours)),
        "paired_vs_cross025": paired_ci(ours, cross, cfg["seed"] + 1001),
        "records": str(records),
        "results": str(results),
        "details": str(details_dir / "per_episode.json"),
    }


BLOCKS = {
    "v3_002": {"source": PROJECT / "runs" / "v3_002" / "records" / SOURCE_V3,
               "fixture": PROJECT / "audits" / "fixtures" / "local_alpha_region_fixture_v3_002.npz",
               "data": PROJECT / "runs" / "v3_002" / "data", "score": PROJECT / "runs" / "v3_002" / "src" / "score.py",
               "verify": PROJECT / "runs" / "v3_002" / "src" / "verify.py",
               "cross025": PROJECT / "runs" / "v3_002" / "results" / "cross_observation_calibrator", "seed": 20261226},
    "v3_003": {"source": PROJECT / "runs" / "v3_003" / "records" / SOURCE_V3,
               "fixture": PROJECT / "audits" / "fixtures" / "local_alpha_region_fixture_v3_003.npz",
               "data": PROJECT / "runs" / "v3_003" / "data", "score": PROJECT / "runs" / "v3_003" / "src" / "score.py",
               "verify": PROJECT / "runs" / "v3_003" / "src" / "verify.py",
               "cross025": PROJECT / "runs" / "v3_003" / "results" / "cross_observation_calibrator", "seed": 20261227},
    "b1": {"source": PROJECT / "runs" / "v3_002" / "records" / SOURCE_B1,
            "fixture": B1 / "fixture.npz", "data": B1 / "data", "score": PROJECT / "runs" / "v3_002" / "src" / "score.py",
            "verify": PROJECT / "runs" / "v3_002" / "src" / "verify.py",
            "cross025": B1 / "results" / "cross_observation", "seed": 20261228},
}


def main() -> None:
    reset(OUT_RECORDS)
    reset(OUT_RESULTS)
    reset(OUT_DETAILS)
    summaries = []
    for variant, k in (("2of3", 2), ("3of3", 3)):
        for block, cfg in BLOCKS.items():
            summaries.append(run_block(variant, k, block, cfg))
    output = {"method": METHOD, "bound": "cross025_foldwise_loo_errors", "strict_dominance": "all_foldwise_leq_and_at_least_k_strictly_lower",
              "variants": {"2of3": "at least 2 of 3 LOO errors <= bound", "3of3": "all 3 LOO errors <= bound"},
              "bootstrap_draws": BOOTSTRAP, "results": summaries}
    (ROOT / "EPISODE_SELECTIVE_SAFETY_RESULTS.json").write_text(json.dumps(output, indent=2) + "\n", encoding="utf-8")
    lines = ["# Episode selective safety gate", "",
             "This public-only exploration uses the cross025 leave-one-observation-out (LOO) error vector as a safety bound. A candidate is eligible only when every LOO error is no larger than the corresponding cross025 error and at least k folds are strictly lower. Ties and failed gates fall back to cross025. No private truth or held-out target is read by the selector.", "",
             "Paired intervals are 20,000 episode-bootstrap draws of method-minus-cross025 program RMSE. Adoption rate is the fraction of episodes switched away from cross025.", "",
             "| variant | block | RMSE | paired CI vs cross025 | improved/tied/worsened | adoption | gate counts | validity | action unchanged |", "|---|---|---:|---|---|---:|---|---|---|"]
    for s in summaries:
        p = s["paired_vs_cross025"]
        v = s["validity"]
        lines.append(f"| {s['variant']} | {s['block']} | {s['program_rmse']:.10f} | [{p['ci95'][0]:.10f}, {p['ci95'][1]:.10f}] | {p['improved_count']}/{p['tied_count']}/{p['worsened_count']} | {s['adoption_count']}/{s['n']} ({s['adoption_rate']:.4f}) | {s['gate_counts']} | pair={v['valid_pair']:.1f}, program={v['program_valid']:.1f}, action={v['valid_action']:.1f} | {s['action_unchanged']} |")
    lines += ["", "## Reproduction", "", "The archived safety sweep used evaluator-side handoff inputs. For the portable public check, run `python .\\repro\\public_selector_replay.py --output .\\replay_output` from the repository root.", "", "Each historical variant/block invoked the frozen official score.py and verify.py. Outputs are isolated under EPISODE_SELECTIVE_SAFETY_RECORDS, EPISODE_SELECTIVE_SAFETY_RESULTS, and EPISODE_SELECTIVE_SAFETY_DETAILS. No paper or presentation file is modified."]
    (ROOT / "EPISODE_SELECTIVE_SAFETY_AUDIT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps(summaries, indent=2))


if __name__ == "__main__":
    main()
