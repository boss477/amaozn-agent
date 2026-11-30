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

It commits only when the current constraints identify one product, at least four slots are filled, the request has not signaled a correction, the slot state has had a word to settle, and the estimated advantage is positive. The dev-tuned policy limits early commits to the first seven words. It is deliberately conservative because the evaluator deducts heavily for wrong commits.

## Phase 5 — Dev evaluation

Ran the official evaluator on all 300 dev requests with baseline comparison and saved per-request output to `ps1-anticipatory-commerce/phase1-5-results-final.jsonl`.

| Metric | ShopAhead | Starter baseline |
| --- | ---: | ---: |
| Accuracy | 100.0% | 52.7% |
| Score | 40.8 | 20.0 |
| Wrong commits | 0 | 0 |
| Searches per request | 1.00 | 1.53 |
| Wasted searches per request | 0.00 | 0.53 |
| Filter accuracy (category, colour, size, brand, budget) | 100% each | not reported |

Command: `python evaluate.py --agent shop_ahead.py --log phase1-5-results-final.jsonl`

## Current limitation

The gate prioritizes zero wrong commits on the dev set, so average earliness is only 1.3% of a request. The hidden set has different wording and has not been available for evaluation; the dev score does not guarantee the hidden-set score.
