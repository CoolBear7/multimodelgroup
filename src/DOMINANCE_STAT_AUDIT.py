from __future__ import annotations
import csv, hashlib, itertools, json, math, re, statistics
from pathlib import Path
from collections import Counter, defaultdict
import numpy as np

ROOT = Path(__file__).resolve().parent
BLOCKS = {
    "v3_002": {
        "run_results": ROOT / "PhysExplore_V2_Research_Handoff/PhysExplore/runs/v3_002/results",
        "records": ROOT / "PhysExplore_V2_Research_Handoff/PhysExplore/runs/v3_002/records/conformal_fusion_gate_v2",
        "fixture": ROOT / "PhysExplore_V2_Research_Handoff/PhysExplore/audits/fixtures/local_alpha_region_fixture_v3_002.npz",
        "baseline": {"cross025": "cross_observation_calibrator", "limit05": "calib_search_limit_0.5", "uncertainty": "uncertainty_aware_fusion", "fixed": "alt_spatial_multiplicative_weight"},
    },
    "v3_003": {
        "run_results": ROOT / "PhysExplore_V2_Research_Handoff/PhysExplore/runs/v3_003/results",
        "records": ROOT / "PhysExplore_V2_Research_Handoff/PhysExplore/runs/v3_003/records/conformal_fusion_gate_v2",
        "fixture": ROOT / "PhysExplore_V2_Research_Handoff/PhysExplore/audits/fixtures/local_alpha_region_fixture_v3_003.npz",
        "baseline": {"cross025": "cross_observation_calibrator", "limit05": "calib_search_limit_0.5", "uncertainty": "uncertainty_aware_fusion", "fixed": "alt_spatial_multiplicative_weight"},
    },
    "b1": {
        "run_results": ROOT / "risk_aware_b1_confirmation_tmp/results",
        "records": ROOT / "risk_aware_b1_confirmation_tmp/records/conformal_fusion_gate_v2",
        "fixture": ROOT / "risk_aware_b1_confirmation_tmp/fixture.npz",
        "baseline": {"cross025": "cross_observation", "limit05": "calib_search_limit_0.5", "uncertainty": "uncertainty_aware_fusion", "fixed": "multiplicative"},
    },
}
N_BOOT = 50000
N_PERM = 200000
TOL = 1e-10


def read_metrics(path: Path):
    with path.open(newline="", encoding="utf-8") as h:
        rows = list(csv.DictReader(h))
    out = {}
    for row in rows:
        eid = row["episode_id"]
        if eid in out:
            raise ValueError(f"duplicate episode_id in {path}: {eid}")
        out[eid] = {k: (float(v) if k in {"program_rmse", "agent_action_rmse", "fixed_rmse"} else v) for k,v in row.items()}
    return out


def exact_sign_p(wins: int, losses: int):
    n = wins + losses
    if n == 0:
        return 1.0
    k = min(wins, losses)
    tail = sum(math.comb(n, i) for i in range(k + 1)) / (2 ** n)
    return min(1.0, 2.0 * tail)


def permutation_p(d: np.ndarray, seed: int):
    d = np.asarray(d, dtype=float)
    nz = d[np.abs(d) > TOL]
    n = len(nz)
    obs = float(nz.mean()) if n else 0.0
    if n == 0:
        return {"p_two_sided": 1.0, "method": "exact_sign_flip", "draws": 1, "null_mean_observed": 0.0}
    if n <= 20:
        vals = np.empty(1 << n, dtype=float)
        for mask in range(1 << n):
            signs = np.where(((mask >> np.arange(n)) & 1) == 0, -1.0, 1.0)
            vals[mask] = float(np.mean(nz * signs))
        p = float(np.mean(np.abs(vals) >= abs(obs) - 1e-15))
        method = "exact_sign_flip"
        draws = len(vals)
    else:
        rng = np.random.default_rng(seed)
        signs = rng.choice(np.array([-1.0, 1.0]), size=(N_PERM, n))
        vals = (signs * nz[None, :]).mean(axis=1)
        p = float((np.count_nonzero(np.abs(vals) >= abs(obs) - 1e-15) + 1) / (N_PERM + 1))
        method = "monte_carlo_sign_flip"
        draws = N_PERM
    return {"p_two_sided": p, "method": method, "draws": draws, "non_tied_n": n, "null_mean_observed": obs}


