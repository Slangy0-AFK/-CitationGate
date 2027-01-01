# CitationGate

CitationGate fixes unchecked AI search answers: it controls retrieval, checks answers against sources, reuses cached results, and records an audit trail before a response is released.

CitationGate is a lightweight request-governance layer for AI agents that use document retrieval and answer generation. It evaluates agent identity, request quality, repetition, budget, source alignment, cache eligibility, and audit requirements before releasing a response.

## Core capabilities

- **Agent admission:** checks registered identity and active status.
- **Request quality:** applies minimum-signal and rate controls before retrieval or generation.
- **Cache reuse:** returns exact cached answers and reuses versioned retrieved text chunks.
- **Source alignment:** checks generated text against retrieved source material using deterministic word-pattern overlap thresholds.
- **Usage accounting:** applies per-agent request spending rules and records usage.
- **Audit history:** records release and hold decisions in a SQLite hash-chained log.

## Governed request flow

1. Confirm the agent is registered and active.
2. Check the operator restriction state.
3. Evaluate query signal and rate limits.
4. Check the exact-answer cache.
5. Reuse cached retrieval results or retrieve source documents.
6. Apply usage accounting before generation.
7. Evaluate the generated answer against retrieved text.
8. Record the decision and its reason in the audit chain.

A failed gate returns a hold with a reason. An exact-answer cache hit returns the saved answer without another retrieval or generation request.

## Source-alignment method

The governor uses deterministic lexical overlap rules. For answers without quotation marks, at least 35% of three-word sequences must appear in retrieved text. For quoted passages, at least 90% of five-word sequences in each quoted section must appear in retrieved text. The fixed refusal sentence is handled as a defined exception.

This method provides a repeatable source-overlap check. The configured thresholds and lexical method are part of the evaluation record.

## Cache and audit behavior

The system maintains separate caches for generated answers and retrieved text chunks. Cache keys use the agent ID, normalized question, and adapter version. Adapters should report a new version when source documents change.

Exact-answer cache hits return the saved answer without charging the agent's balance. Retrieval-cache hits reuse saved chunks while the request follows the normal generation and accounting path.

For each governed decision, the audit log records the request ID, agent ID, release or hold decision, decision details, timestamp, and hash-chain values. Cache keys and cached content are stored separately.

## Decision table

```text
CHECK                 CONTINUE / RESULT                  HOLD
identity              registered + active                identity
operator restriction  unrestricted                       operator_restriction
query signal          noise gate passes                   noise_gate
rate                  fewer than 3 in 300 seconds          loop_gate
exact-answer cache    miss -> continue; hit -> return     n/a
retrieval cache       hit -> reuse; miss -> retrieve       retrieval_error
spend                 deduct 1 before generation           precharged_spend
generation            answer generated                    generation_error
source match          overlap threshold passes             citation_check
audit                 decision added to hash chain        n/a
```

## Deployment profile

The implementation uses a local SQLite database and is suited to single-node deployments, internal tools, and controlled agent workflows. It provides a focused admission, caching, accounting, source-alignment, and audit layer that integrates with an existing retrieval and generation pipeline.

## Example flow

A request passes identity, query, and rate checks, then uses a matching cached result or retrieves source text and proceeds to generation. The answer is released when it meets the configured source-overlap rules; otherwise the caller receives a hold reason. Every decision is recorded in the audit log.

## Independence check

Grounding proves an answer matches its sources. It does not prove the
sources are independent. The `independence/` module checks that next
question: build a graph of sources and their derivation edges (who
copied or cited whom), and every claim is graded by how many *root
origins* its backers trace to. Many backers, one root — the
common-mode failure behind citation cascades — is flagged
`COMMON_MODE`. Two or more independent roots grade `INDEPENDENT`; no
backers grades `NO_EVIDENCE`. Independence of origin is not truth; it
is the check that the evidence is not one voice repeated. The release
path is wired in `independence/gated_release.py`: an answer is
released only when it is grounded AND its claim does not grade
`COMMON_MODE`. The module carries 10 tests (7 independence, 3 gated
release), all passing.

## License

MIT.

## Integration with ProofGate Core

**System role:** Evidence retrieval and grounding.

Provides retrieval, source-alignment checks, cache handling, usage accounting, and auditable release or hold decisions.

**Connection contract:** A Python or authenticated HTTP adapter submits the query and source context and returns retrieved evidence, decision status, and audit reference.

The central integration guide and module inventory are maintained in the [ProofGate Core](https://github.com/Slangy0-AFK/AI-Reliability-Operations-Framework). Each repository retains its own source, version history, and release process.

## The GateGard stack

This tool is one of nine that run as one system. Each sits in the path of an AI agent and checks one thing:

- **PromptGate** — checks what comes in; stops bad instructions before the model sees them.
- **ContextWindow** — the memory design; keeps the start and the recent stretch in focus at any length, in bounded memory.
- **ToolCall Gate** — checks every proposed action; an action runs only when it is allowed.
- **ParadoxGate** — the behavior firewall: task anchor, drift watch, spend envelope, repetition breakers, canary targets.
- **InvariantGate** — fast shape and intent checks on every proposed action.
- **CitationGate** — checks claims against their sources before text ships.
- **TokenBudget** — tracks spend and settles it against the budget.
- **AuditTrail** — the evidence layer; records events in order so results can be verified.
- **ProofGate Core** — the frame that wires the nine together.

**Speed, measured December 31, 2026:** ContextWindow streamed 1,000,000 positions in 11.17 s (89,536 positions/s, peak memory 387 MB). Speed vs full-causal attention: 1.80x at 2,048 · 5.05x at 4,096 · 8.37x at 8,192 · 22.49x at 16,384.

## Measured results

Full-stack run, December 31, 2026 — all nine tools in one process over a 1,000,000-position stream: CitationGate ran 50 summary checks, all passed. Its self-check passes the grounded summary and fails the fabricated one, and its independence check separates independent sources from common-mode copies.

Full results: https://github.com/Slangy0-AFK/ContextWindow/tree/main/1-million-run
