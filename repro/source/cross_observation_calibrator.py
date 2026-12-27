"""Fixture-only leave-one-observation-out calibration.

Each frozen row contains two initial fields, the selected-action field, and
public K/S candidate fields. Each candidate family is fit on two fields and
scored on the omitted field. The selected pair fits are aggregated by median.
No private store or held-out target is opened here.
"""
from __future__ import annotations
import json, shutil, subprocess, sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent / "PhysExplore_V2_Research_Handoff" / "PhysExplore"
SOURCE = "alt_spatial_multiplicative_weight"
OUTPUT_NAME = "cross_observation_calibrator"
FAMILIES = ("mixture", "mixture_plus_bias", "mixture_plus_base_correction")
CORRECTION_LIMIT = 0.25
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

def public_weights(k, s, base, indices):
    out=[]
    for i in indices:
        d=np.abs(k[i]-s[i]); m=np.abs(base[i])
        out.append((1+2*d/(d.mean()+1e-8))*(1+.25*m/(m.mean()+1e-8)))
    return np.asarray(out,dtype=float)

def weighted_regression(design, target, weights):
    x=design.reshape(-1,design.shape[-1]).astype(float); y=target.reshape(-1).astype(float); w=weights.reshape(-1).astype(float)
    return np.linalg.lstsq(x*np.sqrt(w[:,None]),y*np.sqrt(w),rcond=None)[0]

def fit_pair(k,s,base,observed,indices,weights,held_out,family):
    train=[j for j in range(3) if j!=held_out]; d=k[indices]-s[indices]; y=observed-s[indices]
    if family=="mixture":
        num=float((weights[train]*d[train]*y[train]).sum()); den=float((weights[train]*d[train]*d[train]).sum())
        params={"alpha":float(np.clip(num/(den+1e-12),0,1))}
    else:
        basis=np.ones_like(d) if family=="mixture_plus_bias" else base[indices]
        coef=weighted_regression(np.stack([d[train],basis[train]],axis=-1),y[train],weights[train])
        params={"alpha":float(np.clip(coef[0],0,1)),"correction":float(np.clip(coef[1], -CORRECTION_LIMIT, CORRECTION_LIMIT))}
    pred=params["alpha"]*k[indices[held_out]]+(1-params["alpha"])*s[indices[held_out]]
    if family=="mixture_plus_bias": pred=pred+params["correction"]
    elif family=="mixture_plus_base_correction": pred=pred+params["correction"]*base[indices[held_out]]
    return params,float(np.sqrt(np.mean((pred-observed[held_out])**2)))

def load_fixture(path):
    d=np.load(path,allow_pickle=False); ids=d["episode_id"].astype(str); b=d["base_fields"]
    return {str(ids[i]):{"observed":d["observed"][i],"observation_indices":d["observation_indices"][i],"k_fields":d["k_fields"][i],"s_fields":d["s_fields"][i],"base_fields":b[0 if b.shape[0]==1 else i]} for i in range(len(ids))}

def calibrate(fixture_row, source_params):
    obs=fixture_row["observed"].astype(float); k=fixture_row["k_fields"].astype(float); s=fixture_row["s_fields"].astype(float); base=fixture_row["base_fields"].astype(float); idx=[int(x) for x in fixture_row["observation_indices"]]; w=public_weights(k,s,base,idx)
    fits={}
    for family in FAMILIES:
        pair=[]; errors=[]
        for h in range(3):
            p,e=fit_pair(k,s,base,obs,idx,w,h,family); pair.append(p); errors.append(e)
        fits[family]={"score":float(np.mean(errors)),"errors":errors,"pair_parameters":pair}
    family=min(FAMILIES,key=lambda x:(fits[x]["score"],FAMILIES.index(x))); chosen=fits[family]
    alpha=float(np.median([p["alpha"] for p in chosen["pair_parameters"]])); corr=float(np.median([p.get("correction",0.) for p in chosen["pair_parameters"]]))
    params=dict(source_params,alpha=alpha)
    if family=="mixture_plus_bias": params["cross_offset"]=corr
    elif family=="mixture_plus_base_correction": params["cross_basecorr"]=corr
    details={"selected_family":family,"cross_fit_score":chosen["score"],"cross_fit_errors":chosen["errors"],"pair_parameters":chosen["pair_parameters"],"final_alpha":alpha,"final_correction":corr}
    return params,details

