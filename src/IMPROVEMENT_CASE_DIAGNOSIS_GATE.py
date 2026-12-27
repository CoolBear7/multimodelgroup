"""Public-only diagnosis and a saturation-aware LOO gate experiment.

The gate is deliberately target-independent.  It switches from cross025 to
limit05 only when the selected cross025 family is at its correction bound,
the higher-limit correction has the same sign, and limit05 wins on both mean
and worst-fold public LOO error.  It then runs the official scorer and verify
in a new output tree.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import cross_observation_calibrator as cross  # noqa: E402
import nested_calibration_search as nested  # noqa: E402
import loo_one_se_selector as loo  # noqa: E402

OUT = ROOT / "IMPROVEMENT_CASE_DIAGNOSIS_OUTPUT"
REPORT_JSON = ROOT / "IMPROVEMENT_CASE_DIAGNOSIS_RESULTS.json"
CASES = {
    "v3_002": ["test_005", "test_029", "test_047"],
    "v3_003": ["test_005", "test_009"],
    "b1": ["test_005"],
}


def public_row(fixture: dict, episode_id: str) -> dict:
    return fixture[episode_id]


def diagnose(row: dict, source_params: dict) -> dict:
    params, errors, details = loo.candidate_fits(row, source_params)
    p25, d25 = cross.calibrate(row, source_params)
    p05, d05 = nested.calibrate(row, source_params, "limit_0.5")
    e25 = np.asarray(d25["cross_fit_errors"], dtype=float)
    e05 = np.asarray(d05["errors"], dtype=float)
    se05 = float(np.std(e05, ddof=1) / np.sqrt(len(e05)))
    correction25 = float(d25.get("final_correction", 0.0))
    correction05 = float(d05.get("correction", 0.0))
    selected_family = str(d25.get("selected_family", ""))
    saturated = bool(abs(correction25) >= 0.25 - 1e-9)
    same_sign = bool(correction25 * correction05 > 0.0)
    mean_gain = float(e25.mean() - e05.mean())
    max_gain = float(e25.max() - e05.max())
    # Mean gain must clear the limit05 one-SE, the worst public fold must
    # improve, and every public LOO fold must be no worse.  The per-fold
    # comparison uses a small numerical tolerance and is independent of target.
    per_fold_nonworsening = bool(
        e05.shape == e25.shape and np.all(e05 <= e25 + 1e-12)
    )
    choose_limit05 = bool(
        selected_family == "mixture_plus_base_correction"
        and saturated and same_sign and per_fold_nonworsening
        and mean_gain > se05 and max_gain > 0.0
    )
    return {
        "params": params,
        "candidate_params": [p25, p05, params[2], params[3]],
        "candidate_details": details,
        "selected_family_cross025": selected_family,
        "correction_cross025": correction25,
        "correction_limit05": correction05,
        "cross025_saturated": saturated,
        "same_sign_correction": same_sign,
        "limit05_mean_gain": mean_gain,
        "limit05_max_gain": max_gain,
        "limit05_se": se05,
        "limit05_per_fold_nonworsening": per_fold_nonworsening,
        "choose": "limit05" if choose_limit05 else "cross025",
        "choose_limit05": choose_limit05,
        "errors_cross025": e25.tolist(),
        "errors_limit05": e05.tolist(),
    }


def run_block(label: str, cfg: dict) -> dict:
    out_records = OUT / label / "records"
    out_results = OUT / label / "results"
    if out_records.parent.exists():
        shutil.rmtree(out_records.parent)
    out_records.mkdir(parents=True)
    out_results.mkdir(parents=True)
    fixture = cross.load_fixture(cfg["fixture"])
    rows = []
    for source_path in sorted(cfg["source"].glob("test_*.json")):
        rec = json.loads(source_path.read_text(encoding="utf-8"))
        eid = rec["episode_id"]
        source_params = dict(rec["round3"]["final_model"].get("params", {}))
        d = diagnose(public_row(fixture, eid), source_params)
        chosen_idx = 1 if d["choose_limit05"] else 0
        rec["round3"]["final_model"] = {
            "params": d["candidate_params"][chosen_idx],
            "code": loo.MASK_CODE if "factor" in source_params else loo.GAIN_CODE,
        }
        rec["round3"].setdefault("update", {})["improvement_case_diagnosis_gate"] = {
            k: v for k, v in d.items() if k not in {"params", "candidate_params"}
        }
        rec["round3_raw"] = json.dumps(rec["round3"], ensure_ascii=False)
        rec["runner"] = dict(
            rec.get("runner", {}), method="improvement_case_diagnosis_gate",
            fixture_only_selector=True, private_data_read_during_policy=False,
            heldout_target_used_for_selection=False, action_frozen=True,
            gate_rule="negative correction saturation plus LOO per-fold non-worsening, mean/SE, and max-fold dominance",
        )
        (out_records / source_path.name).write_text(
            json.dumps(rec, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        rows.append({"episode_id": eid, **{k: v for k, v in d.items() if k not in {"params", "candidate_params"}}})
    subprocess.run([
        sys.executable, str(cfg["score"]), "--data", str(cfg["data"]),
        "--records", str(out_records), "--out", str(out_results),
        "--seed", str(cfg["seed"]), "--bootstrap", "5000",
    ], check=True)
    subprocess.run([
        sys.executable, str(cfg["verify"]), "--data", str(cfg["data"]),
        "--records", str(out_records), "--results", str(out_results),
    ], check=True)
    metrics = json.loads((out_results / "metrics.json").read_text(encoding="utf-8"))
    return {
        "label": label,
        "n": len(rows),
        "diagnosis_rows": rows,
        "limit05_switch_count": sum(x["choose_limit05"] for x in rows),
        "program_rmse": metrics["program_rmse_mean_valid"],
        "action_rmse": metrics["action_value"]["agent_mean_rmse"],
        "valid_pair": metrics["scientific_loop"]["valid_pair"],
        "program_valid": metrics["scientific_loop"]["program_valid"],
        "valid_action": metrics["scientific_loop"]["valid_action"],
        "records": str(out_records),
        "results": str(out_results),
    }


def main() -> None:
    results = [run_block(label, loo.BLOCKS[label]) for label in CASES]
    REPORT_JSON.write_text(json.dumps({"method": "improvement_case_diagnosis_gate", "results": results}, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
