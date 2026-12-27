"""Public-fixture LOO one-standard-error selector.

This exploratory selector compares four already-materialized public-only
calibration candidates per episode.  Selection consumes only the three
leave-one-observation-out errors in the frozen fixture.  It never opens
private evaluator arrays or held-out targets.

The pre-declared primary rule is the usual one-standard-error rule.  Let
``m_c`` be a candidate's mean of the three LOO errors and ``se_c`` its sample
standard error.  Find the candidate with the smallest mean, form
``m_min + se_min``, retain candidates whose mean is within that cutoff, and
choose the first eligible candidate in the fixed simplicity order
cross025, limit05, uncertainty, blend75.  A worst-case-margin diagnostic is
also recorded using the analogous ``max(error) + se`` cutoff.  It does not
affect the primary output.
"""
from __future__ import annotations

import csv
import json
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np

import blend_calibration_search as blend
import cross_observation_calibrator as cross
import nested_calibration_search as nested
import uncertainty_aware_fusion as uncertainty

ROOT = Path(__file__).resolve().parent
PROJECT = ROOT / "PhysExplore_V2_Research_Handoff" / "PhysExplore"
B1_ROOT = ROOT / "risk_aware_b1_confirmation_tmp"
RECORD_ROOT = ROOT / "LOO_ONE_SE_SELECTOR_RECORDS"
RESULT_ROOT = ROOT / "LOO_ONE_SE_SELECTOR_RESULTS"
DETAIL_ROOT = ROOT / "LOO_ONE_SE_SELECTOR_DETAILS"
NAME = "loo_one_se_selector"
BOOTSTRAP = 20000
CANDIDATE_NAMES = ("cross025", "limit05", "uncertainty", "blend75")


BLOCKS = {
    "v3_002": {
        "source": PROJECT / "runs" / "v3_002" / "records" / cross.SOURCE,
        "fixture": PROJECT / "audits" / "fixtures" / "local_alpha_region_fixture_v3_002.npz",
        "data": PROJECT / "runs" / "v3_002" / "data",
        "score": PROJECT / "runs" / "v3_002" / "src" / "score.py",
        "verify": PROJECT / "runs" / "v3_002" / "src" / "verify.py",
        "cross025": PROJECT / "runs" / "v3_002" / "results" / "cross_observation_calibrator",
        "fixed": PROJECT / "runs" / "v3_002" / "results" / cross.SOURCE,
        "limit05": PROJECT / "runs" / "v3_002" / "results" / "calib_search_limit_0.5",
        "seed": 20270121,
    },
    "v3_003": {
        "source": PROJECT / "runs" / "v3_003" / "records" / cross.SOURCE,
        "fixture": PROJECT / "audits" / "fixtures" / "local_alpha_region_fixture_v3_003.npz",
        "data": PROJECT / "runs" / "v3_003" / "data",
        "score": PROJECT / "runs" / "v3_003" / "src" / "score.py",
        "verify": PROJECT / "runs" / "v3_003" / "src" / "verify.py",
        "cross025": PROJECT / "runs" / "v3_003" / "results" / "cross_observation_calibrator",
        "fixed": PROJECT / "runs" / "v3_003" / "results" / cross.SOURCE,
        "limit05": PROJECT / "runs" / "v3_003" / "results" / "calib_search_limit_0.5",
        "seed": 20270122,
    },
    "b1": {
        # Use the frozen uncalibrated b1 policy records.  The archived b1
        # cross025 and fixed result directories below remain the comparators.
        "source": PROJECT / "runs" / "v3_002" / "records" / "sol_soft_gate_b1",
        "fixture": B1_ROOT / "fixture.npz",
        "data": B1_ROOT / "data",
        "score": PROJECT / "runs" / "v3_002" / "src" / "score.py",
        "verify": PROJECT / "runs" / "v3_002" / "src" / "verify.py",
        "cross025": B1_ROOT / "results" / "cross_observation",
        "fixed": B1_ROOT / "results" / "multiplicative",
        "limit05": B1_ROOT / "results" / "calib_search_limit_0.5",
        "seed": 20270123,
    },
}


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


def reset(path: Path) -> None:
    if path.exists():
        shutil.rmtree(path)
    path.mkdir(parents=True, exist_ok=True)