def run_split(split,seed):
    run=ROOT/"runs"/split; source=run/"records"/SOURCE; output=run/"records"/OUTPUT_NAME; results=run/"results"/OUTPUT_NAME
    if output.exists(): shutil.rmtree(output)
    if results.exists(): shutil.rmtree(results)
    output.mkdir(parents=True); results.mkdir(parents=True)
    fixture_path=ROOT/"audits"/"fixtures"/f"local_alpha_region_fixture_{split}.npz"; fixture=load_fixture(fixture_path); counts={x:0 for x in FAMILIES}; rows=[]; source_actions={}
    for sp in sorted(source.glob("test_*.json")):
        rec=json.loads(sp.read_text(encoding="utf-8")); eid=rec["episode_id"]; source_actions[eid]=(rec["action_id"],rec["action_index"]); source_params=dict(rec["round3"]["final_model"].get("params",{})); params,details=calibrate(fixture[eid],source_params); family=details["selected_family"]; counts[family]+=1
        r3=rec["round3"]; upd=r3.setdefault("update",{}); upd.update({"cross_observation_family":family,"cross_observation_fit_rmse":details["cross_fit_score"],"cross_observation_errors":details["cross_fit_errors"],"cross_observation_final_alpha":details["final_alpha"],"cross_observation_final_correction":details["final_correction"],"cross_observation_selection_source":"leave_one_observation_out_fixture"}); r3["final_model"]={"params":params,"code":MASK_CODE if "factor" in source_params else GAIN_CODE}; rec["round3"]=r3; rec["round3_raw"]=json.dumps(r3,ensure_ascii=False); rec.setdefault("runner",{}).update({"method":OUTPUT_NAME,"private_data_read_during_policy":False,"heldout_target_used_for_selection":False,"fixture_only_selector":True,"fixture_path":str(fixture_path.resolve()),"action_frozen":True,"cross_fit_observations":["initial_0","initial_1","selected_action"]}); (output/sp.name).write_text(json.dumps(rec,indent=2,ensure_ascii=False)+"\n",encoding="utf-8"); rows.append({"episode_id":eid,**details})
    (run/"logs"/f"{OUTPUT_NAME}.log").write_text(json.dumps({"method":OUTPUT_NAME,"fixture":str(fixture_path.resolve()),"private_truth_used_by_selector":False,"heldout_target_used_for_selection":False,"action_frozen":True,"selected_family_counts":counts,"rows":rows},indent=2)+"\n",encoding="utf-8")
    subprocess.run([sys.executable,str(run/"src"/"score.py"),"--data",str(run/"data"),"--records",str(output),"--out",str(results),"--seed",str(seed),"--bootstrap","5000"],check=True)
    subprocess.run([sys.executable,str(run/"src"/"verify.py"),"--data",str(run/"data"),"--records",str(output),"--results",str(results)],check=True)
    met=json.loads((results/"metrics.json").read_text()); fixed=json.loads((run/"results"/SOURCE/"metrics.json").read_text()); risk=json.loads((run/"results"/"risk_aware_model_ensemble"/"metrics.json").read_text()); unchanged=all((json.loads(p.read_text())["action_id"],json.loads(p.read_text())["action_index"])==source_actions[json.loads(p.read_text())["episode_id"]] for p in output.glob("test_*.json"))
    def bootstrap_ci(result_dir, seed_offset):
        import csv
        vals=[]
        with (result_dir/"case_metrics.csv").open(newline="", encoding="utf-8") as handle:
            for row in csv.DictReader(handle):
                vals.append(float(row["program_rmse"]))
        vals=np.asarray(vals,dtype=float); rng=np.random.default_rng(seed_offset); draws=rng.integers(0,len(vals),size=(5000,len(vals))); means=vals[draws].mean(axis=1)
        return [float(np.percentile(means,2.5)),float(np.percentile(means,97.5))]
    def paired_delta_ci(other_dir, seed_offset):
        import csv
        with (results/"case_metrics.csv").open(newline="", encoding="utf-8") as handle:
            ours={row["episode_id"]:float(row["program_rmse"]) for row in csv.DictReader(handle)}
        with (other_dir/"case_metrics.csv").open(newline="", encoding="utf-8") as handle:
            other={row["episode_id"]:float(row["program_rmse"]) for row in csv.DictReader(handle)}
        diff=np.asarray([ours[key]-other[key] for key in sorted(ours)],dtype=float)
        rng=np.random.default_rng(seed_offset); draws=rng.integers(0,len(diff),size=(5000,len(diff))); means=diff[draws].mean(axis=1)
        return [float(np.percentile(means,2.5)),float(np.percentile(means,97.5))]
    return {"split":split,"program_rmse":met["program_rmse_mean_valid"],"program_rmse_bootstrap_95":bootstrap_ci(results,seed+7000),"fixed_multiplicative_rmse":fixed["program_rmse_mean_valid"],"fixed_multiplicative_bootstrap_95":bootstrap_ci(run/"results"/SOURCE,seed+7100),"risk_aware_rmse":risk["program_rmse_mean_valid"],"risk_aware_bootstrap_95":bootstrap_ci(run/"results"/"risk_aware_model_ensemble",seed+7200),"delta_vs_fixed":met["program_rmse_mean_valid"]-fixed["program_rmse_mean_valid"],"paired_delta_vs_fixed_bootstrap_95":paired_delta_ci(run/"results"/SOURCE,seed+7300),"delta_vs_risk_aware":met["program_rmse_mean_valid"]-risk["program_rmse_mean_valid"],"paired_delta_vs_risk_aware_bootstrap_95":paired_delta_ci(run/"results"/"risk_aware_model_ensemble",seed+7400),"action_rmse":met["action_value"]["agent_mean_rmse"],"action_unchanged":unchanged,"valid_pair":met["scientific_loop"]["valid_pair"],"program_valid":met["scientific_loop"]["program_valid"],"valid_action":met["scientific_loop"]["valid_action"],"selected_family_counts":counts,"records":str(output),"results":str(results),"fixture":str(fixture_path)}

