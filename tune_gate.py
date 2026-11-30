"""Compare cautious commit gates on deterministic request-level dev splits.

The holdout is never used to select a threshold. Candidate thresholds are selected
on the training requests, then the single finalist is checked on held-out requests.
Run: python tune_gate.py
"""
import hashlib
import json
from pathlib import Path

from evaluate import run, summarise
from shop_ahead import Agent

ROOT = Path(__file__).resolve().parent
HOLDOUT_BUCKETS = 5  # 20% of independent requests; prefixes never cross the split.


def split_requests(rows):
    train, heldout = [], []
    for row in rows:
        bucket = int(hashlib.sha256(row["id"].encode()).hexdigest()[:8], 16) % HOLDOUT_BUCKETS
        (heldout if bucket == 0 else train).append(row)
    return train, heldout


def agent_for(max_words):
    class ConfiguredAgent(Agent):
        def __init__(self, tools):
            super().__init__(tools, {"max_words": max_words})
    return ConfiguredAgent


def metrics(requests, max_words):
    result = run(agent_for(max_words), requests)[0]
    return summarise(result)


def main():
    rows = [json.loads(line) for line in (ROOT / "dev.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    train, heldout = split_requests(rows)
    baseline = metrics(heldout, 7)
    candidates = []
    print(f"requests: train={len(train)}, heldout={len(heldout)} (fixed SHA-256 id split)")
    print("train-only threshold sweep (zero wrong commits required):")
    for limit in (7, 8, 9, 10, 11, 12, 14, 16):
        measured = metrics(train, limit)
        safe = measured["wrong_commits"] == 0
        print(f"  max_words={limit:2} score={measured['score']:5.1f} early={measured['early_share']:5.1%} "
              f"wrong={measured['wrong_commits']} {'eligible' if safe else 'rejected'}")
        if safe:
            candidates.append((measured["score"], -limit, limit))
    selected = max(candidates)[2] if candidates else 7
    finalist = metrics(heldout, selected)
    print(f"\nheldout baseline (max_words=7): score={baseline['score']:.1f}, "
          f"early={baseline['early_share']:.1%}, wrong={baseline['wrong_commits']}")
    print(f"heldout finalist (max_words={selected}): score={finalist['score']:.1f}, "
          f"early={finalist['early_share']:.1%}, wrong={finalist['wrong_commits']}")
    if selected != 7 and finalist["wrong_commits"] == 0 and finalist["score"] > baseline["score"]:
        print(f"DECISION: adopt max_words={selected}; heldout score improved with no wrong commits.")
    else:
        print("DECISION: keep max_words=7; no train-selected threshold beat it safely on holdout.")


if __name__ == "__main__":
    main()