def paired_stats(d: np.ndarray, seed: int):
    d = np.asarray(d, dtype=float)
    wins = int(np.count_nonzero(d < -TOL))  # gate has lower RMSE
    ties = int(np.count_nonzero(np.abs(d) <= TOL))
    losses = int(np.count_nonzero(d > TOL))
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(d), size=(N_BOOT, len(d)))
    means = d[idx].mean(axis=1)
    return {
        "n": int(len(d)), "wins_gate_lower_rmse": wins, "ties": ties,
        "losses_gate_higher_rmse": losses, "dominance_fraction_excluding_ties": float(wins/(wins+losses)) if wins+losses else 0.5,
        "mean_delta_gate_minus_comparator": float(d.mean()), "median_delta": float(np.median(d)),
        "min_delta": float(d.min()), "max_delta": float(d.max()),
        "bootstrap_mean_delta_ci95": [float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))],
        "bootstrap_probability_mean_delta_lt_zero": float(np.mean(means < 0)),
        "exact_sign_test_two_sided_p": exact_sign_p(wins, losses),
        "permutation_sign_flip": permutation_p(d, seed + 1),
    }


def fixture_fingerprints(path: Path):
    z = np.load(path, allow_pickle=False)
    ids = [str(x) for x in z["episode_id"]]
    rows = {}
    for i,eid in enumerate(ids):
        parts = []
        for k in ["observed", "observation_indices", "k_fields", "s_fields", "w_k", "noise_scale"]:
            if k not in z:
                continue
            arr = z[k][i if z[k].shape[0] != 1 else 0]
            # Compatibility fixtures differ in integer storage width while
            # representing the same observation indices.
            if k == "observation_indices":
                arr = np.asarray(arr, dtype=np.int64)
            parts.append(np.ascontiguousarray(arr).tobytes())
        if "base_fields" in z:
            arr = z["base_fields"][0 if z["base_fields"].shape[0] == 1 else i]
            parts.append(np.ascontiguousarray(arr).tobytes())
        rows[eid] = hashlib.sha256(b"".join(parts)).hexdigest()
    return ids, rows


