"""Unshut as a LlamaIndex retriever: offline passages with their sources, as scored nodes.

    pip install unshut llama-index-core
    unshut setup starter          # or: wikipedia / complete
    python examples/llamaindex_retriever.py
"""
from typing import List

from llama_index.core.retrievers import BaseRetriever
from llama_index.core.schema import NodeWithScore, QueryBundle, TextNode

from unshut import Library
from unshut.catalog import default_library


class UnshutRetriever(BaseRetriever):
    """Searches an offline Unshut library by meaning. Free, private, no server."""

    def __init__(self, library: Library, k: int = 5, strong_only: bool = False):
        self.library, self.k, self.strong_only = library, k, strong_only
        super().__init__()

    def _retrieve(self, query_bundle: QueryBundle) -> List[NodeWithScore]:
        hits = self.library.search(query_bundle.query_str, self.k)
        if self.strong_only:
            hits = [h for h in hits if h['strong']]
        return [NodeWithScore(node=TextNode(text=h['text'], metadata={k: h[k] for k in ('title', 'section', 'source', 'licence', 'date', 'strong')}),
                              score=h['score']) for h in hits]


if __name__ == '__main__':
    retriever = UnshutRetriever(Library(default_library()), k=3)
    for n in retriever.retrieve('how do I make water safe to drink'):
        m = n.node.metadata
        print(f"{m['title']} / {m['section']}  [{n.score}]  {m['source']}, {m['licence']}\n  {n.node.get_content()[:160]}...\n")
