# HomeFix AI — Evaluation and Engineering Analysis

## Scope and reproducibility

This report evaluates the dependency-free local engine on a fictional eight-service catalog and five bookings. Run `python -m analysis.evaluate` from the repository root. The script writes `analysis/results.json`, including each question, expected/actual route, required answer fragments, full answer, interrupt expectation and latency. `python -m unittest discover -s tests -v` runs the regression suite. The two paths use the same fixtures, deterministic booking tool and offline service retrieval.

## Results

| Metric | Result | Interpretation |
|---|---|---|
| Exact route list | 24/24 | Correct specialist combination for the scripted scenarios |
| Required answer fragments | 24/24 | Required source ID, state, refusal or policy text present |
| Interrupt decision | 24/24 | Pause only on the expected cases |
| Retrieval top-one | 8/8 | One labeled service probe for each catalog item |
| Retrieval MRR | 1.00 | Average inverse rank of the designated catalog item |
| Local unit tests | 33 passed | Includes context isolation, budget, lookup and privacy tests |
| Native graph tests | 4 skipped | LangGraph unavailable in the test environment |
| Provider requests | 0 | Local benchmark; no API usage charges |

The script measures each end-to-end local scenario using `time.perf_counter()`. See the JSON for the recorded median. This includes an immediate synthetic resume when required, not the duration of a human interaction, model response, network call or microphone recording. Local latency is not a production SLA.

## Retrieval analysis

The local ranker removes frequent query terms, computes cosine similarity between term-count vectors, and then returns up to three matching available records. The catalog uses explicit aliases to represent common household symptoms. The `eligible` predicate enforces recognized service categories, budget and same-day tags before scoring. For example, “AC under 499” must exclude SVC001 because the cap is exclusive, whereas “AC up to 499” permits it. The same-day cleaning probe abstains because the only cleaning fixture has a scheduled tag.

For each of eight labeled service queries, rank is the one-based position of the designated record, or absent if missing. MRR = mean(1/rank), with zero for misses. A score of 1.00 on eight curated probes does not establish robustness to spelling errors, unfamiliar synonyms or multilingual input. The live cosine-distance threshold of 0.6 is an initial heuristic and was not calibrated here. The semantic embedding model may behave differently from the lexical baseline.

## Routing and mixed requests

The local classifier identifies service and booking terms and returns the exact list of active agents. Single-intent booking queries do not trigger unnecessary service search. Mixed requests return both specialists in a stable order. General refund policy requires no identifier. The native classifier uses a constrained Pydantic schema; its route accuracy and structured-output failures need separate measurement against a held-out dataset.

The parent graph uses a separate compiled subgraph per specialist. Each exports a distinct result field, enabling current-turn fan-in after the active branches return. Local execution is sequential, so the measured results cannot establish parallel scheduling correctness. The native contract suite checks mixed requests, mixed interrupts, history and stale branch outputs. Run it with the actual dependency stack installed before relying on native scheduling.

## Human-in-the-loop and privacy

The benchmark exercises missing IDs, invalid clarification, known and unknown lookup keys, mixed requests, and exact tracking/email lookup. A pending request blocks another local invocation until resume or reset. A later booking request does not silently inherit a previous lookup key. Outputs omit fixture email and customer name; conversational history redacts email patterns. Native checkpoint snapshots can still contain raw input and tool state, and actual provider calls can transmit identifiers. This is not comprehensive PII protection or authentication.

The live lookup wrapper limits model-selected keys to the explicitly supplied identifier. In a real service, a booking ID is not proof of ownership: enforce tenant and principal authorization, avoid exposing exact appointment details to unauthorized users, and add audit and retention controls. General policy retrieval is read-only; there is no payment or appointment mutation tool.

## Cost and latency model

The offline path consumes no provider tokens. Live mode builds a catalog vector store lazily, invokes the routing model, and runs up to three model calls for each active specialist. Deterministic synthesis adds no model call; optional synthesis adds one. Live cost depends on actual chat/embedding token counts and, in voice mode, transcription and speech-generation billing. Obtain prices from the provider and compute input_tokens * input_rate + output_tokens * output_rate using the appropriate billing unit, plus embedding and audio charges. No live cost measurements were collected. Measure p50/p95/p99 latency and token usage for single-service, single-booking, mixed and interrupted paths separately.

## Failure analysis and residual risk

| Risk | Current mitigation | Remaining work |
|---|---|---|
| Unrelated generic query retrieves a weak lexical match | Stop-word removal and known-category filter | Calibrated confidence threshold and broad adversarial OOD dataset |
| Negative preference or compound budget misunderstood | Explicit numeric cap, recognized category rules | Robust structured constraint parser; negation and multiple budget scopes |
| Stale or leaked booking details | Current-turn output reset, exact lookup key, omitted names/emails | Authenticated sessions, tenant-scoped data access, durable retention policy |
| Unsafe home repair instruction | Conservative known-danger keyword screen | Broader safety tests and specialist-reviewed instructions |
| Model hallucination after retrieval | Required first tool call, grounding prompt, deterministic synthesis | Faithfulness judge and human review; output schema/claim validation |
| Tool error or repeated calls | Explicit error strings and call budget | Integration fault injection, tool call-count limits and cancellation propagation |
| Native branch scheduling divergence | Distinct branch output schemas | Execute four native contract tests and verify event traces |
| Voice transcription error | Explicit ID clarification | Noisy-acoustic tests, repeat-back confirmation and microphone permission testing |

## Release gate

Require all offline tests and all native contract tests to pass in a configured environment. Run provider smoke tests with synthetic inputs, then a held-out test set that includes paraphrases, misspellings, unrelated requests, ambiguous multi-intent requests, price boundary cases, prompt injection and access-control attempts. Report retrieval metrics, groundedness, routing confusion matrix and costs by scenario. Do not claim live operational readiness until authorization, service availability integration, privacy controls and monitoring are implemented. Audio must be tested on the deployment OS with a real device.

## Validation boundary

Python compilation, offline scenario evaluation and the local unittest suite were executed. Package dependency resolution, native LangGraph execution, Chroma/OpenAI calls and hardware audio were not verified in this environment. The benchmark is synthetic and deterministic, and its answer checks are exact substring assertions rather than independent LLM-as-judge evaluations. No performance or safety guarantees are implied.
