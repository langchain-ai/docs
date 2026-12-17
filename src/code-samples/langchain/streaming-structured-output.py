# :snippet-start: streaming-structured-output-py
from langchain.agents import create_agent
from langchain.agents.structured_output import ToolStrategy
from langchain.messages import AIMessageChunk
from pydantic import BaseModel, Field


class ContactInfo(BaseModel):
    """Contact information for a person."""

    name: str = Field(description="The person's name")
    email: str = Field(description="The person's email")


agent = create_agent(
    model="gpt-5.4-mini",
    tools=[],
    response_format=ToolStrategy(ContactInfo),
)

structured_response = None
for chunk in agent.stream(
    {
        "messages": [
            {
                "role": "user",
                "content": "Extract contact info: Alice Smith, alice@example.com",
            }
        ]
    },
    stream_mode=["messages", "values"],
    version="v2",
):
    if chunk["type"] == "messages":
        token, _metadata = chunk["data"]
        if isinstance(token, AIMessageChunk):
            for tool_chunk in token.tool_call_chunks or []:
                print(tool_chunk.get("args") or "")
    elif chunk["type"] == "values":
        structured_response = chunk["data"].get("structured_response")

print(structured_response)
# :snippet-end:

# :remove-start:
if __name__ == "__main__":
    assert isinstance(structured_response, ContactInfo), structured_response
    assert structured_response.name.strip(), structured_response
    assert "@" in structured_response.email, structured_response
    print("✓ streaming structured output reads validated response")
# :remove-end:
