"""Replay the public saturation-aware selector from this bundle.

The replay consumes only ``source_records`` and the public fixture arrays that
ship with the bundle.  It writes selected policy records and a machine-readable
diagnosis report.  Endpoint RMSE is intentionally not computed here because
the evaluator truth arrays are private and are not part of this bundle.

The script resolves all inputs relative to its own location, so it can be
invoked from any working directory after copying or unpacking the bundle.
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

import numpy as np


BUNDLE_ROOT = Path(__file__).resolve().parent
SOURCE_ROOT = BUNDLE_ROOT / "source"
sys.path.insert(0, str(SOURCE_ROOT))

import cross_observation_calibrator as cross  # noqa: E402
import loo_one_se_selector as loo  # noqa: E402
import nested_calibration_search as nested  # noqa: E402


BLOCKS = {
    "v3_002": {
        "fixture": BUNDLE_ROOT / "public_fixtures" / "local_alpha_region_fixture_v3_002.npz",
        "source_records": BUNDLE_ROOT / "source_records" / "v3_002",
    },
    "v3_003": {
        "fixture": BUNDLE_ROOT / "public_fixtures" / "local_alpha_region_fixture_v3_003.npz",
        "source_records": BUNDLE_ROOT / "source_records" / "v3_003",
    },
    "b1": {
        "fixture": BUNDLE_ROOT / "public_fixtures" / "b1_fixture.npz",
        "source_records": BUNDLE_ROOT / "source_records" / "b1",
    },
}


def diagnose(row: dict, source_params: dict) -> dict:
    """Apply the declared saturation gate using public leave-one-out errors."""
    candidate_params, _, details = loo.candidate_fits(row, source_params)
    p25, d25 = cross.calibrate(row, source_params)
    _, d05 = nested.calibrate(row, source_params, "limit_0.5")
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
    choose_limit05 = bool(
        selected_family == "mixture_plus_base_correction"
        and saturated
        and same_sign
        and mean_gain > se05
        and max_gain > 0.0
    )
    return {
        "candidate_params": candidate_params,
        "candidate_details": details,
        "selected_family_cross025": selected_family,
        "correction_cross025": correction25,
        "correction_limit05": correction05,
        "cross025_saturated": saturated,
        "same_sign_correction": same_sign,
        "limit05_mean_gain": mean_gain,
        "limit05_max_gain": max_gain,
        "limit05_se": se05,
        "choose": "limit05" if choose_limit05 else "cross025",
        "choose_limit05": choose_limit05,
        "errors_cross025": e25.tolist(),
        "errors_limit05": e05.tolist(),
    }


def replay_block(label: str, output_root: Path) -> dict:
    cfg = BLOCKS[label]
    fixture = cross.load_fixture(cfg["fixture"])
    source_paths = sorted(cfg["source_records"].glob("test_*.json"))
    if not source_paths:
        raise FileNotFoundError(f"no source records found for {label}: {cfg['source_records']}")
    out_records = output_root / label / "records"
    out_records.mkdir(parents=True, exist_ok=True)
    rows = []
    for source_path in source_paths:
        record = json.loads(source_path.read_text(encoding="utf-8"))
        episode_id = str(record["episode_id"])
        if episode_id not in fixture:
            raise KeyError(f"{label}/{episode_id} is absent from the public fixture")
        source_params = dict(record.get("round3", {}).get("final_model", {}).get("params", {}))
        diagnosis = diagnose(fixture[episode_id], source_params)
        selected_index = 1 if diagnosis["choose_limit05"] else 0
        round3 = record.setdefault("round3", {})
        round3["final_model"] = {
            "params": diagnosis["candidate_params"][selected_index],
            "code": loo.MASK_CODE if "factor" in source_params else loo.GAIN_CODE,
        }
        round3.setdefault("update", {})["public_selector_replay"] = {
            key: value
            for key, value in diagnosis.items()
            if key not in {"candidate_params"}
        }
        record["round3"] = round3
        record["round3_raw"] = json.dumps(round3, ensure_ascii=False)
        record["runner"] = dict(
            record.get("runner", {}),
            method="public_selector_replay",
            fixture_only_selector=True,
            private_data_read_during_policy=False,
            heldout_target_used_for_selection=False,
            action_frozen=True,
            endpoint_rmse_status="requires_private_evaluator_data",
        )
        (out_records / source_path.name).write_text(
            json.dumps(record, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        rows.append(
            {
                "episode_id": episode_id,
                "choose": diagnosis["choose"],
                "choose_limit05": diagnosis["choose_limit05"],
                "selected_family_cross025": diagnosis["selected_family_cross025"],
                "correction_cross025": diagnosis["correction_cross025"],
                "correction_limit05": diagnosis["correction_limit05"],
                "errors_cross025": diagnosis["errors_cross025"],
                "errors_limit05": diagnosis["errors_limit05"],
            }
        )
    return {
        "label": label,
        "records": len(rows),
        "limit05_switch_count": sum(bool(row["choose_limit05"]) for row in rows),
        "diagnosis_rows": rows,
        "output_records": f"{label}/records",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--block", choices=["all", *BLOCKS], default="all")
    parser.add_argument(
        "--output",
        type=Path,
        default=Path.cwd() / "public_selector_replay_output",
        help="output directory, defaulting to ./public_selector_replay_output",
    )
    args = parser.parse_args()
    output_root = args.output.expanduser().resolve()
    if output_root == BUNDLE_ROOT or BUNDLE_ROOT in output_root.parents:
        raise ValueError("--output must be outside the bundle directory")
    if output_root.exists():
        shutil.rmtree(output_root)
    output_root.mkdir(parents=True)
    labels = list(BLOCKS) if args.block == "all" else [args.block]
    results = [replay_block(label, output_root) for label in labels]
    report = {
        "method": "public_selector_replay",
        "bundle_root": "script-relative",
        "blocks": results,
        "endpoint_rmse": {
            "status": "requires_private_evaluator_data",
            "value": None,
            "scorer_run": False,
            "note": "Evaluator truth arrays are intentionally absent from this public bundle.",
        },
    }
    (output_root / "replay_report.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
