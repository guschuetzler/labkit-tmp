"""Three ways to search Summit Ridge's policies and contracts (Lab 7).

    uv run -m knowledge.search build                       # embed the documents (needed for semantic and hybrid)
    uv run -m knowledge.search keyword "a question"
    uv run -m knowledge.search semantic "a question"
    uv run -m knowledge.search hybrid "a question"

keyword_search is finished. semantic_search and hybrid_search are the knowledge
lead's job. Every search returns a list of (score, chunk), best first.
"""

import json
import math
import re
import sys
import urllib.request
from collections import Counter
from pathlib import Path

import numpy as np

from agent import config

DOCS = Path(__file__).parent / "docs"
INDEX = Path(__file__).parent / "index"


# --- Chunks -------------------------------------------------------------------


def load_chunks() -> list[dict]:
    """Split every document into one chunk per '## ' section.

    A chunk looks like:
        {"id": "contracts/kings-peak-tent-msa.md#Freight",
         "doc": "contracts/kings-peak-tent-msa.md", "title": "Master Supply Agreement: Kings Peak Tent Co.",
         "heading": "Freight", "text": "Freight is not included ..."}

    Whatever comes before the first '## ' becomes a chunk with the heading "Overview".
    """
    chunks = []
    for path in sorted(DOCS.rglob("*.md")):
        doc = path.relative_to(DOCS).as_posix()
        top, *sections = path.read_text(encoding="utf-8").split("\n## ")
        title, _, overview = top.lstrip("# ").partition("\n")
        parts = [("Overview", overview.strip())] + [tuple(s.partition("\n")[::2]) for s in sections]
        for heading, text in parts:
            if text.strip():
                chunks.append({"id": f"{doc}#{heading.strip()}", "doc": doc, "title": title.strip(), "heading": heading.strip(), "text": text.strip()})
    return chunks


def chunk_text(chunk: dict) -> str:
    """The text that gets searched and embedded for a chunk. Changing this changes every result."""
    return f"{chunk['title']}\n{chunk['heading']}\n{chunk['text']}"


# --- Keyword search (finished) --------------------------------------------------


def tokenize(text: str) -> list[str]:
    """Lowercase words and codes. 'TR-000913' stays one token, and so does 'RN-70D'."""
    return re.findall(r"[a-z0-9]+(?:[-/.][a-z0-9]+)*", text.lower())


def keyword_search(query: str, k: int = 3, chunks: list[dict] | None = None) -> list[tuple[float, dict]]:
    """BM25: the standard keyword ranking. A chunk scores higher when it contains the query's words, more so for rare words, less so for long chunks."""
    chunks = chunks or load_chunks()
    docs = [tokenize(chunk_text(c)) for c in chunks]
    average = sum(len(d) for d in docs) / len(docs)
    in_how_many = Counter(word for d in docs for word in set(d))
    scores = []
    for tokens, chunk in zip(docs, chunks):
        counts = Counter(tokens)
        score = 0.0
        for word in tokenize(query):
            if word not in counts:
                continue
            rarity = math.log(1 + (len(docs) - in_how_many[word] + 0.5) / (in_how_many[word] + 0.5))
            score += rarity * counts[word] * 2.5 / (counts[word] + 1.5 * (0.25 + 0.75 * len(tokens) / average))
        scores.append((score, chunk))
    scores.sort(key=lambda pair: -pair[0])
    return [pair for pair in scores[:k] if pair[0] > 0]


# --- Embeddings -----------------------------------------------------------------


def embed(texts: list[str]) -> np.ndarray:
    """Turn each text into a vector with the local embedding model. Returns one row per text, each of length 1."""
    request = urllib.request.Request(
        f"{config.OLLAMA_BASE_URL}/api/embed",
        data=json.dumps({"model": config.EMBED_MODEL, "input": texts}).encode(),
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=300) as response:
            vectors = np.array(json.loads(response.read())["embeddings"], dtype=np.float32)
    except OSError as error:
        raise SystemExit(f"Couldn't get embeddings from Ollama at {config.OLLAMA_BASE_URL}: {error}\nIs Ollama running, and have you run `ollama pull {config.EMBED_MODEL}`?")
    return vectors / np.linalg.norm(vectors, axis=1, keepdims=True)


def build_index() -> None:
    """Embed every chunk once and save the vectors. Run again whenever the documents or chunk_text() change."""
    chunks = load_chunks()
    vectors = embed([chunk_text(c) for c in chunks])
    INDEX.mkdir(exist_ok=True)
    np.save(INDEX / "vectors.npy", vectors)
    (INDEX / "ids.json").write_text(json.dumps([c["id"] for c in chunks]))
    print(f"Embedded {len(chunks)} chunks with {config.EMBED_MODEL}: {vectors.shape[1]} numbers each. Saved to {INDEX}.")


def load_index() -> tuple[np.ndarray, list[dict]]:
    """The saved vectors and their chunks, in the same order."""
    if not (INDEX / "vectors.npy").exists():
        raise SystemExit("No index yet. Run: uv run -m knowledge.search build")
    by_id = {c["id"]: c for c in load_chunks()}
    ids = json.loads((INDEX / "ids.json").read_text())
    if set(ids) != set(by_id):
        raise SystemExit("The documents changed since the index was built. Run: uv run -m knowledge.search build")
    return np.load(INDEX / "vectors.npy"), [by_id[i] for i in ids]


# --- Semantic and hybrid search (Lab 7) -----------------------------------------


def semantic_search(query: str, k: int = 3) -> list[tuple[float, dict]]:
    """Rank chunks by how close their meaning is to the query's.

    TODO (Lab 7):
      1. vectors, chunks = load_index()
      2. Embed the query with embed([query]). You get one row.
      3. Every vector has length 1, so the cosine similarity between the query and
         every chunk is one matrix multiplication: vectors @ query_vector.
      4. Return the k highest as (score, chunk), best first.
    """
    raise SystemExit("semantic_search isn't written yet (knowledge/search.py).")


def hybrid_search(query: str, k: int = 3) -> list[tuple[float, dict]]:
    """Combine keyword and semantic results with reciprocal rank fusion.

    TODO (Lab 7):
      1. Get the top 10 from keyword_search and the top 10 from semantic_search.
      2. A chunk's fused score is the sum, over the lists it appears in, of 1 / (60 + its rank in that list),
         where rank 1 is the best. A chunk both methods like beats a chunk only one of them loves.
      3. Return the k highest as (score, chunk), best first.
    """
    raise SystemExit("hybrid_search isn't written yet (knowledge/search.py).")


METHODS = {"keyword": keyword_search, "semantic": semantic_search, "hybrid": hybrid_search}

if __name__ == "__main__":
    if len(sys.argv) == 2 and sys.argv[1] == "build":
        build_index()
    elif len(sys.argv) == 3 and sys.argv[1] in METHODS:
        for score, chunk in METHODS[sys.argv[1]](sys.argv[2]):
            print(f"{score:7.3f}  {chunk['id']}\n         {chunk['text'][:160]}...\n")
    else:
        raise SystemExit(__doc__)
