# ShopAhead: Phases 1–5

Project folder: `ps1-anticipatory-commerce/`

The official starter-kit ZIP is saved at the workspace root as `ps1-anticipatory-commerce-no-rezolve.zip`. Its extracted files are in `ps1-anticipatory-commerce/`.

## Phase 1 — Baseline

Ran the official evaluator on all 300 dev requests before adding ShopAhead.

| Metric | Starter baseline |
| --- | ---: |
| Accuracy | 52.7% |
| Score | 20.0 |
| Wrong commits | 0 |
| Searches per request | 1.53 |
| Earliness | 0.0% |

Command: `python evaluate.py`

## Phase 2 — Request ledger and normalizer

Implemented in `ps1-anticipatory-commerce/shop_ahead.py`:

- Tracks category, colour, size, brand, and maximum price as structured slots.
- Normalizes catalogue categories and brands, common aliases, English size words, Hindi-English colour terms, and number expressions such as `2k`, `forty five hundred`, `dhai hazaar`, and `pandrah sau`.
- Uses the latest recognized value for a slot, so corrections replace earlier values.
- Ignores sizes for catalogue categories that do not carry sizes.

## Phase 3 — Search and candidate narrowing

- Starts one counted catalogue search once a category or colour is recognized.
- Retains the returned candidate set and narrows it locally as slots change.
- Handles later constraints and corrections without issuing another search.

## Phase 4 — Commit gate

The gate estimates the value of committing now over waiting:

`commit advantage = p(correct) × 0.6 × estimated early share − (1 − p(correct))`

It commits only when the current constraints identify one product, at least four slots are filled, the request has not signaled a correction, the slot state has had a word to settle, and the estimated advantage is positive. The initial policy limited early commits to the first seven words. A fixed request-level SHA-256 split (252 train / 48 held out) selected an eight-word limit: training score improved from 40.9 to 41.4 with zero wrong commits, and held-out score improved from 40.2 to 41.2 with zero wrong commits. The deployed default is now eight words. `tune_gate.py` recreates this split and selects thresholds using training requests only.

## Phase 5 — Dev evaluation

Ran the official evaluator on all 300 dev requests with baseline comparison and saved per-request output to `phase1-5-results-final.jsonl`.

| Metric | ShopAhead | Starter baseline |
| --- | ---: | ---: |
| Accuracy | 100.0% | 52.7% |
| Score | 41.3 | 20.0 |
| Wrong commits | 0 | 0 |
| Earliness | 2.2% | 0.0% |
| Searches per request | 1.00 | 1.53 |
| Wasted searches per request | 0.00 | 0.53 |
| Filter accuracy (category, colour, size, brand, budget) | 100% each | not reported |

Command: `python evaluate.py --agent shop_ahead.py --log phase1-5-results-final.jsonl`

## Automated tests and interactive demo

- `tests/test_normalizer.py` covers `2k`, “two thousand,” “dhai hazaar,” Hindi-English colors, “black, no, white,” and late size, brand, and budget revisions.
- `demo_server.py` and `demo.html` provide a dependency-free local UI. Start it with `python demo_server.py`, then open `http://127.0.0.1:8000`. As each completed word is typed, it updates current slots, candidate count, confidence, gate decision, and the committed product. **Finish request** returns the final product if the gate waited.
- Run checks with `python -m unittest discover -s tests -v`, `python tune_gate.py`, and `python evaluate.py --agent shop_ahead.py`.

## Current limitation

The gate remains cautious: held-out earliness is 2.0% of a request. The hidden set has different wording and has not been available for evaluation; the dev score does not guarantee the hidden-set score.
