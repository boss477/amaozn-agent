# ShopAhead — System Architecture

**AgentX · Challenge 1: Anticipatory Commerce** | Python 3.9+ | Text arrives one word at a time

```mermaid
flowchart TB
  subgraph P1["1 · COMMAND CHANNEL + AGENT LOOP"]
    direction LR
    SHOPPER["Shopper<br/>types next word"] --> UI["Text command channel<br/>demo.html"] --> API["Request session<br/>demo_server.py"] --> OBS["Observe<br/>Agent.observe(word)"]
  end

  subgraph P2["2 · REAL-TIME EVENTS + LIVE UI"]
    direction LR
    WORD["Completed word event"] --> PARSER["Intent parser + normalizer<br/>category · color · size<br/>brand · budget · Hinglish"] --> LEDGER["Structured slot state<br/>latest values · corrections<br/>search/commit status"] --> SNAPSHOT["Live state snapshot<br/>candidate count · confidence<br/>wait/commit · product"] --> DASH["Live dashboard"]
  end

  subgraph P3["3 · COMMERCE KNOWLEDGE + PLANNER"]
    direction LR
    CATALOG[("Product catalogue<br/>catalogue.csv")] --> LOOKUP["Ground + retrieve<br/>one counted search<br/>search.py"] --> POOL["Candidate pool"] --> NARROW["Narrow locally<br/>after each slot update"] --> GATE{"Economics commit gate<br/>unique · 4+ slots · stable<br/>≤ 8 words · positive value"}
    GATE -->|not safe| WAIT["Wait for next word"]
    GATE -->|safe early choice| COMMIT["Commit product ID"]
    FINISH["Finish request<br/>Agent.finish()"] --> VERIFY["Verify full request"] --> FINAL["Final product"]
  end

  OBS --> WORD
  PARSER --> TRIGGER{"Category or color<br/>recognized yet?"}
  TRIGGER -->|yes, first match| LOOKUP
  TRIGGER -->|not yet| WAIT
  LEDGER -. "current constraints" .-> NARROW
  WAIT --> API
  API -->|user presses Finish request| FINISH
  COMMIT --> SNAPSHOT
  VERIFY --> SNAPSHOT
  GATE -. "decision state" .-> SNAPSHOT

  subgraph TEST["OFFLINE SIMULATION + EVALUATION"]
    direction LR
    DEV[("dev.jsonl")] --> SPLIT["Request-level<br/>train / held-out split"] --> EVALUATE["evaluate.py<br/>accuracy · earliness<br/>wrong commits · searches"] --> TUNE["tune_gate.py<br/>select on train<br/>check held out"]
  end
  TUNE -. "selected word cap" .-> GATE

  classDef channel fill:#e8f1ff,stroke:#3475b8,color:#142b45,stroke-width:2px
  classDef events fill:#e8f6ee,stroke:#37825c,color:#153622,stroke-width:2px
  classDef knowledge fill:#fff2d7,stroke:#b17a16,color:#3a2b0c,stroke-width:2px
  classDef decisions fill:#f1eaff,stroke:#7652a6,color:#2b1d40,stroke-width:2px
  classDef evaluation fill:#fce9e9,stroke:#ae5050,color:#411e1e,stroke-width:2px
  class SHOPPER,UI,API,OBS channel
  class WORD,PARSER,LEDGER,SNAPSHOT,DASH events
  class CATALOG,LOOKUP,POOL,NARROW,TRIGGER knowledge
  class GATE,WAIT,COMMIT,FINISH,VERIFY,FINAL decisions
  class DEV,SPLIT,EVALUATE,TUNE evaluation
```

## How the three reference architectures map here

1. **Command channel and agent loop:** typed words enter the request session and pass through observe → ground → act → verify. Voice input and narrated TTS can be added as optional demo extensions.
2. **Real-time event and UI pipeline:** each completed word updates the request state and dashboard. The text event is the sensor stream; the current build uses the local HTTP demo and does not need camera sampling, detectors, or alerts.
3. **Knowledge and planning layer:** the product catalogue grounds requests; the in-memory slot ledger acts as the current request snapshot; the gate plans whether to wait or commit. The offline evaluator simulates request sequences. A graph database, vector store, or cross-request forecaster is an extension only if product scale or held-out data justifies it.

## Commit policy and evidence

```text
expected advantage = p × 0.6 × estimated early share − (1 − p)
```

The weights match the evaluator's early reward and wrong-commit penalty. `p` is a deterministic confidence heuristic, not a calibrated probability. On 300 dev requests, the agent scored 41.3 with 100% final accuracy, zero wrong commits, 2.2% average earliness, and one search per request. The fixed 252/48 train/held-out split scored 41.2 with zero wrong commits on held out. Hidden-set results are unknown. The local build makes no paid model or external-search calls; estimated API cost is ₹0 per request, excluding electricity, development time, and future hosting.