def parse_records(block: str, cfg):
    files = sorted(cfg["records"].glob("test_*.json"))
    recs, details = {}, {}
    duplicate_filenames = []
    for p in files:
        d = json.loads(p.read_text(encoding="utf-8"))
        eid = d.get("episode_id")
        if eid in recs:
            duplicate_filenames.append(eid)
        recs[eid] = d
        details[eid] = d.get("round3", {}).get("update", {}).get("conformal_fusion_gate_v2", {})
    ids, fhash = fixture_fingerprints(cfg["fixture"])
    fixture_meta_path = cfg["fixture"].with_suffix(".json")
    fixture_meta = json.loads(fixture_meta_path.read_text(encoding="utf-8")) if fixture_meta_path.exists() else {}
    fixture_dups = [x for x,n in Counter(fhash.values()).items() if n > 1]
    checks = {"record_files": len(files), "record_unique_episode_ids": len(recs), "duplicate_record_episode_ids": duplicate_filenames,
              "fixture_rows": len(ids), "fixture_unique_episode_ids": len(set(ids)), "fixture_duplicate_episode_ids": [x for x,n in Counter(ids).items() if n>1],
              "fixture_duplicate_row_hashes": fixture_dups, "record_fixture_id_set_equal": set(recs) == set(ids),
              "fixture_metadata_exists": bool(fixture_meta), "fixture_metadata_contains_private_truth": fixture_meta.get("contains_private_truth") is False}
    rows = []
    consistency_failures = []
    for eid in sorted(recs):
        d = recs[eid]; det = details[eid]
        candidates = det.get("candidates", [])
        q = np.asarray(det.get("q_max", []), dtype=float)
        cov = np.asarray(det.get("coverage", []), dtype=float)
        errs = [np.asarray(c.get("errors", []), dtype=float) for c in candidates]
        radius = float(det.get("cross025_radius", np.nan))
        recomputed_cov = [float(np.mean(e <= radius + 1e-12)) if len(e) else np.nan for e in errs]
        recomputed_elig = [bool((c >= 2/3) and (qq <= 1.10*radius + 1e-12)) for c,qq in zip(recomputed_cov,q)]
        if recomputed_elig: recomputed_elig[0] = True
        eligible = [bool(x) for x in det.get("eligible", [])]
        chosen_idx = int(det.get("chosen_index", -999))
        expected_idx = min((i for i,x in enumerate(recomputed_elig) if x), key=lambda i:(q[i],i)) if recomputed_elig and any(recomputed_elig) else None
        raw_ok = False
        raw_full_ok = False
        try:
            raw_round3 = json.loads(d.get("round3_raw", "null"))
            raw_ok = raw_round3.get("update", {}).get("conformal_fusion_gate_v2") == det
            raw_full_ok = raw_round3 == d.get("round3")
        except Exception:
            raw_ok = False
            raw_full_ok = False
        source_dir = cfg["records"].parent.parent / "records" / "alt_spatial_multiplicative_weight"
        if block == "b1": source_dir = ROOT / "PhysExplore_V2_Research_Handoff/PhysExplore/runs/v3_002/records/sol_soft_gate_b1"
        source_path = source_dir / (eid + ".json")
        action_same = None
        source_exists = source_path.exists()
        if source_exists:
            sd = json.loads(source_path.read_text(encoding="utf-8"))
            action_same = (d.get("action_id"),d.get("action_index")) == (sd.get("action_id"),sd.get("action_index"))
        runner = d.get("runner", {})
        flags = {"private_data_read_during_policy": runner.get("private_data_read_during_policy"), "heldout_target_used_for_selection": runner.get("heldout_target_used_for_selection"), "fixture_only_selector": runner.get("fixture_only_selector"), "action_frozen": runner.get("action_frozen")}
        fail = []
        if len(candidates) != 3: fail.append("candidate_count")
        if len(q) != 3 or len(cov) != 3: fail.append("vector_length")
        if len(q) == 3 and abs(radius-q[0]) > 1e-9: fail.append("radius")
        if len(cov)==3 and np.max(np.abs(cov-np.asarray(recomputed_cov))) > 1e-9: fail.append("coverage")
        if eligible != recomputed_elig: fail.append("eligibility")
        if expected_idx is not None and chosen_idx != expected_idx: fail.append("chosen_index")
        if raw_ok is False: fail.append("round3_raw_mismatch")
        if raw_full_ok is False: fail.append("round3_raw_full_mismatch")
        if action_same is not True: fail.append("action_changed_or_source_missing")
        if flags.get("private_data_read_during_policy") is not False: fail.append("private_flag")
        if flags.get("heldout_target_used_for_selection") is not False: fail.append("heldout_flag")
        if flags.get("fixture_only_selector") is not True: fail.append("fixture_flag")
        consistency_failures.extend({"episode_id":eid,"failure":x} for x in fail)
        sorted_q = np.sort(q) if len(q) else np.array([])
        q_gap = float(sorted_q[1]-sorted_q[0]) if len(sorted_q)>=2 else np.nan
        chosen_errors = errs[chosen_idx] if 0 <= chosen_idx < len(errs) else np.array([])
        eligible_names = [str(c.get("candidate")) for c,x in zip(candidates, eligible) if x]
        rows.append({"block":block,"episode_id":eid,"chosen":det.get("chosen"),"chosen_index":chosen_idx,"cross025_radius":radius,
                     "q_cross025":float(q[0]) if len(q)>0 else np.nan,"q_limit05":float(q[1]) if len(q)>1 else np.nan,"q_uncertainty":float(q[2]) if len(q)>2 else np.nan,
                     "coverage_cross025":float(cov[0]) if len(cov)>0 else np.nan,"coverage_limit05":float(cov[1]) if len(cov)>1 else np.nan,"coverage_uncertainty":float(cov[2]) if len(cov)>2 else np.nan,
                     "chosen_loo_errors":json.dumps(chosen_errors.tolist(),separators=(",",":")),
                     "chosen_loo_mean":float(np.mean(chosen_errors)) if len(chosen_errors) else np.nan,
                     "chosen_coverage":float(cov[chosen_idx]) if 0 <= chosen_idx < len(cov) else np.nan,
                     "eligible_candidates":"|".join(eligible_names),"eligible_count":int(sum(eligible)),"fallback_cross025":bool(chosen_idx==0),"q_gap_best_second":q_gap,"action_same":bool(action_same),"round3_raw_exact":raw_ok,"round3_raw_full_exact":raw_full_ok,
                     "private_flag_false":flags.get("private_data_read_during_policy") is False,"heldout_flag_false":flags.get("heldout_target_used_for_selection") is False,
                     "fixture_only_flag":flags.get("fixture_only_selector") is True,"action_frozen_flag":flags.get("action_frozen") is True,
                     "consistency_failures":";".join(fail)})
    checks["selection_consistency_failures"] = consistency_failures
    checks["selection_consistency_pass"] = len(consistency_failures) == 0
    checks["actions_unchanged"] = all(r["action_same"] for r in rows)
    checks["round3_raw_exact_all"] = all(r["round3_raw_exact"] for r in rows)
    checks["round3_raw_full_exact_all"] = all(r["round3_raw_full_exact"] for r in rows)
    checks["runner_claims_all_pass"] = all(r["private_flag_false"] and r["heldout_flag_false"] and r["fixture_only_flag"] and r["action_frozen_flag"] for r in rows)
    return recs, details, checks, rows, fhash


