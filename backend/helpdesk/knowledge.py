"""The handbook: load it, split it, and search it."""

from pathlib import Path

from langchain_core.documents import Document
from langchain_core.tools import BaseTool, StructuredTool
from langchain_core.vectorstores import VectorStore
from langchain_text_splitters import MarkdownHeaderTextSplitter

HANDBOOK_DIR = Path(__file__).parent.parent / "handbook"

SEARCH_DESCRIPTION = """Search the Brightside Studio staff handbook.

Use it for every question about company policy: remote work, expenses,
time off, equipment. Returns the best matching passages with their source."""


def load_chunks(directory: Path = HANDBOOK_DIR) -> list[Document]:
    """One chunk per `##` section, tagged with the file it came from."""
    splitter = MarkdownHeaderTextSplitter([("#", "page"), ("##", "section")], strip_headers=False)
    chunks: list[Document] = []
    for path in sorted(directory.glob("*.md")):
        for chunk in splitter.split_text(path.read_text(encoding="utf-8")):
            chunk.metadata["source"] = path.name
            chunks.append(chunk)
    return chunks


def _passages(documents: list[Document]) -> str:
    if not documents:
        return "No matching passage in the handbook."
    return "\n\n".join(
        f"[source: {doc.metadata.get('source', 'unknown')}]\n{doc.page_content}"
        for doc in documents
    )


def make_search_tool(store: VectorStore) -> BaseTool:
    """The agent's one tool. The API calls it async; evals and scripts call it sync."""

    def search(query: str) -> str:
        return _passages(store.similarity_search(query, k=3))

    async def asearch(query: str) -> str:
        return _passages(await store.asimilarity_search(query, k=3))

    return StructuredTool.from_function(
        func=search,
        coroutine=asearch,
        name="search_handbook",
        description=SEARCH_DESCRIPTION,
    )
