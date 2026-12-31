# Source Independence Check

CitationGate checks that an answer is grounded in its sources. This module
checks the next thing: whether those sources are actually independent, or
whether they all trace back to one common origin.

## What it checks

You feed it sources, the claims each source backs, and derivation edges
("this paper was copied from / derived from that one"). For any claim it
walks every backer up its derivation chain to the ultimate origin and
counts how many distinct origins there really are.

- Five papers that all cite one preprint are **one** witness, not five.
  That is a common-mode risk: if the one origin is wrong, every backer is
  wrong the same way at the same time.
- Two backers with two separate origins are genuinely independent
  witnesses.

Verdicts per claim:

- `NO_EVIDENCE` — no source backs the claim.
- `COMMON_MODE` — backers exist but they all trace to a single origin.
- `INDEPENDENT` — backers trace to two or more distinct origins.

## What it does NOT prove

Independence of origin is not truth. Two truly independent sources can
both be wrong, and one common origin can be right. This check only counts
how many separate witnesses a claim really has — it says nothing about
whether any of them are correct. It also only knows the derivation edges
you give it; a copy nobody recorded is a copy it cannot see.

## API

```python
from independence import SourceGraph

g = SourceGraph()
g.add_source("paper-1", supports=["claim-a"])   # source + claims it backs
g.add_source("paper-2", supports=["claim-a"])
g.add_derivation("paper-2", "paper-1")          # paper-2 derived from paper-1

g.roots("paper-2")                # -> {"paper-1"}
g.independence_report("claim-a")  # -> full report dict
g.audit_all()                     # -> {claim_id: report, ...} for all claims
```

`independence_report(claim_id)` returns a dict with keys:

- `claim` — the claim id
- `backers` — sorted list of source ids supporting the claim
- `root_origins` — sorted list of ultimate origin ids across all backers
- `independent_count` — number of distinct root origins
- `common_mode_risk` — `True` iff there are backers and the count is 1
- `verdict` — `NO_EVIDENCE`, `COMMON_MODE`, or `INDEPENDENT`

Derivation cycles are handled: the walk always terminates, and a pure
cycle with no exit resolves to a single root.

## Tests

7 tests, all passing (`python3 -m unittest discover -s tests`), covering:
two independent roots, a chain collapsing to one origin, a claim with no
backers, a derivation cycle, a mixed two-roots/four-backers case, the
hallucinated-citation scenario (5 papers, 1 preprint), and `audit_all`.

Stdlib only. No network.
