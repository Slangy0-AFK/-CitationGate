"""Gated release: CitationGate grounding + source independence, combined.

CitationGate's governor decides whether an answer is grounded in the
retrieved chunks. The independence check (independence.py) decides
whether the claim's backing sources are genuinely independent or all
trace to one root. This module wires the two together into a single
release decision for a claim's answer:

    release  <=>  grounded AND independence verdict != COMMON_MODE

A grounded answer whose evidence is one voice repeated is held, not
released. An ungrounded answer is held regardless of its backing.

The governor is loaded from the deterministic-rag-governor checkout
(real code, unmodified). It imports dotenv; if the interpreter lacks
it, run under an environment that has it (e.g. the .gategard-env
venv). Stdlib only, apart from the governor's own imports. No network.
"""

import importlib.util
import os
import tempfile
from pathlib import Path

from independence import SourceGraph  # noqa: F401  (re-exported for callers)

_GOVERNOR_PATH = (
    Path.home()
    / "workspace/theodolite-blackbox/repos/deterministic-rag-governor/governor.py"
)


def _load_governor():
    """Load the real CitationGate governor against a temp database."""
    tmp = tempfile.NamedTemporaryFile(
        prefix="citationgate-gated-", suffix=".db", delete=False
    )
    tmp.close()
    os.environ["GOVERNOR_DB"] = tmp.name
    spec = importlib.util.spec_from_file_location("rag_governor", _GOVERNOR_PATH)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.init_db()
    return mod


_governor = _load_governor()


def release_decision(answer: str, chunks: list, claim_id: str,
                     graph: SourceGraph) -> dict:
    """Decide whether `answer` may be released for `claim_id`.

    `chunks` are the retrieved source texts the answer is checked
    against; `graph` is the provenance graph the claim's backing is
    read from. Returns the governor's grounded verdict, the full
    independence report, the release boolean, and a plain reason.
    """
    grounded = bool(_governor.citation_check(answer, chunks))
    report = graph.independence_report(claim_id)
    if not grounded:
        release, reason = False, "held: not grounded"
    elif report["verdict"] == "COMMON_MODE":
        release, reason = False, "held: common-mode sources"
    else:
        release, reason = True, "grounded and independent"
    return {
        "grounded": grounded,
        "independence": report,
        "release": release,
        "reason": reason,
    }
