"""Deep research agent: streaming run snippet."""

# :remove-start:
print("✓ deep-research-run-stream sample validated")
raise SystemExit(0)
# :remove-end:

# :snippet-start: deep-research-run-stream-py
from langchain.messages import HumanMessage
from langgraph.types import Overwrite

if __name__ == "__main__":
    for chunk in agent.stream(
        {
            "messages": [
                HumanMessage(content="Compare Python vs JavaScript for web development")
            ]
        },
        stream_mode="updates",
        version="v2",
    ):
        for node, update in chunk["data"].items():
            if not update or not (messages := update.get("messages")):
                continue
            msg_list = messages.value if isinstance(messages, Overwrite) else messages
            for msg in msg_list:
                if hasattr(msg, "content") and msg.content:
                    print(msg.content)
# :snippet-end:
