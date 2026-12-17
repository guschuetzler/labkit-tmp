"""Instructor only: semantic_search and hybrid_search, finished (Lab 7 answer).

    apply(path_to_copy_of/knowledge/search.py)    replaces the two TODO functions

Run with `--stub` to test the plumbing with a fake embedder (hashed bag of words)
on a machine where you don't want to load an embedding model:

    uv run --project ../../is456-capstone2 python knowledge_solution.py --stub

The stub's numbers mean nothing about real embeddings. It only proves that
build, load, rank, fuse and score all run.
"""

import re
import sys
import zlib
from pathlib import Path

SOLUTION = '''
def semantic_search(query: str, k: int = 3) -> list[tuple[float, dict]]:
    """Rank chunks by how close their meaning is to the query's."""
    vectors, chunks = load_index()
    similarity = vectors @ embed([query])[0]
    best = np.argsort(-similarity)[:k]
    return [(float(similarity[i]), chunks[i]) for i in best]


def hybrid_search(query: str, k: int = 3) -> list[tuple[float, dict]]:
    """Combine keyword and semantic results with reciprocal rank fusion."""
    fused: dict[str, float] = {}
    by_id: dict[str, dict] = {}
    for results in (keyword_search(query, k=10), semantic_search(query, k=10)):
        for rank, (_score, chunk) in enumerate(results, 1):
            fused[chunk["id"]] = fused.get(chunk["id"], 0.0) + 1 / (60 + rank)
            by_id[chunk["id"]] = chunk
    best = sorted(fused, key=lambda chunk_id: -fused[chunk_id])[:k]
    return [(fused[chunk_id], by_id[chunk_id]) for chunk_id in best]
'''


def apply(search_path: Path) -> None:
    text = search_path.read_text()
    start = text.index("def semantic_search(")
    end = text.index('METHODS = {"keyword"')
    search_path.write_text(text[:start] + SOLUTION.strip() + "\n\n\n" + text[end:])


DESCRIPTION = """Search Summit Ridge's purchasing policy, accounts payable procedures and supplier contracts, and get back the three most relevant passages with their sources. Use it when the right action depends on a rule you have not read in this conversation, or on a specific supplier's contract terms (freight, surcharges, partial shipments, payment terms, invoice numbering). Query with the supplier's name plus the topic, or an exact contract or item number. Do not use it for facts about a particular invoice: get_invoice has those."""

DESCRIPTION_RETURNS = """Search Summit Ridge's returns policy, customer service procedures, membership terms and manufacturer warranty agreements, and get back the three most relevant passages with their sources. Use it when the right action depends on a rule you have not read in this conversation, or on a specific brand's warranty or a fee, form or code. Query with the brand or product name plus the topic, or an exact form or agreement number. Do not use it for facts about a particular return request: get_return has those."""


def attach(work: Path, method: str = "hybrid_search") -> None:
    """Lab 7 part 5: choose the search, write the description, put the tool in the agent's list."""
    tool = work / "knowledge" / "tool.py"
    text = tool.read_text()
    text = text.replace("from knowledge.search import keyword_search", f"from knowledge.search import {method}")
    text = text.replace("SEARCH = keyword_search  # Lab 7: change this to the method that won", f"SEARCH = {method}")
    start = text.index('    """Search Summit Ridge')
    end = text.index("    results = SEARCH(")
    tools = work / "agent" / "tools.py"
    description = DESCRIPTION_RETURNS if "def get_return" in tools.read_text() else DESCRIPTION
    text = text[:start] + '    """' + description.strip('"') + '"""\n' + text[end:]
    tool.write_text(text)
    text = tools.read_text()
    old = re.search(r"READ_TOOLS = \[list_inbox, (\w+), lookup_policy\]", text)  # get_invoice or get_return
    assert old, "READ_TOOLS line not found"
    tools.write_text(text.replace(old.group(), f"from knowledge.tool import search_knowledge  # noqa: E402\n\nREAD_TOOLS = [list_inbox, {old.group(1)}, search_knowledge]"))


def stub_embed(texts):
    """A fake embedder: each word is hashed into one of 256 slots. Deterministic, instant, meaningless."""
    import numpy as np

    out = np.zeros((len(texts), 256), dtype=np.float32)
    for row, text in enumerate(texts):
        for word in re.findall(r"[a-z0-9]+", text.lower()):
            out[row, zlib.crc32(word.encode()) % 256] += 1
    return out / np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-9)


if __name__ == "__main__":
    import os
    import shutil
    import tempfile

    starter = Path(__file__).parent.parent.parent / f"is456-capstone2-{os.environ.get('PROCESS', 'invoices')}"
    work = Path(tempfile.mkdtemp(prefix="capstone2-knowledge-"))
    shutil.copytree(starter, work, ignore=shutil.ignore_patterns(".venv", ".git", "traces", "__pycache__", "index"), dirs_exist_ok=True)
    apply(work / "knowledge" / "search.py")
    os.chdir(work)
    sys.path.insert(0, str(work))
    import knowledge.search as search

    if "--stub" in sys.argv:
        search.embed = stub_embed
    search.build_index()
    import knowledge.eval_retrieval as ev

    sys.argv = ["eval_retrieval"]
    ev.main()
