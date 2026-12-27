"""Score agent conversations, actions and executable revisions."""
from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from hidden_physics import (  # noqa: E402
    CANDIDATE_ACTIONS,
    HELDOUT_ACTIONS,
    INITIAL_ACTIONS,
    N,
    Spec,
    candidate_bank,
    fields,
)
from safe_exec import run_program  # noqa: E402


# This is deliberately a small, fixed Monte Carlo budget.  Keeping it in the
# source (and recording it in metrics.json) makes the offline baseline exactly
# reproducible without relying on a model call or an unobserved field.
EIG_MC_SAMPLES = 256
EIG_SEED_OFFSET = 0


def args():
    p = argparse.ArgumentParser()
    p.add_argument("--data", type=Path, default=ROOT / "data")
    p.add_argument("--records", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--bootstrap", type=int, default=5000)
    p.add_argument("--seed", type=int, default=20261225)
    return p.parse_args()


def measurement(truth, seed, sigma, action_index):
    noise = np.random.default_rng(int(seed) + 1_000_003).normal(0, float(sigma), size=(len(CANDIDATE_ACTIONS), N, N)).astype(np.float32)
    return truth[2 + action_index] + noise[action_index]


def action_score(truth, initial, seed, sigma, action_index, bank_fields):
    c = measurement(truth, seed, sigma, action_index)
    observed = np.concatenate([initial, c[None]], axis=0)
    bank_observed = bank_fields[:, [0, 1, 2 + action_index]]
    errors = ((bank_observed - observed[None]) ** 2).mean(axis=(1, 2, 3))
    best = int(errors.argmin())
    prediction = bank_fields[best, 2 + len(CANDIDATE_ACTIONS):]
    target = truth[2 + len(CANDIDATE_ACTIONS):]
    return float(np.sqrt(((prediction - target) ** 2).mean())), best, c


def all_action_scores(truth, initial, seed, sigma, bank_fields):
    return np.asarray([action_score(truth, initial, seed, sigma, i, bank_fields)[0] for i in range(len(CANDIDATE_ACTIONS))], dtype=np.float32)


ACTION_TIE_ATOL = 1e-8


def action_tie_diagnostics(scores, eig_action, disagreement_action):
    """Summarize held-out action-score ties without affecting action selection."""
    values = np.asarray(scores, dtype=np.float64)
    minimum = float(np.min(values))
    tied = np.isclose(values, minimum, rtol=0.0, atol=ACTION_TIE_ATOL)

    def rank(action_index):
        # Competition rank gives all actions within the tie tolerance rank 1.
        value = float(values[int(action_index)])
        return int(np.sum(values < value - ACTION_TIE_ATOL) + 1)

    return {
        "action_min_tie_count": int(tied.sum()),
        "action_unique_best": int(tied.sum() == 1),
        "eig_is_min_tied": int(bool(tied[int(eig_action)])),
        "disagreement_is_min_tied": int(bool(tied[int(disagreement_action)])),
        "eig_rank": rank(eig_action),
        "disagreement_rank": rank(disagreement_action),
    }


def disagreement_action(initial, bank_fields):
    bank_observed = bank_fields[:, :2]
    errors = ((bank_observed - initial[None]) ** 2).mean(axis=(1, 2, 3))
    weights = np.exp(-np.clip(errors - errors.min(), 0, 30) / 0.0025)
    weights /= weights.sum()
    candidates = bank_fields[:, 2:2 + len(CANDIDATE_ACTIONS)]
    mean = np.einsum("m,mchw->chw", weights, candidates)
    variance = ((candidates - mean[None]) ** 2).mean(axis=(2, 3))
    return int((variance * weights[:, None]).sum(0).argmax())


def eig_model_action(initial, bank_fields, sigma, seed):
    """Choose the candidate with largest Gaussian-mixture expected information gain.

    The prior is the model posterior obtained from the two public initial
    fields.  For each candidate, observations are sampled from the posterior
    predictive mixture using the frozen candidate bank and known iid Gaussian
    noise.  The returned value is the Monte Carlo estimate of
    ``H(model | initial) - E_y H(model | initial, y)`` in nats.  No truth,
    private spec, or executable model is consulted here.
    """
    initial = np.asarray(initial, dtype=np.float64)
    bank = np.asarray(bank_fields, dtype=np.float64)
    if (
        bank.ndim != 4
        or initial.ndim != 3
        or bank.shape[0] == 0
        or bank.shape[1] < 2 + len(CANDIDATE_ACTIONS)
        or bank.shape[2:] != initial.shape[1:]
        or initial.shape[0] != 2
    ):
        raise ValueError("initial/bank_fields have incompatible shapes")
    noise_sigma = float(sigma)
    if not np.isfinite(noise_sigma) or noise_sigma <= 0:
        raise ValueError("sigma must be a finite positive number")

    # iid Gaussian likelihood for the public A/B initial observations.
    initial_residual = bank[:, :2] - initial[None]
    initial_sse = np.sum(initial_residual * initial_residual, axis=(1, 2, 3))
    log_prior = -0.5 * initial_sse / (noise_sigma * noise_sigma)
    log_prior -= np.max(log_prior)
    prior = np.exp(log_prior)
    prior_sum = float(prior.sum())
    prior = prior / prior_sum if prior_sum > 0 else np.full(len(prior), 1.0 / len(prior))
    log_prior = np.log(np.maximum(prior, np.finfo(np.float64).tiny))
    prior_entropy = -float(np.sum(prior * log_prior))

    rng = np.random.default_rng(int(seed) + EIG_SEED_OFFSET)
    n_models = bank.shape[0]
    n_samples = EIG_MC_SAMPLES
    eig_values = np.empty(len(CANDIDATE_ACTIONS), dtype=np.float64)
    for candidate_index in range(len(CANDIDATE_ACTIONS)):
        means = bank[:, 2 + candidate_index].reshape(n_models, -1)
        source_models = rng.choice(n_models, size=n_samples, p=prior)
        observations = means[source_models] + rng.normal(
            0.0, noise_sigma, size=(n_samples, means.shape[1])
        )
        # Evaluate p(model | initial, y) for every sampled y in log space.
        residual = observations[:, None, :] - means[None, :, :]
        log_likelihood = -0.5 * np.sum(residual * residual, axis=2) / (noise_sigma * noise_sigma)
        log_posterior = log_likelihood + log_prior[None, :]
        log_posterior -= np.max(log_posterior, axis=1, keepdims=True)
        posterior = np.exp(log_posterior)
        posterior /= np.sum(posterior, axis=1, keepdims=True)
        entropy = -np.sum(posterior * np.log(np.maximum(posterior, np.finfo(np.float64).tiny)), axis=1)
        eig_values[candidate_index] = prior_entropy - float(np.mean(entropy))
    return int(np.argmax(eig_values))


def boundary_rule_action(initial, nominal_initial, base_bank_fields):
    """A transparent residual-shape extension rule, fixed before test scoring."""
    residual = initial.mean(0) - nominal_initial.mean(0)
    edge = np.concatenate([residual[0], residual[-1], residual[:, 0], residual[:, -1]])
    interior = residual[4:-4, 4:-4]
    if abs(float(edge.mean())) > abs(float(interior.mean())) + 0.003:
        return 2  # early off-centre pulse is the predeclared boundary check
    return disagreement_action(initial, base_bank_fields)


def clean_code(code):
    if not isinstance(code, str):
        return ""
    code = code.strip()
    if code.startswith("```"):
        code = code.split("\n", 1)[1] if "\n" in code else code
        if code.endswith("```"):
            code = code[:-3]
    return code.strip()


def bootstrap(a, b, n, seed):
    delta = np.asarray(a) - np.asarray(b)
    rng = np.random.default_rng(seed)
    means = np.empty(n, dtype=np.float64)
    for i in range(n):
        means[i] = delta[rng.integers(0, len(delta), len(delta))].mean()
    return {"mean_fixed_minus_agent": float(delta.mean()), "lower_95": float(np.percentile(means, 2.5)), "upper_95": float(np.percentile(means, 97.5)), "improved": int((delta > 1e-8).sum()), "tied": int((np.abs(delta) <= 1e-8).sum()), "worsened": int((delta < -1e-8).sum())}


def main():
    cfg = args()
    cfg.out.mkdir(parents=True, exist_ok=True)
    dev = np.load(cfg.data / "private" / "dev.npz", allow_pickle=False)
    test = np.load(cfg.data / "private" / "test.npz", allow_pickle=False)
    bank_specs = candidate_bank()
    bank_base = fields(bank_specs[0])
    bank_fields = np.stack([fields(s, base=bank_base) for s in bank_specs]).astype(np.float32)
    extension_specs = bank_specs + [Spec("boundary_cooling", 0.22, 0, "ood")]
    extension_fields = np.stack([fields(s, base=bank_base) for s in extension_specs]).astype(np.float32)
    dev_scores = np.stack([all_action_scores(dev["truth"][i], dev["initial"][i], dev["seed"][i], dev["sigma"][i], bank_fields) for i in range(len(dev["seed"]))])
    fixed_action = int(dev_scores.mean(0).argmin())
    private_specs = json.loads((cfg.data / "private" / "specs.json").read_text(encoding="utf-8"))
    records = {}
    for path in sorted(cfg.records.glob("*.json")):
        record = json.loads(path.read_text(encoding="utf-8"))
        records[record["episode_id"]] = record
    case_rows = []
    agent_action_rmse = []
    fixed_rmse = []
    random_rmse = []
    disagreement_rmse = []
    eig_rmse = []
    oracle_rmse = []
    extension_rmse = []
    agent_action_ids = []
    fallback_flags = []
    action_min_tie_counts = []
    action_unique_best = []
    eig_min_tied = []
    disagreement_min_tied = []
    eig_ranks = []
    disagreement_ranks = []
    scientific = {"valid_pair": [], "scratch_valid": [], "valid_action": [], "predicted_separation": [], "falsification_success": [], "revision_correct": [], "equivalent_inconclusive": [], "program_valid": [], "program_rmse": []}
    for i in range(len(test["seed"])):
        episode_id = f"test_{i + 1:03d}"
        record = records.get(episode_id, {})
        truth, initial = test["truth"][i], test["initial"][i]
        spec_index = int(test["spec"][i])
        hidden = private_specs[spec_index]
        action_index = int(record.get("action_index", -1))
        valid_action = 0 <= action_index < len(CANDIDATE_ACTIONS)
        if not valid_action:
            action_index = 0
        scores = all_action_scores(truth, initial, test["seed"][i], test["sigma"][i], bank_fields)
        agent_rmse, _, measured = action_score(truth, initial, test["seed"][i], test["sigma"][i], action_index, bank_fields)
        fixed = float(scores[fixed_action])
        random_action = int(np.random.default_rng(int(test["seed"][i]) + 4242).integers(len(CANDIDATE_ACTIONS)))
        disagreement = disagreement_action(initial, bank_fields)
        eig_action = eig_model_action(initial, bank_fields, test["sigma"][i], test["seed"][i])
        extension_action = boundary_rule_action(initial, bank_fields[0, :2], bank_fields)
        random_value = float(scores[random_action])
        disagreement_value = float(scores[disagreement])
        eig_value = float(scores[eig_action])
        oracle_value = float(scores.min())
        extension_value = float(action_score(truth, initial, test["seed"][i], test["sigma"][i], extension_action, extension_fields)[0])
        # Evaluation-only diagnostics. These held-out scores never feed either selector.
        action_diag = action_tie_diagnostics(scores, eig_action, disagreement)
        agent_action_rmse.append(agent_rmse)
        agent_action_ids.append(f"C{action_index + 1:02d}")
        fixed_rmse.append(fixed)
        random_rmse.append(random_value)
        disagreement_rmse.append(disagreement_value)
        eig_rmse.append(eig_value)
        oracle_rmse.append(oracle_value)
        extension_rmse.append(extension_value)
        action_min_tie_counts.append(action_diag["action_min_tie_count"])
        action_unique_best.append(action_diag["action_unique_best"])
        eig_min_tied.append(action_diag["eig_is_min_tied"])
        disagreement_min_tied.append(action_diag["disagreement_is_min_tied"])
        eig_ranks.append(action_diag["eig_rank"])
        disagreement_ranks.append(action_diag["disagreement_rank"])
        r1 = record.get("round1") or {}
        selection = record.get("round2") or {}
        fallback_flags.append(bool((selection.get("fallback_flag", False) if isinstance(selection, dict) else False)))
        exp = selection.get("experiment") if isinstance(selection, dict) else {}
        exp = exp if isinstance(exp, dict) else {}
        current = r1.get("current_hypothesis") if isinstance(r1, dict) else {}
        competitor = r1.get("competitor") if isinstance(r1, dict) else {}
        valid_pair = bool(current and competitor and current.get("name") and competitor.get("name") and current.get("name") != competitor.get("name"))
        scratch_valid = int(bool((record.get("scratch") or {}).get("valid", False)))
        try:
            pred_a = float(exp.get("predicted_current_mean"))
            pred_b = float(exp.get("predicted_competitor_mean"))
            pred_sep = abs(pred_a - pred_b)
        except (TypeError, ValueError):
            pred_a = pred_b = float("nan")
            pred_sep = float("nan")
        r3 = record.get("round3") or {}
        update = r3.get("update") if isinstance(r3, dict) else {}
        verdict = str((update or {}).get("verdict", "")).lower()
        equivalent = hidden["category"] == "equivalent"
        if equivalent:
            revision_correct = verdict == "inconclusive"
        elif np.isfinite(pred_a) and np.isfinite(pred_b):
            measured_mean = float(measured.mean())
            expected = "hypothesis" if abs(measured_mean - pred_a) <= abs(measured_mean - pred_b) else "competitor"
            revision_correct = verdict == expected
        else:
            revision_correct = False
        falsification_success = int((not equivalent) and revision_correct and np.isfinite(pred_sep) and pred_sep >= 0.002)
        final = r3.get("final_model") if isinstance(r3, dict) else {}
        final = final if isinstance(final, dict) else {}
        code = clean_code(final.get("code"))
        params = final.get("params") if isinstance(final.get("params"), dict) else {}
        program_valid = 0
        program_rmse = float("nan")
        program_fit_rmse = float("nan")
        if code:
            predictions, info = run_program(code, params, INITIAL_ACTIONS + (CANDIDATE_ACTIONS[action_index],) + HELDOUT_ACTIONS)
            if info.get("valid"):
                program_valid = 1
                pred = np.stack(predictions)
                observed = np.concatenate([initial, measured[None]])
                program_fit_rmse = float(np.sqrt(((pred[:3] - observed) ** 2).mean()))
                program_rmse = float(np.sqrt(((pred[3:] - truth[2 + len(CANDIDATE_ACTIONS):]) ** 2).mean()))
        scientific["valid_pair"].append(int(valid_pair))
        scientific["scratch_valid"].append(scratch_valid)
        scientific["valid_action"].append(int(valid_action))
        scientific["predicted_separation"].append(float(pred_sep) if np.isfinite(pred_sep) else 0.0)
        scientific["falsification_success"].append(falsification_success)
        scientific["revision_correct"].append(int(revision_correct))
        scientific["equivalent_inconclusive"].append(int(revision_correct) if equivalent else 0)
        scientific["program_valid"].append(program_valid)
        scientific["program_rmse"].append(program_rmse)
        case_rows.append({"episode_id": episode_id, "family": hidden["family"], "category": hidden["category"], "sigma": float(test["sigma"][i]), "agent_action": action_index, "fixed_action": fixed_action, "random_action": random_action, "disagreement_action": disagreement, "eig_action": eig_action, "rule_extension_action": extension_action, "agent_action_rmse": agent_rmse, "fixed_rmse": fixed, "random_rmse": random_value, "disagreement_rmse": disagreement_value, "eig_rmse": eig_value, "rule_extension_rmse": extension_value, "oracle_rmse": oracle_value, **action_diag, "valid_pair": int(valid_pair), "scratch_valid": scratch_valid, "valid_action": int(valid_action), "predicted_separation": float(pred_sep) if np.isfinite(pred_sep) else "", "falsification_success": falsification_success, "revision_correct": int(revision_correct), "program_valid": program_valid, "program_fit_rmse": program_fit_rmse, "program_rmse": program_rmse})
    metrics = {
        "fixed_action": fixed_action,
        "fixed_action_spec": list(CANDIDATE_ACTIONS[fixed_action]),
        "n": len(case_rows),
        "scientific_loop": {k: float(np.mean(v)) for k, v in scientific.items() if k != "program_rmse"},
        "calibration": {
            "equivalent_episode_count": int(sum(r["category"] == "equivalent" for r in case_rows)),
            "equivalent_inconclusive_rate": float(np.mean([r["revision_correct"] for r in case_rows if r["category"] == "equivalent"])) if any(r["category"] == "equivalent" for r in case_rows) else None,
            "distinguishable_revision_accuracy": float(np.mean([r["revision_correct"] for r in case_rows if r["category"] != "equivalent"])) if any(r["category"] != "equivalent" for r in case_rows) else None,
        },
        "program_rmse_mean_valid": float(np.nanmean(scientific["program_rmse"])) if np.any(np.isfinite(scientific["program_rmse"])) else None,
        "action_value": {"agent_mean_rmse": float(np.mean(agent_action_rmse)), "fixed_mean_rmse": float(np.mean(fixed_rmse)), "random_mean_rmse": float(np.mean(random_rmse)), "disagreement_mean_rmse": float(np.mean(disagreement_rmse)), "eig_mean_rmse": float(np.mean(eig_rmse)), "rule_extension_mean_rmse": float(np.mean(extension_rmse)), "oracle_mean_rmse": float(np.mean(oracle_rmse)), "eig_params": {"mc_samples": EIG_MC_SAMPLES, "seed_offset": EIG_SEED_OFFSET, "seed_source": "episode_seed", "likelihood": "iid_gaussian_full_field", "initial_observations": 2, "entropy_units": "nats"}, "paired_fixed_minus_agent": bootstrap(fixed_rmse, agent_action_rmse, cfg.bootstrap, cfg.seed)},
        "action_distribution": {"agent_selected_counts": dict(sorted(Counter(agent_action_ids).items())), "agent_selected_rates": {k: float(v / len(agent_action_ids)) for k, v in sorted(Counter(agent_action_ids).items())}, "fallback_true_count": int(sum(fallback_flags)), "fallback_rate": float(np.mean(fallback_flags)) if fallback_flags else 0.0},
        "action_diagnostics": {"mean_action_min_tie_count": float(np.mean(action_min_tie_counts)), "unique_best_rate": float(np.mean(action_unique_best)), "eig_min_tied_rate": float(np.mean(eig_min_tied)), "disagreement_min_tied_rate": float(np.mean(disagreement_min_tied)), "mean_eig_rank": float(np.mean(eig_ranks)), "mean_disagreement_rank": float(np.mean(disagreement_ranks)), "tie_atol": ACTION_TIE_ATOL, "rank_definition": "1 + count(score < selected_score - tie_atol)"},
        "model": next(iter(records.values()), {}).get("model"),
        "model_revision": next(iter(records.values()), {}).get("model_revision"),
        "records": str(cfg.records.resolve()),
    }
    (cfg.out / "metrics.json").write_text(json.dumps(metrics, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    with (cfg.out / "case_metrics.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=case_rows[0].keys())
        writer.writeheader()
        writer.writerows(case_rows)
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
