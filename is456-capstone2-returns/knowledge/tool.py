"""The knowledge tool for the agent (Lab 7).

Add search_knowledge to TOOLS in agent/tools.py, in place of lookup_policy,
once you've chosen the search method that scored best on queries.jsonl.
"""

from langchain_core.tools import tool

from knowledge.search import keyword_search

SEARCH = keyword_search  # Lab 7: change this to the method that won


@tool
def search_knowledge(query: str) -> str:
    """Search Summit Ridge's policies, procedures and agreements. TODO (Lab 7): say what is in here, when to use it, and what a good query looks like."""
    results = SEARCH(query, k=3)
    if not results:
        return f"Nothing found for {query!r}. Try the product or brand name, a section or form number, or different words for the topic."
    return "\n\n".join(f"[source: {chunk['id']}]\n{chunk['text']}" for _score, chunk in results)
