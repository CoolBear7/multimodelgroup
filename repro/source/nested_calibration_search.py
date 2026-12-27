"""Search public-fixture calibration variants without touching the promoted method.

Each variant is scored in a fresh record/results directory. Selector logic only uses
the frozen observed-field fixture and source-record parameters. The official scorer
is used for the held-out program metric.
"""
from __future__ import annotations
import csv, json, shutil, subprocess, sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent / "PhysExplore_V2_Research_Handoff" / "PhysExplore"
SOURCE = "alt_spatial_multiplicative_weight"
BASE_FAMILIES = ("mixture", "mixture_plus_bias", "mixture_plus_base_correction")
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

def load_fixture(path):
    d = np.load(path, allow_pickle=False)
    ids = d["episode_id"].astype(str)
    b = d["base_fields"]
    return {str(ids[i]): {"observed": d["observed"][i],
                         "observation_indices": d["observation_indices"][i],
                         "k_fields": d["k_fields"][i],
                         "s_fields": d["s_fields"][i],
                         "base_fields": b[0 if b.shape[0] == 1 else i]}
            for i in range(len(ids))}

def public_weights(k, s, base, indices):
    out = []
    for i in indices:
        d = np.abs(k[i] - s[i])
        m = np.abs(base[i])
        out.append((1 + 2 * d / (d.mean() + 1e-8)) * (1 + .25 * m / (m.mean() + 1e-8)))
    return np.asarray(out, dtype=float)

def weighted_regression(design, target, weights):
    x = design.reshape(-1, design.shape[-1]).astype(float)
    y = target.reshape(-1).astype(float)
    w = weights.reshape(-1).astype(float)
    return np.linalg.lstsq(x * np.sqrt(w[:, None]), y * np.sqrt(w), rcond=None)[0]

def fit_pair(k, s, base, observed, indices, weights, held_out, family, limit):
    train = [j for j in range(3) if j != held_out]
    d = k[indices] - s[indices]
    y = observed - s[indices]
    if family == "mixture":
        num = float((weights[train] * d[train] * y[train]).sum())
        den = float((weights[train] * d[train] * d[train]).sum())
        params = {"alpha": float(np.clip(num / (den + 1e-12), 0, 1))}
    else:
        basis = np.ones_like(d) if family == "mixture_plus_bias" else base[indices]
        coef = weighted_regression(np.stack([d[train], basis[train]], axis=-1), y[train], weights[train])
        params = {"alpha": float(np.clip(coef[0], 0, 1)),
                  "correction": float(np.clip(coef[1], -limit, limit))}
    pred = params["alpha"] * k[indices[held_out]] + (1 - params["alpha"]) * s[indices[held_out]]
    if family == "mixture_plus_bias":
        pred = pred + params["correction"]
    elif family == "mixture_plus_base_correction":
        pred = pred + params["correction"] * base[indices[held_out]]
    return params, float(np.sqrt(np.mean((pred - observed[held_out]) ** 2)))

def calibrate(row, source_params, variant):
    obs = row["observed"].astype(float)
    k = row["k_fields"].astype(float)
    s = row["s_fields"].astype(float)
    base = row["base_fields"].astype(float)
    idx = [int(x) for x in row["observation_indices"]]
    weights = public_weights(k, s, base, idx)
    limit = float(variant.split("limit_")[1]) if variant.startswith("limit_") else .25
    fits = {}
    for family in BASE_FAMILIES:
        pair, errors = [], []
        for held_out in range(3):
            p, e = fit_pair(k, s, base, obs, idx, weights, held_out, family, limit)
            pair.append(p)
            errors.append(e)
        if variant == "robust_family":
            score = float(np.median(errors) + .5 * (np.percentile(errors, 75) - np.percentile(errors, 25)))
        elif variant == "worst_case_family":
            score = float(max(errors))
        else:
            score = float(np.mean(errors))
        fits[family] = {"score": score, "errors": errors, "pair_parameters": pair}
    family = min(BASE_FAMILIES, key=lambda x: (fits[x]["score"], BASE_FAMILIES.index(x)))
    chosen = fits[family]
    alpha = float(np.median([p["alpha"] for p in chosen["pair_parameters"]]))
    corr = float(np.median([p.get("correction", 0.) for p in chosen["pair_parameters"]]))
    if variant == "alpha_shrink_0.75":
        alpha = .75 * alpha + .25 * float(source_params.get("alpha", .5))
    elif variant == "alpha_shrink_0.5":
        alpha = .50 * alpha + .50 * float(source_params.get("alpha", .5))
    elif variant == "correction_shrink_0.5":
        corr *= .5
    params = dict(source_params, alpha=float(np.clip(alpha, 0, 1)))
    if family == "mixture_plus_bias":
        params["cross_offset"] = corr
    elif family == "mixture_plus_base_correction":
        params["cross_basecorr"] = corr
    return params, {"selected_family": family, "score": chosen["score"], "errors": chosen["errors"],
                    "alpha": params["alpha"], "correction": corr, "limit": limit}

def bootstrap_values(result_dir, seed):
    with (result_dir / "case_metrics.csv").open(newline="", encoding="utf-8") as h:
        vals = np.asarray([float(r["program_rmse"]) for r in csv.DictReader(h)], dtype=float)
    rng = np.random.default_rng(seed)
    draws = rng.integers(0, len(vals), size=(5000, len(vals)))
    means = vals[draws].mean(axis=1)
    return [float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))]

