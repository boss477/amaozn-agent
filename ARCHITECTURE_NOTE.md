# ShopAhead — System Architecture

**AgentX · Challenge 1: Anticipatory Commerce** | Python 3.9+ | text stream, one word at a time

```mermaid
flowchart TB
  subgraph INPUT["1 · Request stream"]
    SHOPPER["Shopper types next word"] --> UI["Live demo UI<br/>demo.html"] --> API["Request session API<br/>demo_server.py"]
  end

  subgraph UNDERSTAND["2 · Parse and maintain state · shop_ahead.py"]
    OBSERVE["Agent.observe(word)"] --> NORMALIZE["Normalize<br/>category · color · size<br/>brand · budget · Hinglish"] --> STATE["Revision-aware slot ledger<br/>latest value · correction flag<br/>search status · candidates"]
  end

  subgraph RETRIEVE["3 · Ground intent · search.py"]
    TRIGGER{"Category or<br/>color recognized?"}
    BROAD["One counted broad search<br/>tools.search(...)"]
    CATALOG[("catalogue.csv")]
    POOL["Retained candidate pool"]
    NARROW["Narrow locally<br/>on each slot update"]
    TRIGGER -->|first match| BROAD --> POOL --> NARROW
    TRIGGER -->|not yet| WAIT
    CATALOG --> BROAD
    STATE -. "updated constraints" .-> NARROW
  end

  subgraph DECIDE["4 · Decide, act, verify · Agent"]
    GATE{"Economics gate<br/>unique · 4+ slots · stable<br/>≤ 8 words · positive value"}
    WAIT["WAIT<br/>read next word"]
    COMMIT["COMMIT<br/>show product ID"]
    FINAL["Finish request<br/>validate complete slots"]
    ANSWER["Final selected product"]
    NARROW --> GATE
    GATE -->|uncertain| WAIT
    GATE -->|safe early choice| COMMIT
    FINAL --> ANSWER
  end

  subgraph VIEW["5 · Live feedback"]
    DASH["Dashboard snapshot<br/>current word · slots · candidates<br/>confidence · wait/commit · product"]
  end

  API --> OBSERVE
  STATE --> TRIGGER
  WAIT --> API
  API -->|Finish request| FINAL
  GATE -. "decision snapshot" .-> DASH
  COMMIT --> DASH
  STATE -. "state snapshot" .-> DASH
  ANSWER --> DASH

  subgraph EVAL["Offline evaluation and gate tuning · evaluate.py + tune_gate.py"]
    DEV[("dev.jsonl")]
    SPLIT["Request-level train / held-out split"]
    SCORE["Score accuracy · earliness<br/>wrong commits · searches · latency"]
    POLICY["Choose threshold on train<br/>check on held out"]
    DEV --> SPLIT --> SCORE --> POLICY
  end
  POLICY -. "selected word cap" .-> GATE

  classDef stream fill:#e8f1ff,stroke:#3475b8,color:#142b45,stroke-width:2px
  classDef parse fill:#e8f6ee,stroke:#37825c,color:#153622,stroke-width:2px
  classDef catalog fill:#fff2d7,stroke:#b17a16,color:#3a2b0c,stroke-width:2px
  classDef gate fill:#f1eaff,stroke:#7652a6,color:#2b1d40,stroke-width:2px
  classDef eval fill:#fce9e9,stroke:#ae5050,color:#411e1e,stroke-width:2px
  class SHOPPER,UI,API,OBSERVE,DASH stream
  class NORMALIZE,STATE parse
  class BROAD,CATALOG,POOL,NARROW,TRIGGER catalog
  class GATE,WAIT,COMMIT,FINAL,ANSWER gate
  class DEV,SPLIT,SCORE,POLICY eval
```

## Decision policy

```text
expected advantage = p × 0.6 × estimated early share − (1 − p)
```

The constants match the evaluator's early reward and wrong-commit penalty. Confidence is a deterministic heuristic, not a calibrated probability. A correction makes the request unstable; the agent waits instead of committing.

## Measured results and cost

On the supplied 300-request dev set: 100% final accuracy, zero wrong commits, score 41.3, 2.2% average earliness, and 1.00 search/request. The fixed 252/48 train/held-out split scored 41.2 with zero wrong commits on held out. Hidden-set performance is unknown. The prototype uses the local catalogue and no paid model or external-search API: estimated API cost is ₹0/request, excluding electricity, development time, and future hosting.

**Scope:** This is a text-only shopping agent. Video sensors, maps, voice/TTS, notifications, persistent graph/vector storage, and cross-session memory are not used by the current build.