def candidate_fits(row: dict, source_params: dict) -> tuple[list[dict], list[np.ndarray], dict]:
    """Return candidate params and public three-fold LOO errors."""
    p025, d025 = cross.calibrate(row, source_params)
    p05, d05 = nested.calibrate(row, source_params, "limit_0.5")
    pu, du = uncertainty.calibrate(row, source_params)
    pb, db = blend.calibrate(row, source_params, 0.75)
    # Refit each omitted-field pair under the blend75 family and combine the
    # 0.25 and 0.5 pair predictors with the candidate's declared lambda.  This
    # gives the blend candidate its own three public LOO errors, rather than
    # borrowing a held-out score or averaging evaluator outputs.  Candidate
    # parameters remain exactly blend.calibrate's aggregate parameters.
    e025 = np.asarray(d025["cross_fit_errors"], dtype=float)
    e05 = np.asarray(d05["errors"], dtype=float)
    eu = np.asarray(du["errors"], dtype=float)
    blend_family = db["family"]
    observed = row["observed"].astype(float)
    k_fields = row["k_fields"].astype(float)
    s_fields = row["s_fields"].astype(float)
    base_fields = row["base_fields"].astype(float)
    observation_indices = [int(x) for x in row["observation_indices"]]
    weights = nested.public_weights(k_fields, s_fields, base_fields, observation_indices)
    eb = []
    for held_out in range(3):
        p25, _ = nested.fit_pair(k_fields, s_fields, base_fields, observed,
                                 observation_indices, weights, held_out,
                                 blend_family, 0.25)
        p50, _ = nested.fit_pair(k_fields, s_fields, base_fields, observed,
                                 observation_indices, weights, held_out,
                                 blend_family, 0.50)
        alpha = 0.25 * p25.get("alpha", 0.5) + 0.75 * p50.get("alpha", 0.5)
        correction = 0.25 * p25.get("correction", 0.0) + 0.75 * p50.get("correction", 0.0)
        index = observation_indices[held_out]
        prediction = alpha * k_fields[index] + (1.0 - alpha) * s_fields[index]
        if blend_family == "mixture_plus_bias":
            prediction = prediction + correction
        elif blend_family == "mixture_plus_base_correction":
            prediction = prediction + correction * base_fields[index]
        eb.append(float(np.sqrt(np.mean((prediction - observed[held_out]) ** 2))))
    eb = np.asarray(eb, dtype=float)
    details = {
        "cross025": {"family": d025["selected_family"], "errors": e025.tolist()},
        "limit05": {"family": d05["selected_family"], "errors": e05.tolist()},
        "uncertainty": {"family": du["family"], "errors": eu.tolist()},
        "blend75": {"family": blend_family, "errors": eb.tolist(),
                    "blend_lambda": 0.75},
    }
    return [p025, p05, pu, pb], [e025, e05, eu, eb], details


def choose(errors: list[np.ndarray]) -> dict:
    means = np.asarray([float(np.mean(e)) for e in errors], dtype=float)
    ses = np.asarray([
        float(np.std(e, ddof=1) / np.sqrt(len(e))) if len(e) > 1 else 0.0
        for e in errors
    ], dtype=float)
    best_mean = int(np.argmin(means))
    cutoff = float(means[best_mean] + ses[best_mean])
    eligible = means <= cutoff + 1e-12
    chosen = next(i for i in range(len(CANDIDATE_NAMES)) if bool(eligible[i]))

    maxima = np.asarray([float(np.max(e)) for e in errors], dtype=float)
    best_worst = int(np.argmin(maxima))
    worst_margin = float(maxima[best_worst] + ses[best_worst])
    worst_eligible = maxima <= worst_margin + 1e-12
    worst_chosen = next(i for i in range(len(CANDIDATE_NAMES)) if bool(worst_eligible[i]))
    return {
        "means": means.tolist(), "se": ses.tolist(), "best_mean_index": best_mean,
        "one_se_cutoff": cutoff, "one_se_eligible": eligible.tolist(),
        "chosen_index": chosen, "chosen": CANDIDATE_NAMES[chosen],
        "maxima": maxima.tolist(), "best_worst_index": best_worst,
        "worst_case_margin_cutoff": worst_margin,
        "worst_case_eligible": worst_eligible.tolist(),
        "worst_case_chosen_index": worst_chosen,
        "worst_case_chosen": CANDIDATE_NAMES[worst_chosen],
        "order": list(CANDIDATE_NAMES),
        "rule": "min mean + one SE cutoff, then first eligible in fixed simplicity order",
        "worst_case_rule": "min max LOO error + one-SE margin, then first eligible in fixed simplicity order",
    }


