"""Score each search method on the labelled queries (Lab 7).

    uv run -m knowledge.eval_retrieval                 # every method that works
    uv run -m knowledge.eval_retrieval keyword         # one method
    uv run -m knowledge.eval_retrieval keyword --misses

Two numbers per method:
  hit@3  the share of queries where a relevant chunk is in the top three
  MRR    mean reciprocal rank: 1 if the first relevant chunk is ranked first, 1/2 if second, ... averaged
"""

import json
import sys
from pathlib import Path

from knowledge.search import METHODS, load_chunks

QUERIES = [json.loads(line) for line in (Path(__file__).parent / "queries.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]


def check_labels() -> None:
    ids = {c["id"] for c in load_chunks()}
    for q in QUERIES:
        for chunk_id in q["relevant"]:
            if chunk_id not in ids:
                raise SystemExit(f"{q['id']} names a chunk that doesn't exist: {chunk_id}")


def evaluate(name: str) -> dict:
    search = METHODS[name]
    rows = []
    for q in QUERIES:
        found = [chunk["id"] for _score, chunk in search(q["query"], k=10)]
        rank = next((i for i, chunk_id in enumerate(found, 1) if chunk_id in q["relevant"]), None)
        rows.append({**q, "rank": rank, "top": found[:3]})
    return {"name": name, "rows": rows}


def summarize(result: dict, kind: str | None = None) -> tuple[float, float, int]:
    rows = [r for r in result["rows"] if kind is None or r["type"] == kind]
    hit = sum(1 for r in rows if r["rank"] and r["rank"] <= 3) / len(rows)
    mrr = sum(1 / r["rank"] for r in rows if r["rank"]) / len(rows)
    return hit, mrr, len(rows)


def main() -> None:
    check_labels()
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    names = args or list(METHODS)
    results = []
    for name in names:
        try:
            results.append(evaluate(name))
        except SystemExit as stop:
            print(f"({name}: {stop})")
    if not results:
        return

    kinds = ["paraphrase", "identifier", "mixed", None]
    print(f"\n{'method':10}" + "".join(f"{(k or 'ALL'):>22}" for k in kinds))
    print(f"{'':10}" + "".join(f"{'hit@3   MRR   n':>22}" for _ in kinds))
    for result in results:
        cells = []
        for kind in kinds:
            hit, mrr, n = summarize(result, kind)
            cells.append(f"{hit:>12.0%}  {mrr:.2f}  {n:>2}")
        print(f"{result['name']:10}" + "".join(cells))

    if "--misses" in sys.argv:
        for result in results:
            print(f"\nMisses for {result['name']} (no relevant chunk in the top 3):")
            for r in result["rows"]:
                if not r["rank"] or r["rank"] > 3:
                    print(f"  {r['id']} [{r['type']}] {r['query']}\n      wanted {r['relevant'][0]}\n      got    {r['top'][0] if r['top'] else '(nothing)'}")


if __name__ == "__main__":
    main()