def main():
    out_rows=[]; blocks_out={}; block_fingerprints={}
    for bi,(block,cfg) in enumerate(BLOCKS.items()):
        gate = read_metrics(cfg["run_results"] / "conformal_fusion_gate_v2/case_metrics.csv")
        recs, details, checks, diag_rows, fhash = parse_records(block,cfg)
        block_fingerprints[block] = {eid:fhash[eid] for eid in sorted(fhash)}
        comparisons={}
        for comp, dirname in cfg["baseline"].items():
            base = read_metrics(cfg["run_results"] / dirname / "case_metrics.csv")
            common=sorted(set(gate)&set(base))
            if set(gate)!=set(base):
                raise ValueError(f"ID mismatch {block} {comp}: gate={len(gate)} base={len(base)} common={len(common)}")
            d=np.asarray([gate[e]["program_rmse"]-base[e]["program_rmse"] for e in common],float)
            comparisons[comp] = paired_stats(d, 170001 + bi*100 + len(comparisons))
            for eid,delta in zip(common,d):
                out_rows.append({"block":block,"episode_id":eid,"comparator":comp,"gate_program_rmse":gate[eid]["program_rmse"],"comparator_program_rmse":base[eid]["program_rmse"],"delta_gate_minus_comparator":float(delta),"gate_wins":bool(delta < -TOL),"tie":bool(abs(delta)<=TOL),"gate_loses":bool(delta>TOL)})
        chosen = Counter(r["chosen"] for r in diag_rows)
        chosen_q = np.asarray([r["q_cross025"] if r["chosen_index"] == 0 else (r["q_limit05"] if r["chosen_index"] == 1 else r["q_uncertainty"]) for r in diag_rows], dtype=float)
        chosen_cov = np.asarray([r["chosen_coverage"] for r in diag_rows], dtype=float)
        chosen_loo = np.asarray([r["chosen_loo_mean"] for r in diag_rows], dtype=float)
        blocks_out[block] = {"n":len(gate),"comparisons":comparisons,"selection_counts":dict(chosen),"selection_diagnostics":checks,
                             "diagnostic_summary":{"q_gap_zero_count":sum(abs(r["q_gap_best_second"])<=1e-12 for r in diag_rows),
                                                   "coverage_below_2of3_any_count":sum(min(r[k] for k in ["coverage_cross025","coverage_limit05","coverage_uncertainty"])<2/3 for r in diag_rows),
                                                   "eligible_count_distribution":dict(Counter(str(r["eligible_count"]) for r in diag_rows)),
                                                   "chosen_q_max_range": [float(chosen_q.min()), float(chosen_q.max())],
                                                   "chosen_q_max_mean": float(chosen_q.mean()),
                                                   "chosen_loo_mean_range": [float(chosen_loo.min()), float(chosen_loo.max())],
                                                   "chosen_coverage_range": [float(chosen_cov.min()), float(chosen_cov.max())],
                                                   "chosen_coverage_mean": float(chosen_cov.mean()),
                                                   "fallback_cross025_count": int(sum(r["fallback_cross025"] for r in diag_rows))}}
    # Cross-block duplicate detection. b1 is compared against v3_002 row fingerprints and exact gate outputs.
    overlaps=[]
    for a,b in itertools.combinations(BLOCKS,2):
        common=sorted(set(block_fingerprints[a]) & set(block_fingerprints[b]))
        same=[eid for eid in common if block_fingerprints[a][eid] == block_fingerprints[b][eid]]
        overlaps.append({"blocks":[a,b],"episode_id_overlap_count":len(common),"fixture_exact_duplicate_count":len(same),"fixture_exact_duplicate_episode_ids":same})
    # Full duplicate row keys across case metrics and fixture. b1 should be exact duplicate of v3_002 first 16.
    duplicate_block_pairs=[x for x in overlaps if x["fixture_exact_duplicate_count"]>0]
    # Build unique pooled aggregate excluding b1 exact duplicates from v3_002.
    unique_rows=[]; seen=set()
    for row in out_rows:
        key=(row["episode_id"], block_fingerprints[row["block"]].get(row["episode_id"]), row["comparator"])
        if key in seen: continue
        seen.add(key); unique_rows.append(row)
    pooled={}
    for comp in sorted({r["comparator"] for r in unique_rows}):
        d=np.asarray([r["delta_gate_minus_comparator"] for r in unique_rows if r["comparator"]==comp],float)
        pooled[comp]=paired_stats(d,171000+len(pooled))
    result={"method":"dominance_stat_audit","created_utc":"2026-12-26T13:00:00Z","tolerance":TOL,
            "statistical_methods":{"episode_metric":"program_rmse from official case_metrics.csv, paired by episode_id","dominance":"gate wins when gate RMSE < comparator RMSE","sign_test":"exact two-sided binomial on non-tied episodes","permutation":"two-sided paired sign-flip test on non-tied deltas, exact for n<=20 and 200000 Monte Carlo draws otherwise","bootstrap":"50000 paired episode resamples, percentile 95% CI for mean delta"},
            "blocks":blocks_out,"cross_block_overlap":overlaps,"pooled_unique_episode_rows":len(unique_rows),"pooled_unique_comparisons":pooled,
            "duplicate_block_pairs":duplicate_block_pairs,"pooling_note":"b1 exact fixture rows duplicate v3_002 test_001..test_016 and is excluded from pooled unique summary; v3_003 has same labels but distinct fixture rows.",
            "leakage_review":{"selector_inputs":"frozen fixture fields plus source-record parameters","selection_excludes":"private truth, held-out target, scorer metrics","selection_flags_all_pass":all(x["selection_diagnostics"]["runner_claims_all_pass"] and x["selection_diagnostics"]["selection_consistency_pass"] for x in blocks_out.values()),"official_scorer_private_access":"score.py reads private test arrays after records are written for endpoint reporting. This is outside gate selection."}}
    (ROOT/"DOMINANCE_STAT_AUDIT_RESULTS.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    with (ROOT/"DOMINANCE_STAT_AUDIT_EPISODES.csv").open("w",newline="",encoding="utf-8") as h:
        fields=list(out_rows[0]); w=csv.DictWriter(h,fieldnames=fields); w.writeheader(); w.writerows(out_rows)
    with (ROOT/"DOMINANCE_STAT_AUDIT_CASES.csv").open("w",newline="",encoding="utf-8") as h:
        diag_all=[]
        for block,cfg in BLOCKS.items(): diag_all.extend(parse_records(block,cfg)[3])
        fields=list(diag_all[0]); w=csv.DictWriter(h,fieldnames=fields); w.writeheader(); w.writerows(diag_all)
    md=[]
    md += ["# Conformal gate dominance statistical audit", "", "This audit recomputes paired episode-level dominance from the official `case_metrics.csv` files. Gate wins mean lower `program_rmse`. Ties use an absolute tolerance of 1e-10. The exact sign test uses only win/loss directions, while the paired sign-flip permutation test uses the observed delta magnitudes.", "", "## Per-block results", "", "| block | comparator | n | gate wins | ties | gate losses | mean delta | bootstrap 95% CI | sign p | permutation p |", "|---|---|---:|---:|---:|---:|---:|---|---:|---:|"]
    for block in BLOCKS:
        for comp,s in blocks_out[block]["comparisons"].items():
            md.append(f"| {block} | {comp} | {s['n']} | {s['wins_gate_lower_rmse']} | {s['ties']} | {s['losses_gate_higher_rmse']} | {s['mean_delta_gate_minus_comparator']:.9f} | [{s['bootstrap_mean_delta_ci95'][0]:.9f}, {s['bootstrap_mean_delta_ci95'][1]:.9f}] | {s['exact_sign_test_two_sided_p']:.6g} | {s['permutation_sign_flip']['p_two_sided']:.6g} |")
    md += ["", "## Selection diagnostics", ""]
    for block in BLOCKS:
        b=blocks_out[block]; c=b["selection_diagnostics"]; ds=b["diagnostic_summary"]
        md += [f"### {block}", "", f"- Selected candidate counts {b['selection_counts']}", f"- Records {c['record_files']} with {c['record_unique_episode_ids']} unique episode IDs", f"- Fixture rows {c['fixture_rows']} with {c['fixture_unique_episode_ids']} unique IDs and {len(c['fixture_duplicate_row_hashes'])} duplicate row hashes", f"- Fixture metadata says `contains_private_truth=false` {c['fixture_metadata_contains_private_truth']}", f"- Record and fixture ID sets equal {c['record_fixture_id_set_equal']}", f"- Selection consistency checks pass {c['selection_consistency_pass']}", f"- Actions unchanged {c['actions_unchanged']}", f"- `round3_raw` nested detail exact {c['round3_raw_exact_all']}, full round3 exact {c['round3_raw_full_exact_all']}", f"- Runner leakage/action flags pass {c['runner_claims_all_pass']}", f"- Eligible-count distribution {ds['eligible_count_distribution']}", f"- Chosen q_max range/mean {ds['chosen_q_max_range']} / {ds['chosen_q_max_mean']:.9f}", f"- Chosen LOO-mean range {ds['chosen_loo_mean_range']}", f"- Chosen coverage range/mean {ds['chosen_coverage_range']} / {ds['chosen_coverage_mean']:.6f}", ""]
    md += ["## Cross-block duplication", "", "The b1 block repeats v3_002 test_001 through test_016 at the fixture-row level. Those rows are retained in per-block statistics and excluded from the pooled unique summary. v3_003 reuses episode labels but its fixture rows are distinct.", "", "| blocks | episode ID overlap | exact fixture duplicates |", "|---|---:|---:|"]
    for x in overlaps: md.append(f"| {' / '.join(x['blocks'])} | {x['episode_id_overlap_count']} | {x['fixture_exact_duplicate_count']} |")
    md += ["", "## Pooled unique summary", "", "| comparator | n | gate wins | ties | gate losses | mean delta | bootstrap 95% CI | sign p | permutation p |", "|---|---:|---:|---:|---:|---:|---|---:|---:|"]
    for comp,s in pooled.items(): md.append(f"| {comp} | {s['n']} | {s['wins_gate_lower_rmse']} | {s['ties']} | {s['losses_gate_higher_rmse']} | {s['mean_delta_gate_minus_comparator']:.9f} | [{s['bootstrap_mean_delta_ci95'][0]:.9f}, {s['bootstrap_mean_delta_ci95'][1]:.9f}] | {s['exact_sign_test_two_sided_p']:.6g} | {s['permutation_sign_flip']['p_two_sided']:.6g} |")
    md += ["", "## Leakage conclusion", "", "The gate and candidate selectors consume frozen fixture arrays and source-record parameters. Selection records carry `private_data_read_during_policy=false`, `heldout_target_used_for_selection=false`, `fixture_only_selector=true`, and `action_frozen=true` for every episode. The official scorer accesses private test arrays after selection to report held-out endpoint metrics. That scorer access is not part of policy selection.", "", "Reproduction command", "", "`python DOMINANCE_STAT_AUDIT.py`", ""]
    (ROOT/"DOMINANCE_STAT_AUDIT.md").write_text("\n".join(md),encoding="utf-8")
    print(json.dumps({"blocks":blocks_out,"overlap":overlaps,"pooled_n":len(unique_rows)},indent=2))

if __name__ == "__main__": main()
