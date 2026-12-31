"""Gated release: CitationGate grounding + source independence, combined.

CitationGate's governor decides whether an answer is grounded in the
retrieved chunks. The independence check (independence.py) decides
whether the claim's backing sources are genuinely independent or all
trace to one root. This module wires the two together into a single
release decision for a claim's answer:

    release  <=>  grounded AND independence verdict != COMMON_MODE

A grounded answer whose evidence is one voice repeated is held, not
released. An ungrounded answer is held regardless of its backing.

The governor is the deterministic-rag-governor's real code, unmodified.
It is located, in order: the CITATIONGATE_GOVERNOR_PATH environment
variable; governor.py at the repo root (this module lives in the
repo's independence/ folder, one level below the root); a local
development checkout. Loading is lazy — importing this module never
touches the governor, so test collection cannot fail on the lookup.
The governor imports dotenv; if the interpreter lacks it, run under
an environment that has it (e.g. the .gategard-env venv). Stdlib
only, apart from the governor's own imports. No network.
"""

import importlib.util
import os
import tempfile
from pathlib import Path

from independence import SourceGraph  # noqa: F401  (re-exported for callers)


def _governor_candidates():
    env = os.environ.get("CITATIONGATE_GOVERNOR_PATH")
    if env:
        yield Path(env)
    yield Path(__file__).resolve().parent.parent / "governor.py"
    yield (
        Path.home()
        / "workspace/theodolite-blackbox/repos/deterministic-rag-governor/governor.py"
    )


def _load_governor():
    """Load the real CitationGate governor against a temp database."""
    path = next((p for p in _governor_candidates() if p.is_file()), None)
    if path is None:
        raise FileNotFoundError(
            "CitationGate governor.py not found (looked in "
            "CITATIONGATE_GOVERNOR_PATH, the repo root, and the local "
            "development checkout)"
        )
    tmp = tempfile.NamedTemporaryFile(
        prefix="citationgate-gated-", suffix=".db", delete=False
    )
    tmp.close()
    os.environ["GOVERNOR_DB"] = tmp.name
    spec = importlib.util.spec_from_file_location("rag_governor", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.init_db()
    return mod


_governor = None


def _gov():
    global _governor
    if _governor is None:
        _governor = _load_governor()
    return _governor


def release_decision(answer: str, chunks: list, claim_id: str,
                     graph: SourceGraph) -> dict:
    """Decide whether `answer` may be released for `claim_id`.

    `chunks` are the retrieved source texts the answer is checked
    against; `graph` is the provenance graph the claim's backing is
    read from. Returns the governor's grounded verdict, the full
    independence report, the release boolean, and a plain reason.
    """
    grounded = bool(_gov().citation_check(answer, chunks))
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
