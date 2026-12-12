"""Unshut as a LangChain retriever: offline passages first, with their sources, as LangChain Documents.

    pip install unshut langchain-core
    unshut setup starter          # or: wikipedia / complete
    python examples/langchain_retriever.py
"""
from typing import List

from langchain_core.callbacks import CallbackManagerForRetrieverRun
from langchain_core.documents import Document
from langchain_core.retrievers import BaseRetriever

from unshut import Library
from unshut.catalog import default_library


class UnshutRetriever(BaseRetriever):
    """Searches an offline Unshut library by meaning. Free, private, no server."""
    library: object
    k: int = 5
    strong_only: bool = False      # True: drop weak matches, so the chain can fall back to the web instead

    def _get_relevant_documents(self, query: str, *, run_manager: CallbackManagerForRetrieverRun) -> List[Document]:
        hits = self.library.search(query, self.k)
        if self.strong_only:
            hits = [h for h in hits if h['strong']]
        return [Document(page_content=h['text'],
                         metadata={k: h[k] for k in ('title', 'section', 'source', 'licence', 'date', 'score', 'strong')})
                for h in hits]


if __name__ == '__main__':
    retriever = UnshutRetriever(library=Library(default_library()), k=3)
    for doc in retriever.invoke('how do I treat a burn'):
        m = doc.metadata
        print(f"{m['title']} / {m['section']}  [{m['score']}]  {m['source']}, {m['licence']}\n  {doc.page_content[:160]}...\n")
