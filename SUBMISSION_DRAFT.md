# ShopAhead submission draft

Confirm the official event rules, title, deadline, and upload fields before submitting.

## Abstract (about 170 words; 500-word maximum)

ShopAhead is a rules-first shopping agent for requests that arrive one word at a time. It starts interpreting the request immediately, normalizes product categories, colors, sizes, brands, and budgets, and updates its understanding when a shopper changes their mind. For example, it can map “2k” and “two thousand” to the same budget, understand Hindi-English color terms, and treat “black, no, white” as a correction to white.

The agent performs one counted catalogue search, then narrows its candidate set locally as new words arrive. It does not show a product simply because one candidate happens to match an incomplete request. Its commit gate weighs the expected benefit of an early recommendation against the evaluator’s penalty for a wrong one; when the evidence is weak or a correction is underway, it waits. A final full-request check selects the answer.

ShopAhead uses deterministic normalization and a revision-aware slot ledger rather than depending on a large model. On the provided 300-request development set, it achieved 100% final accuracy with zero wrong commits and one search per request. A request-level held-out experiment improved the gate score from 40.2 to 41.2 without wrong commits. These are development results, not a claim about the hidden evaluation set.

## Three-minute demo video outline

| Time | Show and say |
| --- | --- |
| 0:00–0:20 | Introduce ShopAhead and the challenge: understand a shopping request while it is still being typed. |
| 0:20–1:00 | Open the local demo. Type “black Pacevo running shoes size nine under four thousand please,” adding spaces between words. Point out the live slots, candidate count, confidence, and wait/commit status. Show the selected product when the gate commits. |
| 1:00–1:35 | Clear the request and type “black, no, white running shoes.” Show the color slot changing to white and explain why corrections keep the gate cautious. |
| 1:35–2:15 | Explain one counted broad search and local candidate narrowing. Describe the commit decision: commit only when the expected early-recommendation benefit outweighs the cost of a wrong product; otherwise wait for **Finish request**. |
| 2:15–2:45 | Show the evaluator summary: 300 dev requests, 100% accuracy, zero wrong commits, one search per request, score 41.3. Clarify that this measures the dev set only. |
| 2:45–3:00 | Close with the approach: reliable normalization first, cautious commits, and measured tuning against held-out requests. Show the repository URL on screen. |

## Reproduction commands

```powershell
python -m unittest discover -s tests -v
python tune_gate.py
python evaluate.py --agent shop_ahead.py --log phase1-5-results-final.jsonl
python demo_server.py
```

## Before submission

- Check official eligibility, team-size limits, challenge track, rules, and deadline.
- Confirm whether the event requires a specific repository URL, video host, abstract format, or additional files.
- Record the demo from the tested local UI and verify audio, screen readability, and the final runtime.
- Re-run the tests and evaluator; include the generated dev result log with the repository.
