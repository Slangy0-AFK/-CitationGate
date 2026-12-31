"""Source-independence check for the CitationGate world.

CitationGate verifies an answer is grounded in retrieved sources. This
module answers the next question: are those sources actually independent,
or do they all trace back to one common origin? If every backer of a claim
was copied from the same preprint, the claim has one real witness, not
many -- a common-mode error risk.

Stdlib only. No network.
"""


class SourceGraph:
    """Provenance graph over sources, claims, and derivation edges."""

    def __init__(self):
        # source_id -> set of claim ids it supports
        self._supports = {}
        # derived_id -> set of origin ids it was copied/derived from
        self._derived_from = {}

    # ------------------------------------------------------------------
    # Construction
    # ------------------------------------------------------------------
    def add_source(self, source_id, supports=()):
        """Register a source and the claim ids it backs."""
        self._supports.setdefault(source_id, set()).update(supports)
        self._derived_from.setdefault(source_id, set())

    def add_derivation(self, derived_id, origin_id):
        """Record that derived_id was copied/derived from origin_id."""
        self._derived_from.setdefault(derived_id, set()).add(origin_id)
        self._supports.setdefault(derived_id, set())
        self._supports.setdefault(origin_id, set())
        self._derived_from.setdefault(origin_id, set())

    # ------------------------------------------------------------------
    # Queries
    # ------------------------------------------------------------------
    def roots(self, source_id):
        """Ultimate origin ids of source_id.

        Follows derivation edges upward. A source with no derivation
        edge is its own root. Cycles are handled: traversal stops at
        already-visited nodes, and a pure cycle with no exit to a true
        origin resolves to a single root -- its smallest member id --
        so the walk always terminates and every member of the cycle
        reports the same root.
        """
        if source_id not in self._derived_from:
            return {source_id}
        found = set()
        visited = set()
        stack = [source_id]
        while stack:
            node = stack.pop()
            if node in visited:
                continue
            visited.add(node)
            parents = self._derived_from.get(node, set())
            if not parents:
                found.add(node)
            else:
                stack.extend(parents - visited)
        if not found:
            # Every reachable node sits in a cycle with no exit. The
            # cycle is one tangled origin: name it by its smallest
            # member so every node in the cycle reports the same root.
            found.add(min(visited))
        return found

    def independence_report(self, claim_id):
        """Independence report for one claim."""
        backers = sorted(
            sid for sid, claims in self._supports.items() if claim_id in claims
        )
        root_origins = set()
        for sid in backers:
            root_origins |= self.roots(sid)
        root_origins = sorted(root_origins)
        independent_count = len(root_origins)
        if not backers:
            verdict = "NO_EVIDENCE"
        elif independent_count == 1:
            verdict = "COMMON_MODE"
        else:
            verdict = "INDEPENDENT"
        return {
            "claim": claim_id,
            "backers": backers,
            "root_origins": root_origins,
            "independent_count": independent_count,
            "common_mode_risk": bool(backers) and independent_count == 1,
            "verdict": verdict,
        }

    def audit_all(self):
        """Map every known claim id to its independence report."""
        claims = set()
        for supported in self._supports.values():
            claims |= supported
        return {claim_id: self.independence_report(claim_id) for claim_id in sorted(claims)}
