from __future__ import annotations
import json
import hashlib
import re
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
errors = []
files = [p for p in ROOT.rglob('*') if p.is_file()]
absolute_path_hits = []
for p in files:
    if p.suffix.lower() in {'.json','.md','.txt','.py','.csv'}:
        text = p.read_text(encoding='utf-8', errors='ignore')
        if re.search(r'[A-Za-z]:\\\\[A-Za-z0-9_.-]+(?:\\\\|/)', text):
            absolute_path_hits.append(p.relative_to(ROOT).as_posix())
# Private evaluator files must never be present in the draft bundle.
for p in files:
    rel = p.relative_to(ROOT).as_posix().lower()
    if any(tok in rel for tok in ('/private/', '\\private\\', 'hidden_truth', 'secret')):
        errors.append(f'private-looking path: {rel}')
    if p.suffix.lower() == '.npz' and not rel.startswith('public_fixtures/'):
        errors.append(f'npz outside public_fixtures: {rel}')
# Public fixture key allow-list and basic shape checks.
for p in sorted((ROOT/'public_fixtures').glob('*.npz')):
    d = np.load(p, allow_pickle=False)
    expected = {'episode_id','observed','observation_indices','k_fields','s_fields','base_fields','w_k','noise_scale'}
    if set(d.files) != expected:
        errors.append(f'fixture keys differ: {p.name}: {d.files}')
    if 'observed' in d and d['observed'].ndim != 4:
        errors.append(f'fixture observed shape: {p.name}')
    meta = p.with_suffix('.json') if p.name != 'b1_fixture.npz' else p.with_name('b1_fixture.json')
    if meta.exists():
        declared = json.loads(meta.read_text(encoding='utf-8')).get('sha256')
        actual = hashlib.sha256(p.read_bytes()).hexdigest()
        if declared and declared != actual:
            errors.append(f'fixture sha256 mismatch: {p.name}')
# Records must be public-policy records and preserve actions.
for block, expected_n in [('v3_002',48),('v3_003',48),('b1',16)]:
    recs = sorted((ROOT/'records'/block).glob('test_*.json'))
    if len(recs) != expected_n:
        errors.append(f'{block} record count {len(recs)} != {expected_n}')
    for p in recs:
        try: j=json.loads(p.read_text(encoding='utf-8'))
        except Exception as e: errors.append(f'bad JSON {p}: {e}'); continue
        r=j.get('runner',{})
        if r.get('private_data_read_during_policy') is not False or r.get('heldout_target_used_for_selection') is not False or r.get('action_frozen') is not True:
            errors.append(f'policy flags fail: {p}')
# Required smoke result outputs and PASS lines.
for block in ('v3_002','v3_003','b1'):
    for name in ('score.stdout.txt','verify.stdout.txt'):
        p=ROOT/'smoke'/block/name
        if not p.exists(): errors.append(f'missing smoke log {p}')
        elif name.startswith('verify') and 'PASS' not in p.read_text(encoding='utf-8', errors='replace'):
            errors.append(f'verify did not report PASS: {p}')
if errors:
    print('\n'.join(errors))
    raise SystemExit(1)
print(f'PATH_PRIVATE_SCAN_PASS files={len(files)} fixtures={len(list((ROOT/"public_fixtures").glob("*.npz")))}')
print(f'ABSOLUTE_PATH_PROVENANCE_FILES={len(absolute_path_hits)}')
if absolute_path_hits:
    print('ABSOLUTE_PATH_PROVENANCE_LIST=' + ','.join(sorted(absolute_path_hits)))
