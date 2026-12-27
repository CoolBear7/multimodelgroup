"""Fixture-only uncertainty-aware fusion experiment.

This exploratory method is independent of nested_calibration_search. It fits
the same public candidate families on the three observed fields, but combines
leave-one-out parameters with inverse-validation-error weights and shrinks the
correction toward zero when the pair-fit dispersion is large. It never reads
private truth or held-out targets.
"""
from __future__ import annotations
import csv, json, shutil, subprocess, sys
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parent/"PhysExplore_V2_Research_Handoff"/"PhysExplore"
SOURCE="alt_spatial_multiplicative_weight"
OUTPUT="uncertainty_aware_fusion"
FAMILIES=("mixture","mixture_plus_bias","mixture_plus_base_correction")
GAIN_CODE='''def predict(action, params):
    base = nominal(action)
    k_field = base * params["gain_k"]
    s_field = base + params["bias_s"]
    prediction = params["alpha"] * k_field + (1.0 - params["alpha"]) * s_field
    return prediction + params.get("cross_offset", 0.0) + params.get("cross_basecorr", 0.0) * base
'''
MASK_CODE='''def predict(action, params):
    base = nominal(action)
    Y, X = np.indices((28, 28), dtype=np.float32)
    mask = np.exp(-((X - params["cx"]) ** 2 + (Y - params["cy"]) ** 2) / params["width"])
    k_field = base * (1.0 + params["factor"] * mask)
    s_field = base + params["bias"] * mask
    prediction = params["alpha"] * k_field + (1.0 - params["alpha"]) * s_field
    return prediction + params.get("cross_offset", 0.0) + params.get("cross_basecorr", 0.0) * base
'''

def weights(k,s,base,indices):
    out=[]
    for i in indices:
        d=np.abs(k[i]-s[i]); m=np.abs(base[i])
        out.append((1+2*d/(d.mean()+1e-8))*(1+.25*m/(m.mean()+1e-8)))
    return np.asarray(out,float)

def weighted_regression(design,target,w):
    x=design.reshape(-1,design.shape[-1]).astype(float); y=target.reshape(-1).astype(float); ww=w.reshape(-1).astype(float)
    return np.linalg.lstsq(x*np.sqrt(ww[:,None]),y*np.sqrt(ww),rcond=None)[0]

def fit_pair(k,s,base,obs,idx,w,held,fam):
    train=[j for j in range(3) if j!=held]; d=k[idx]-s[idx]; y=obs-s[idx]
    if fam=="mixture":
        num=float((w[train]*d[train]*y[train]).sum()); den=float((w[train]*d[train]*d[train]).sum())
        p={"alpha":float(np.clip(num/(den+1e-12),0,1))}
    else:
        basis=np.ones_like(d) if fam=="mixture_plus_bias" else base[idx]
        coef=weighted_regression(np.stack([d[train],basis[train]],axis=-1),y[train],w[train])
        p={"alpha":float(np.clip(coef[0],0,1)),"correction":float(np.clip(coef[1],-0.5,0.5))}
    pred=p["alpha"]*k[idx[held]]+(1-p["alpha"])*s[idx[held]]
    if fam=="mixture_plus_bias": pred=pred+p["correction"]
    elif fam=="mixture_plus_base_correction": pred=pred+p["correction"]*base[idx[held]]
    e=float(np.sqrt(np.mean((pred-obs[held])**2)))
    return p,e

def load(path):
    d=np.load(path,allow_pickle=False); ids=d["episode_id"].astype(str); b=d["base_fields"]
    return {str(ids[i]):{"observed":d["observed"][i],"observation_indices":d["observation_indices"][i],"k_fields":d["k_fields"][i],"s_fields":d["s_fields"][i],"base_fields":b[0 if b.shape[0]==1 else i]} for i in range(len(ids))}