def case_values(path: Path) -> dict[str, float]:
    with (path / "case_metrics.csv").open(newline="", encoding="utf-8") as handle:
        return {row["episode_id"]: float(row["program_rmse"]) for row in csv.DictReader(handle)}


def paired_stats(ours: dict[str, float], other: dict[str, float], seed: int) -> dict:
    ids = sorted(set(ours) & set(other))
    delta = np.asarray([ours[eid] - other[eid] for eid in ids], dtype=float)
    rng = np.random.default_rng(seed)
    draws = delta[rng.integers(0, len(delta), size=(BOOTSTRAP, len(delta)))].mean(axis=1)
    return {
        "n": int(len(delta)),
        "mean_delta_method_minus_comparator": float(delta.mean()),
        "ci95": [float(np.percentile(draws, 2.5)), float(np.percentile(draws, 97.5))],
        "improved_count": int(np.sum(delta < -1e-12)),
        "tied_count": int(np.sum(np.abs(delta) <= 1e-12)),
        "worsened_count": int(np.sum(delta > 1e-12)),
    }


def run_block(label: str, cfg: dict) -> dict:
    records = RECORD_ROOT / label
    results = RESULT_ROOT / label
    details_dir = DETAIL_ROOT / label
    reset(records)
    reset(results)
    reset(details_dir)
    fixture = cross.load_fixture(cfg["fixture"])
    rows = []
    counts = {name: 0 for name in CANDIDATE_NAMES}
    worst_counts = {name: 0 for name in CANDIDATE_NAMES}
    source = cfg["source"]
    for source_path in sorted(source.glob("test_*.json")):
        rec = json.loads(source_path.read_text(encoding="utf-8"))
        eid = rec["episode_id"]
        source_params = dict(rec["round3"]["final_model"].get("params", {}))
        params, errors, candidate_details = candidate_fits(fixture[eid], source_params)
        selection = choose(errors)
        chosen_index = int(selection["chosen_index"])
        chosen_name = selection["chosen"]
        counts[chosen_name] += 1
        worst_counts[selection["worst_case_chosen"]] += 1
        update = rec["round3"].setdefault("update", {})
        update["loo_one_se_selector"] = {
            **selection,
            "candidate_details": candidate_details,
            "private_truth_used": False,
            "heldout_target_used": False,
        }
        rec["round3"]["final_model"] = {
            "params": params[chosen_index],
            "code": MASK_CODE if "factor" in source_params else GAIN_CODE,
        }
        rec["round3_raw"] = json.dumps(rec["round3"], ensure_ascii=False)
        rec["runner"] = dict(rec.get("runner", {}), method=NAME,
                              fixture_only_selector=True, private_data_read_during_policy=False,
                              heldout_target_used_for_selection=False, action_frozen=True,
                              selector_rule=selection["rule"], bootstrap_seed=cfg["seed"])
        (records / source_path.name).write_text(json.dumps(rec, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        rows.append({"episode_id": eid, "chosen": chosen_name,
                     "worst_case_chosen": selection["worst_case_chosen"],
                     "means": selection["means"], "se": selection["se"],
                     "maxima": selection["maxima"], "one_se_cutoff": selection["one_se_cutoff"],
                     "one_se_eligible": selection["one_se_eligible"],
                     "worst_case_margin_cutoff": selection["worst_case_margin_cutoff"],
                     "worst_case_eligible": selection["worst_case_eligible"],
                     "candidate_details": candidate_details})
    (details_dir / "per_episode.json").write_text(json.dumps(rows, indent=2) + "\n", encoding="utf-8")
    log_path = details_dir / "selector.log"
    log_path.write_text(json.dumps({"label": label, "method": NAME, "counts": counts,
        "worst_case_counts": worst_counts, "private_truth_used_by_selector": False,
        "heldout_target_used_for_selection": False,
        "rule": "min mean LOO error plus one standard error, then first eligible in fixed order",
        "worst_case_rule": "min max LOO error plus the best candidate one-SE margin, then first eligible in fixed order"}, indent=2) + "\n", encoding="utf-8")
    subprocess.run([sys.executable, str(cfg["score"]), "--data", str(cfg["data"]), "--records", str(records),
                    "--out", str(results), "--seed", str(cfg["seed"]), "--bootstrap", "5000"], check=True)
    subprocess.run([sys.executable, str(cfg["verify"]), "--data", str(cfg["data"]), "--records", str(records),
                    "--results", str(results)], check=True)
    metrics = json.loads((results / "metrics.json").read_text(encoding="utf-8"))
    ours = case_values(results)
    cross_values = case_values(cfg["cross025"])
    fixed_values = case_values(cfg["fixed"])
    limit_values = case_values(cfg["limit05"])
    return {
        "block": label, "n": len(ours), "program_rmse": float(metrics["program_rmse_mean_valid"]),
        "action_rmse": float(metrics["action_value"]["agent_mean_rmse"]),
        "validity": metrics["scientific_loop"], "selector_counts": counts,
        "worst_case_counts": worst_counts,
        "paired_vs_cross025": paired_stats(ours, cross_values, cfg["seed"] + 101),
        "paired_vs_fixed": paired_stats(ours, fixed_values, cfg["seed"] + 202),
        "paired_vs_limit05": paired_stats(ours, limit_values, cfg["seed"] + 303),
        "records": str(records), "results": str(results), "details": str(details_dir),
        "fixture": str(cfg["fixture"]), "private_truth_used_by_selector": False,
        "heldout_target_used_for_selection": False,
    }


def main() -> None:
    reset(RECORD_ROOT)
    reset(RESULT_ROOT)
    reset(DETAIL_ROOT)
    summaries = [run_block(label, cfg) for label, cfg in BLOCKS.items()]
    output = {"method": NAME, "candidates": list(CANDIDATE_NAMES),
              "rule": "min mean LOO error plus one standard error, then first eligible in order cross025, limit05, uncertainty, blend75",
              "worst_case_diagnostic": "min max LOO error plus one-SE margin, same fixed order",
              "bootstrap_draws": BOOTSTRAP, "results": summaries}
    (ROOT / "LOO_ONE_SE_SELECTOR_RESULTS.json").write_text(json.dumps(output, indent=2) + "\n", encoding="utf-8")
    lines = [
        "# LOO one-standard-error selector audit", "",
        "The selector reads only the three public leave-one-observation-out errors for each episode and candidate. For blend75, each omitted field is refit under both public correction limits and the two predictions are combined with lambda 0.75 before computing its error. The primary rule finds the smallest mean LOO error, forms the minimum mean plus one sample standard error, keeps candidates inside that cutoff, and chooses the first eligible candidate in the pre-declared order cross025, limit05, uncertainty, blend75. A worst-case-margin diagnostic applies the same order to maximum LOO error plus the best candidate's one-SE margin. Neither rule reads private truth, held-out targets, or scorer output.", "",
        "| block | selector RMSE | vs cross025 CI | vs fixed CI | vs limit05 CI | one-SE counts | worst-case counts | validity |", "|---|---:|---|---|---|---|---|---|",
    ]
    for row in summaries:
        lines.append(f"| {row['block']} | {row['program_rmse']:.10f} | [{row['paired_vs_cross025']['ci95'][0]:.10f}, {row['paired_vs_cross025']['ci95'][1]:.10f}] | [{row['paired_vs_fixed']['ci95'][0]:.10f}, {row['paired_vs_fixed']['ci95'][1]:.10f}] | [{row['paired_vs_limit05']['ci95'][0]:.10f}, {row['paired_vs_limit05']['ci95'][1]:.10f}] | {row['selector_counts']} | {row['worst_case_counts']} | pair={row['validity']['valid_pair']:.1f}, program={row['validity']['program_valid']:.1f}, action={row['validity']['valid_action']:.1f} |")
    lines += ["", "Reproduction", "", "`python public_selector_replay.py`", "", "Official score.py and verify.py were run for v3_002, v3_003, and the frozen b1 compatibility block. No paper, slide, or delivery artifact was modified."]
    (ROOT / "LOO_ONE_SE_SELECTOR_AUDIT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
