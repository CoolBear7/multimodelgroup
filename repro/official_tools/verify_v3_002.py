"""Verify isolation, action budget and saved-artifact invariants."""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from hidden_physics import ALL_ACTIONS, CANDIDATE_ACTIONS, HELDOUT_ACTIONS, INITIAL_ACTIONS, N  # noqa: E402


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--data", type=Path, default=ROOT / "data")
    p.add_argument("--results", type=Path, default=None)
    p.add_argument("--records", type=Path, default=None)
    args = p.parse_args()
    manifest = json.loads((args.data / "MANIFEST.json").read_text(encoding="utf-8"))
    assert "private_specs" not in manifest, "hidden specifications leaked into public manifest"
    assert len({tuple(a) for a in ALL_ACTIONS}) == len(ALL_ACTIONS)
    assert len(INITIAL_ACTIONS) == 2 and len(CANDIDATE_ACTIONS) == 12 and len(HELDOUT_ACTIONS) == 4
    assert len({tuple(a) for a in CANDIDATE_ACTIONS}.intersection(map(tuple, HELDOUT_ACTIONS))) == 0
    for split in ("dev", "test"):
        z = np.load(args.data / "private" / f"{split}.npz", allow_pickle=False)
        assert z["truth"].shape[1:] == (len(ALL_ACTIONS), N, N)
        assert z["initial"].shape[1:] == (2, N, N)
        assert np.isfinite(z["truth"]).all() and np.isfinite(z["initial"]).all()
        assert len(list((args.data / "public" / "episodes").glob(f"{split}_*/task.json"))) == len(z["seed"])
    if args.records:
        records = sorted(args.records.glob("*.json"))
        assert records, "no agent records"
        for path in records:
            r = json.loads(path.read_text(encoding="utf-8"))
            assert r.get("round1_raw") is not None and r.get("round2_raw") is not None and r.get("round3_raw") is not None
            assert 0 <= int(r.get("action_index", -1)) < len(CANDIDATE_ACTIONS)
            assert "family" not in json.dumps(r.get("measurement", ""), ensure_ascii=False)
    if args.results and (args.results / "metrics.json").exists():
        json.loads((args.results / "metrics.json").read_text(encoding="utf-8"))
        rows = list(csv.DictReader((args.results / "case_metrics.csv").open(encoding="utf-8")))
        assert rows and all(float(r["agent_action_rmse"]) >= 0 for r in rows)
    print("PASS V3.2 isolation, action-budget and artifact checks")


if __name__ == "__main__":
    main()