def calibrate(row,source_params):
    obs=row["observed"].astype(float); k=row["k_fields"].astype(float); s=row["s_fields"].astype(float); base=row["base_fields"].astype(float); idx=[int(x) for x in row["observation_indices"]]; w=weights(k,s,base,idx)
    fits={}
    for fam in FAMILIES:
        ps=[]; es=[]
        for h in range(3):
            p,e=fit_pair(k,s,base,obs,idx,w,h,fam); ps.append(p); es.append(e)
        fits[fam]={"params":ps,"errors":np.asarray(es,float),"score":float(np.mean(es))}
    fam=min(FAMILIES,key=lambda f:(fits[f]["score"],FAMILIES.index(f))); q=fits[fam]
    # inverse-error weighting, with a floor so one fold cannot dominate
    inv=1.0/(q["errors"]+1e-4); inv=inv/inv.sum()
    alpha=float(np.sum(inv*np.asarray([p["alpha"] for p in q["params"]])))
    corr=float(np.sum(inv*np.asarray([p.get("correction",0.0) for p in q["params"]])))
    dispersion=float(np.sqrt(np.sum(inv*(np.asarray([p.get("correction",0.0) for p in q["params"]])-corr)**2)))
    # public uncertainty shrinkage. Larger fold dispersion receives stronger shrinkage.
    shrink=float(1.0/(1.0+dispersion/(float(np.median(q["errors"]))+1e-6)))
    corr*=shrink
    params=dict(source_params,alpha=alpha)
    if fam=="mixture_plus_bias": params["cross_offset"]=corr
    elif fam=="mixture_plus_base_correction": params["cross_basecorr"]=corr
    return params,{"family":fam,"errors":q["errors"].tolist(),"score":q["score"],"alpha":alpha,"raw_correction":float(np.sum(inv*np.asarray([p.get("correction",0.0) for p in q["params"]]))),"dispersion":dispersion,"shrink":shrink,"correction":corr}

def run_split(split,seed):
    run=ROOT/"runs"/split; src=run/"records"/SOURCE; out=run/"records"/OUTPUT; res=run/"results"/OUTPUT
    if out.exists(): shutil.rmtree(out)
    if res.exists(): shutil.rmtree(res)
    out.mkdir(parents=True); res.mkdir(parents=True)
    fixture=load(ROOT/"audits"/"fixtures"/f"local_alpha_region_fixture_{split}.npz"); rows=[]; counts={f:0 for f in FAMILIES}; actions={}
    for sp in sorted(src.glob("test_*.json")):
        rec=json.loads(sp.read_text(encoding="utf-8")); eid=rec["episode_id"]; actions[eid]=(rec["action_id"],rec["action_index"]); source_params=dict(rec["round3"]["final_model"].get("params",{})); params,det=calibrate(fixture[eid],source_params); counts[det["family"]]+=1
        r3=rec["round3"]; upd=r3.setdefault("update",{}); upd.update({"uncertainty_fusion_family":det["family"],"uncertainty_fusion_errors":det["errors"],"uncertainty_fusion_score":det["score"],"uncertainty_fusion_alpha":det["alpha"],"uncertainty_fusion_raw_correction":det["raw_correction"],"uncertainty_fusion_dispersion":det["dispersion"],"uncertainty_fusion_shrink":det["shrink"],"uncertainty_fusion_correction":det["correction"],"uncertainty_fusion_selection_source":"public_fixture_inverse_error_shrinkage"}); r3["final_model"]={"params":params,"code":MASK_CODE if "factor" in source_params else GAIN_CODE}; rec["round3"]=r3; rec["round3_raw"]=json.dumps(r3,ensure_ascii=False); rec.setdefault("runner",{}).update({"method":OUTPUT,"fixture_only_selector":True,"private_data_read_during_policy":False,"heldout_target_used_for_selection":False,"action_frozen":True}); (out/sp.name).write_text(json.dumps(rec,indent=2,ensure_ascii=False)+"\n",encoding="utf-8"); rows.append({"episode_id":eid,**det})
    (run/"logs"/f"{OUTPUT}.log").write_text(json.dumps({"method":OUTPUT,"counts":counts,"rows":rows,"private_truth_used_by_selector":False,"heldout_target_used_for_selection":False},indent=2)+"\n",encoding="utf-8")
    subprocess.run([sys.executable,str(run/"src"/"score.py"),"--data",str(run/"data"),"--records",str(out),"--out",str(res),"--seed",str(seed),"--bootstrap","5000"],check=True)
    subprocess.run([sys.executable,str(run/"src"/"verify.py"),"--data",str(run/"data"),"--records",str(out),"--results",str(res)],check=True)
    met=json.loads((res/"metrics.json").read_text()); fixed=json.loads((run/"results"/SOURCE/"metrics.json").read_text());
    return {"split":split,"rmse":met["program_rmse_mean_valid"],"fixed":fixed["program_rmse_mean_valid"],"valid_pair":met["scientific_loop"]["valid_pair"],"program_valid":met["scientific_loop"]["program_valid"],"valid_action":met["scientific_loop"]["valid_action"],"action_rmse":met["action_value"]["agent_mean_rmse"],"records":str(out),"results":str(res),"counts":counts}

def main():
    ans=[run_split("v3_002",20261224),run_split("v3_003",20261225)]; Path("UNCERTAINTY_AWARE_FUSION_RESULTS.json").write_text(json.dumps(ans,indent=2)+"\n"); print(json.dumps(ans,indent=2))
if __name__=="__main__": main()
