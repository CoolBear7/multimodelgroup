"""Public-only convex blends of the fixed 0.25 and 0.5 calibration fits."""
from __future__ import annotations
import csv,json,shutil,subprocess,sys
from pathlib import Path
import numpy as np
import nested_calibration_search as n

ROOT=Path(__file__).resolve().parent; PROJ=ROOT/'PhysExplore_V2_Research_Handoff'/'PhysExplore'; SOURCE='alt_spatial_multiplicative_weight'
VARIANTS={'blend25':0.25,'blend50':0.50,'blend75':0.75}

def load(path):
 d=np.load(path,allow_pickle=False); ids=d['episode_id'].astype(str); b=d['base_fields']
 return {str(ids[i]):{'observed':d['observed'][i],'observation_indices':d['observation_indices'][i],'k_fields':d['k_fields'][i],'s_fields':d['s_fields'][i],'base_fields':b[0 if b.shape[0]==1 else i]} for i in range(len(ids))}

def calibrate(row, source_params, lam):
 p25,d25=n.calibrate(row,source_params,'limit_0.25'); p50,d50=n.calibrate(row,source_params,'limit_0.5')
 # Select family by the 0.5 public LOO score, then blend only compatible terms.
 family=d50['selected_family']; p=dict(source_params)
 p['alpha']=float(np.clip((1-lam)*p25.get('alpha',.5)+lam*p50.get('alpha',.5),0,1))
 if family=='mixture_plus_bias': p['cross_offset']=float((1-lam)*p25.get('cross_offset',0)+lam*p50.get('cross_offset',0))
 elif family=='mixture_plus_base_correction': p['cross_basecorr']=float((1-lam)*p25.get('cross_basecorr',0)+lam*p50.get('cross_basecorr',0))
 return p,{'family':family,'alpha':p['alpha'],'correction':p.get('cross_offset',p.get('cross_basecorr',0)),'d25':d25,'d50':d50}

def run(split,variant,seed):
 run=PROJ/'runs'/split; src=run/'records'/SOURCE; out=ROOT/'blend_calib_records'/split/variant; res=ROOT/'blend_calib_results'/split/variant
 if out.exists():shutil.rmtree(out)
 if res.exists():shutil.rmtree(res)
 out.mkdir(parents=True);res.mkdir(parents=True); fixture=load(PROJ/'audits'/'fixtures'/f'local_alpha_region_fixture_{split}.npz'); rows=[]
 for path in sorted(src.glob('test_*.json')):
  rec=json.loads(path.read_text()); eid=rec['episode_id']; sp=dict(rec['round3']['final_model'].get('params',{})); p,d=calibrate(fixture[eid],sp,VARIANTS[variant]); r3=rec['round3']; r3.setdefault('update',{}).update({'blend_variant':variant,'blend_family':d['family'],'blend_alpha':d['alpha'],'blend_correction':d['correction'],'blend_selector':'public_fixture_only'}); r3['final_model']={'params':p,'code':n.MASK_CODE if 'factor' in sp else n.GAIN_CODE}; rec['round3']=r3; rec['round3_raw']=json.dumps(r3); rec['runner']=dict(rec.get('runner',{}),method=f'blend_calib_{variant}',fixture_only_selector=True,private_data_read_during_policy=False,heldout_target_used_for_selection=False,action_frozen=True); (out/path.name).write_text(json.dumps(rec,indent=2)+'\n'); rows.append({'episode_id':eid,**{k:v for k,v in d.items() if k in ('family','alpha','correction')}})
 (ROOT/'blend_calib_details').mkdir(exist_ok=True); (ROOT/'blend_calib_details'/f'{split}_{variant}.json').write_text(json.dumps(rows,indent=2)+'\n')
 subprocess.run([sys.executable,str(PROJ/'runs'/'v3_002'/'src'/'score.py'),'--data',str(run/'data'),'--records',str(out),'--out',str(res),'--seed',str(seed),'--bootstrap','5000'],check=True)
 subprocess.run([sys.executable,str(PROJ/'runs'/'v3_002'/'src'/'verify.py'),'--data',str(run/'data'),'--records',str(out),'--results',str(res)],check=True)
 m=json.loads((res/'metrics.json').read_text()); return {'split':split,'variant':variant,'rmse':m['program_rmse_mean_valid'],'valid_pair':m['scientific_loop']['valid_pair'],'program_valid':m['scientific_loop']['program_valid'],'valid_action':m['scientific_loop']['valid_action'],'action_rmse':m['action_value']['agent_mean_rmse'],'records':str(out),'results':str(res)}

def main():
 ans=[]
 for v in VARIANTS:
  for s,seed in [('v3_002',20261224),('v3_003',20261225)]: print('RUN',v,s,flush=True); ans.append(run(s,v,seed))
 Path('BLEND_CALIBRATION_RESULTS.json').write_text(json.dumps(ans,indent=2)+'\n'); print(json.dumps(ans,indent=2))
if __name__=='__main__':main()
