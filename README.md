# Agent Workflow Lab

A small, standalone demonstration of auditable AI-assisted document triage with bounded model usage and an explicit human-review gate.

## What it demonstrates

- A reproducible task identity derived from synthetic input.
- Deterministic offline document review.
- Strict output validation: exactly one decision per known document, matching task identity, and no bypass of missing-evidence checks.
- Fail-closed handling of incomplete or invalid results.
- An optional adapter for the xAI Grok Responses API with at most one external request per invocation and a 512-token output limit.

The demo produces recommendations only. It never approves requests, modifies source documents, or executes downstream actions. The final state is either pending human review or blocked.

## Try it locally

Python 3.10+; no third-party dependencies.

```sh
python workflow.py
python -m unittest -v
```

All examples are fictional. The default run is offline and requires no credentials.

## Optional Grok review

The optional adapter is designed for evaluating Grok's ability to produce constrained, reviewable decisions from synthetic evidence. Set the environment variable `XAI_API_KEY` securely and `GROK_MODEL` to an available model ID for your account.

```sh
python workflow.py --grok --max-calls 1
```

This opt-in path sends the bundled synthetic documents to the xAI API. A request can incur API charges; the cap is on requests and output tokens, not monetary cost. There are no automatic retries. The adapter has been tested with mocked responses only; live model behavior and availability have not been verified.

## Scope and next experiments

This is an isolated demonstration, not a production deployment. It includes no personal records, confidential datasets, or private infrastructure configuration. Task identity supports input matching and reproducibility; it is not an authentication mechanism. Output validation does not establish that model reasoning is correct: that remains subject to human review.

Future experiments: compare model recommendations against labeled synthetic cases, measure latency and token consumption, and investigate reliability under invalid or incomplete inputs.