def main():
    results=[run_split("v3_002",20261224),run_split("v3_003",20261225)]; out=ROOT.parent.parent
    (out/"CROSS_OBSERVATION_CALIBRATION_RESULTS.json").write_text(json.dumps({"method":OUTPUT_NAME,"source":SOURCE,"correction_limit":CORRECTION_LIMIT,"families":list(FAMILIES),"results":results},indent=2)+"\n",encoding="utf-8")
    lines=["# Cross-observation calibration audit","","The selector fits each candidate family on two of three observed fields and evaluates the omitted field. It aggregates pair fits by median and consumes only frozen fixture fields plus source record metadata. It never opens private truth or held-out targets, and actions are copied unchanged. Correction coefficients are clipped to +/-0.25 before aggregation to prevent unstable extrapolation.","","| split | cross-fit RMSE | bootstrap 95% CI | paired delta CI vs fixed | paired delta CI vs risk-aware | fixed multiplicative | risk-aware ensemble | action unchanged | validity | selected families |","|---|---:|---|---|---|---:|---:|---|---|---|"]
    for x in results:
        c=", ".join(f"{k}={v}" for k,v in x["selected_family_counts"].items()); ci=x["program_rmse_bootstrap_95"]; cf=x["paired_delta_vs_fixed_bootstrap_95"]; cr=x["paired_delta_vs_risk_aware_bootstrap_95"]; lines.append(f"| {x['split']} | {x['program_rmse']:.10f} | [{ci[0]:.10f}, {ci[1]:.10f}] | [{cf[0]:.10f}, {cf[1]:.10f}] | [{cr[0]:.10f}, {cr[1]:.10f}] | {x['fixed_multiplicative_rmse']:.10f} | {x['risk_aware_rmse']:.10f} | {x['action_unchanged']} | pair={x['valid_pair']:.1f}, program={x['program_valid']:.1f}, action={x['valid_action']:.1f} | {c} |")
    lines += ["","## Reproduction","","`python public_selector_replay.py`","","Official score.py and verify.py run for both frozen splits with bootstrap 5000. The scorer is the only component that reports held-out RMSE."]
    (out/"CROSS_OBSERVATION_CALIBRATION_AUDIT.md").write_text("\n".join(lines)+"\n",encoding="utf-8"); print(json.dumps(results,indent=2))
if __name__=="__main__": main()
