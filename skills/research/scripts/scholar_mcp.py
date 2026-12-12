"""Optional read-only stdio adapter for the research skill."""

import sys
from typing import Literal

sys.dont_write_bytecode = True

from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations
from scholar import lookup

server = FastMCP("scholarship")


@server.tool(annotations=ToolAnnotations(readOnlyHint=True, openWorldHint=True))
def literature(action: Literal["arxiv", "search", "work", "references", "citations", "check"],
               query: str, page: int = 1) -> dict:
    """Look up public research. Send public queries only. Use arxiv for
    preprints by keywords or versioned ID. Search OpenAlex by keywords
    (search), use DOI or OpenAlex ID for metadata (work), earlier works cited
    (references) or papers citing it (citations). Use check with a DOI for
    Crossref updates. Results are leads, not full-text evidence. Pages start at 1.
    """
    return lookup(action, query, page)


if __name__ == "__main__":
    server.run(transport="stdio")
