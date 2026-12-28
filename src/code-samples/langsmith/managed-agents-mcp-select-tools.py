from managed_deepagents import define_mcp

# :remove-start:
server_config = (
    # :remove-end:
    # :snippet-start: managed-agents-mcp-select-tools-py
    {
        "transport": "http",
        "url": "https://docs.langchain.com/mcp",
        "include_tools": ["search_docs_by_lang_chain"],
    }
    # :snippet-end:
    # :remove-start:
)

mcp = define_mcp(
    servers={
        "langchainDocs": server_config,
    },
)

assert mcp.config["servers"]["langchainDocs"]["include_tools"] == [
    "search_docs_by_lang_chain"
]
print("✓ managed-agents-mcp-select-tools validated")
# :remove-end:
