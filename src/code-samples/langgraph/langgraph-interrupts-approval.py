# :snippet-start: langgraph-interrupts-approval-py
from typing import Literal, Optional, TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt


class ApprovalState(TypedDict):
    action_details: str
    status: Optional[Literal["pending", "approved", "rejected"]]


def approval_node(state: ApprovalState) -> Command[Literal["proceed", "cancel"]]:
    # Expose details so the caller can render them in a UI
    decision = interrupt(
        {
            "question": "Approve this action?",
            "details": state["action_details"],
        }
    )

    # Route to the appropriate node after resume
    return Command(goto="proceed" if decision is True else "cancel")


def proceed_node(state: ApprovalState):
    return {"status": "approved"}


def cancel_node(state: ApprovalState):
    return {"status": "rejected"}


builder = StateGraph(ApprovalState)
builder.add_node("approval", approval_node)
builder.add_node("proceed", proceed_node)
builder.add_node("cancel", cancel_node)
builder.add_edge(START, "approval")
builder.add_edge("proceed", END)
builder.add_edge("cancel", END)

# Use a more durable checkpointer in production
checkpointer = InMemorySaver()
graph = builder.compile(checkpointer=checkpointer)

config = {"configurable": {"thread_id": "approval-123"}}
initial = graph.invoke(
    {"action_details": "Transfer $500", "status": "pending"},
    config=config,
    version="v2",
)
print(initial.interrupts)  # -> (Interrupt(value={'question': ..., 'details': ...}),)

# Resume with the decision; True routes to proceed, False to cancel
resumed = graph.invoke(Command(resume=True), config=config, version="v2")
print(resumed.value["status"])
# :snippet-end:

# :remove-start:
if __name__ == "__main__":
    assert resumed.value["status"] == "approved"

    # A truthy value other than True must not approve the action
    text_config = {"configurable": {"thread_id": "approval-456"}}
    graph.invoke(
        {"action_details": "Transfer $500", "status": "pending"},
        config=text_config,
        version="v2",
    )
    rejected = graph.invoke(Command(resume="no"), config=text_config, version="v2")
    assert rejected.value["status"] == "rejected"
    print("✓ langgraph-interrupts-approval")
# :remove-end:
