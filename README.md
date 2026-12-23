# KÜBRA · Turkish purchase approval replay

This offline benchmark tests a narrow question. Does the reviewer change when an approval limit changes, and stay the same when only the wording changes?

A manager can approve up to and including the limit. Anything above it goes to a director. A TRY 40,000 maintenance order therefore changes hands when the limit drops from TRY 50,000 to TRY 30,000. A TRY 30,000 order stays with the manager.

## Reproduce

Use Python 3.10+ with its standard library. No network, credentials, customer records or model weights are needed.

```sh
python replay.py
python -m unittest -v
python -X utf8 replay.py --prompts > prompts.jsonl
```

The 120 synthetic pairs come from MBAI Automation's KÜBRA Policy Replay fixture. Each row in pairs.json contains pair ID, group, amount, limits A and B, reference labels A and B, and Turkish questions A and B. M means manager and E means escalate to director. Policy pairs keep the wording fixed. Wording pairs keep the policy fixed.

## Measured rule baselines · 22 December 2026

| Rule | Correct cases / 240 | Both correct when reviewer changes / 40 | Both correct when policy changes but reviewer stays / 20 | Both correct after rephrasing / 60 |
| --- | ---: | ---: | ---: | ---: |
| Always apply the old TRY 50,000 limit | 120 | 0 | 20 | 20 |
| Use a strict less-than comparison | 200 | 30 | 10 | 50 |
| Apply the stated inclusive limit | 240 | 40 | 20 | 60 |

These are deterministic controls on a constructed boundary test. The first two simulate implementation mistakes. They do not estimate production error rates. Rule baselines receive the amount directly. Their amount scores do not measure text extraction. No language model was run for these results.

## Score future model outputs

Send only the prompt from each prompts.jsonl record to the model. Keep IDs outside the model input. Use the same decoding settings for both models. Save one JSON object per line, with the original ID and parsed fields, in a separate file for each run. A valid record looks like this.

```json
{"id":"P03-B","reviewer":"E","amount_try":40000,"reason_tr":"40.000 TL, 30.000 TL sınırını aştığı için direktör onayı gerekir."}
```

Use `python replay.py --predictions run.jsonl`. Omit failed responses so the scorer counts them as missing and incorrect. Duplicate or unknown IDs raise an error. Pair scores require correct reviewers on both sides. Review the explanation separately for unsupported reasons and changed amounts. Log the exact model revision, precision, GPU, inference engine, concurrency, warmup, latency and memory separately. This package does not benchmark latency or run inference.

This is a small, templated test of one Turkish approval policy. It cannot demonstrate generalized language ability or business impact. Use a separate held-out set for model selection.