def paired_ci(ours, other, seed):
    with (ours / "case_metrics.csv").open(newline="", encoding="utf-8") as h:
        a = {r["episode_id"]: float(r["program_rmse"]) for r in csv.DictReader(h)}
    with (other / "case_metrics.csv").open(newline="", encoding="utf-8") as h:
        b = {r["episode_id"]: float(r["program_rmse"]) for r in csv.DictReader(h)}
    d = np.asarray([a[k] - b[k] for k in sorted(a)], dtype=float)
    rng = np.random.default_rng(seed)
    draws = rng.integers(0, len(d), size=(5000, len(d)))
    means = d[draws].mean(axis=1)
    return [float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))]

def run_variant(variant, split, seed):
    run = ROOT / "runs" / split
    source = run / "records" / SOURCE
    output = run / "records" / f"calib_search_{variant}"
    results = run / "results" / f"calib_search_{variant}"
    if output.exists(): shutil.rmtree(output)
    if results.exists(): shutil.rmtree(results)
    output.mkdir(parents=True)
    results.mkdir(parents=True)
    fixture_path = ROOT / "audits" / "fixtures" / f"local_alpha_region_fixture_{split}.npz"
    fixture = load_fixture(fixture_path)
    source_actions = {}
    rows = []
    for sp in sorted(source.glob("test_*.json")):
        rec = json.loads(sp.read_text(encoding="utf-8"))
        eid = rec["episode_id"]
        source_actions[eid] = (rec["action_id"], rec["action_index"])
        source_params = dict(rec["round3"]["final_model"].get("params", {}))
        params, detail = calibrate(fixture[eid], source_params, variant)
        r3 = rec["round3"]
        upd = r3.setdefault("update", {})
        upd.update({"calib_search_variant": variant, "calib_search_family": detail["selected_family"],
                    "calib_search_score": detail["score"], "calib_search_errors": detail["errors"],
                    "calib_search_alpha": detail["alpha"], "calib_search_correction": detail["correction"],
                    "calib_search_source": "public_fixture_only"})
        r3["final_model"] = {"params": params, "code": MASK_CODE if "factor" in source_params else GAIN_CODE}
        rec["round3"] = r3
        rec["round3_raw"] = json.dumps(r3, ensure_ascii=False)
        rec["runner"] = dict(rec.get("runner", {}), method=f"calib_search_{variant}",
                              private_data_read_during_policy=False, heldout_target_used_for_selection=False,
                              fixture_only_selector=True, action_frozen=True)
        (output / sp.name).write_text(json.dumps(rec, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        rows.append({"episode_id": eid, **detail})
    (run / "logs" / f"calib_search_{variant}.log").write_text(json.dumps({"variant": variant, "rows": rows,
        "private_truth_used_by_selector": False, "heldout_target_used_for_selection": False}, indent=2) + "\n", encoding="utf-8")
    subprocess.run([sys.executable, str(run / "src" / "score.py"), "--data", str(run / "data"), "--records", str(output), "--out", str(results), "--seed", str(seed), "--bootstrap", "5000"], check=True)
    subprocess.run([sys.executable, str(run / "src" / "verify.py"), "--data", str(run / "data"), "--records", str(output), "--results", str(results)], check=True)
    met = json.loads((results / "metrics.json").read_text())
    fixed = run / "results" / SOURCE
    return {"variant": variant, "split": split, "rmse": met["program_rmse_mean_valid"],
            "rmse_ci": bootstrap_values(results, seed + 100), "fixed_rmse": json.loads((fixed / "metrics.json").read_text())["program_rmse_mean_valid"],
            "paired_ci_vs_fixed": paired_ci(results, fixed, seed + 200),
            "valid_pair": met["scientific_loop"]["valid_pair"], "program_valid": met["scientific_loop"]["program_valid"],
            "valid_action": met["scientific_loop"]["valid_action"], "action_rmse": met["action_value"]["agent_mean_rmse"],
            "records": str(output), "results": str(results)}

def main():
    variants = ["limit_0.1", "limit_0.15", "limit_0.25", "limit_0.35", "limit_0.5",
                "alpha_shrink_0.75", "alpha_shrink_0.5", "correction_shrink_0.5",
                "robust_family", "worst_case_family"]
    all_results = []
    for variant in variants:
        for split, seed in (("v3_002", 20261224), ("v3_003", 20261225)):
            print("RUN", variant, split, flush=True)
            all_results.append(run_variant(variant, split, seed))
    out = Path(__file__).resolve().parent / "CALIBRATION_SEARCH_RESULTS.json"
    out.write_text(json.dumps(all_results, indent=2) + "\n", encoding="utf-8")
    lines = ["# Calibration variant search", "", "All selectors use only the frozen public observed-field fixture and source-record parameters. Official scorer and verifier were run for every fresh directory.", "", "| variant | split | RMSE | fixed RMSE | paired CI ours-fixed | validity |", "|---|---|---:|---:|---|---|"]
    for x in all_results:
        lines.append(f"| {x['variant']} | {x['split']} | {x['rmse']:.10f} | {x['fixed_rmse']:.10f} | [{x['paired_ci_vs_fixed'][0]:.10f}, {x['paired_ci_vs_fixed'][1]:.10f}] | pair={x['valid_pair']:.1f}, program={x['program_valid']:.1f}, action={x['valid_action']:.1f} |")
    (Path(__file__).resolve().parent / "CALIBRATION_SEARCH_AUDIT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps(all_results, indent=2))

if __name__ == "__main__":
    main()
