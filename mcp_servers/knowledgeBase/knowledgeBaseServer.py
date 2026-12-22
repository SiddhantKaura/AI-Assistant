from fastmcp import FastMCP
from rag import search_query_chunks

mcp = FastMCP("knowledge_base_server")


@mcp.tool()
def search_knowledge_base(query):
    chunks = search_query_chunks(query, 2)
    blocks = []
    for chunk in chunks:
        source = chunk["source"]
        chunkId = chunk["chunkId"]
        content = chunk["content"]
        blockContent = f"{source} #{chunkId}\n{content}"
        blocks.append(blockContent)
    return "\n\n".join(blocks)


mcp.run(show_banner=False)
