# :snippet-start: event-streaming-structured-output-py
from pydantic import BaseModel, Field

from langchain.agents import create_agent
from langchain.agents.structured_output import ToolStrategy


class ContactInfo(BaseModel):
    """Contact information for a person."""

    name: str = Field(description="The person's name")
    email: str = Field(description="The person's email")


agent = create_agent(
    model="gpt-5-nano",
    tools=[],
    response_format=ToolStrategy(ContactInfo),
)

stream = agent.stream_events(
    {
        "messages": [
            {
                "role": "user",
                "content": "Extract contact info: Alice Smith, alice@example.com",
            }
        ]
    },
    version="v3",
)

for message in stream.messages:
    for chunk in message.tool_calls:
        print(chunk)

print(stream.output["structured_response"])
# :snippet-end:

# :remove-start:
if __name__ == "__main__":
    structured_response = stream.output["structured_response"]
    assert isinstance(structured_response, ContactInfo), structured_response
    assert structured_response.name.strip(), structured_response
    assert "@" in structured_response.email, structured_response
    print("✓ event streaming structured output reads validated response")
# :remove-end:
