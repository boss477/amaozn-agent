# ShopAhead — Architecture Note

**AgentX Challenge 1: Anticipatory Commerce** · Python 3.9+ · text input, one word at a time

## Adapted agent architecture

```text
Word events → observe + normalize → revision-aware slot state + trace
            → catalogue grounding → one counted search → narrow candidates
            → economics gate → final verification → wait or return product
            ↘ live dashboard: words, slots, candidates, confidence, decision
```

This adapts the reference architecture's observe/ground/act/verify loop, structured state, event history, agent layer, simulation, and dashboard. Words are events; the slot ledger is request state; catalogue attributes ground intent; search and commit are actions; full-request filtering verifies the final choice. The live UI exposes current state. `tune_gate.py` provides offline simulation and evaluation.

## Components

- **Observe and normalize — `shop_ahead.py`:** deterministic aliases extract category, colour, size, brand, and budget, including English/Hinglish phrases. Latest mention wins; correction phrases mark state unstable.
- **Structured state:** request-local slots, correction/search status, candidate list, and commit status. No graph database or cross-session memory is needed for this benchmark.
- **Ground and retrieve — `search.py`:** once category or colour appears, make one counted broad local catalogue search. Narrow its candidates as slots update. Semantic search is an extension point only if held-out results justify it.
- **Agent loop and gate — `Agent.observe()`:** update state, retrieve/narrow, estimate confidence, then wait or commit. Early commit requires one candidate, four filled slots, no correction, a settled state, at most eight words, and positive expected score advantage. Confidence is a deterministic heuristic, not a calibrated probability.
- **Verify — `Agent.finish()`:** parse the complete request, apply filters, and choose the final product. If no exact candidates remain, relax inferred constraints in a fixed order and rank the remaining products.
- **Live path — `demo_server.py` / `demo.html`:** process completed words in a persistent request session; show the current state and selected product.
- **Test path — `evaluate.py` / `tune_gate.py`:** score accuracy, early commits, wrong commits, searches, and latency. Select thresholds on training requests and check once on held-out requests.

## Commit economics

```text
expected advantage = p × 0.6 × estimated early share − (1 − p)
```

The early reward `0.6` and wrong-commit penalty `1.0` match the supplied evaluator. Commit only when expected advantage is positive; otherwise wait and verify at request end.

## Evidence and cost

On the supplied 300-request dev set: 100% final accuracy, zero wrong commits, score 41.3, 2.2% average earliness, and 1.00 search per request. A fixed 252/48 train/held-out split selected the eight-word cap on train; held-out score was 41.2 with zero wrong commits. These are dev results; hidden results are unknown. Per the team's update that Rezolve sponsorship ended, the prototype uses only the local catalogue and no external model/search API: estimated API cost ₹0/request, excluding electricity, development time, and future hosting. Camera, maps, voice, notifications, and persistent graph/vector storage are outside this text-only build.
