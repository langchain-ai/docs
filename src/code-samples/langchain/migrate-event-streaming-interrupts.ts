// :remove-start:
import {
  END,
  MemorySaver,
  MessagesAnnotation,
  START,
  StateGraph,
  interrupt,
} from "@langchain/langgraph";

const graph = new StateGraph(MessagesAnnotation)
  .addNode("approve", () => {
    const decision = interrupt({ question: "Send the reply?" });
    return {
      messages: [{ role: "ai", content: `Decision: ${JSON.stringify(decision)}` }],
    };
  })
  .addEdge(START, "approve")
  .addEdge("approve", END)
  .compile({ checkpointer: new MemorySaver() });

const inputs = {
  messages: [{ role: "user", content: "Draft a reply to the customer." }],
};
// :remove-end:

// :snippet-start: migrate-event-streaming-interrupts-js
import { Command, INTERRUPT, isInterrupted } from "@langchain/langgraph";

const config = { configurable: { thread_id: "1" } };

let result = await graph.invoke(inputs, config);
if (isInterrupted(result)) {
  for (const pending of result[INTERRUPT]) {
    console.log(pending.id, pending.value);
  }
  result = await graph.invoke(
    new Command({ resume: { decisions: [{ type: "approve" }] } }),
    config,
  );
}

const finalState = result;
// :snippet-end:

// :remove-start:
if (isInterrupted(finalState)) {
  throw new Error("expected the resumed run to finish");
}
if (!finalState.messages.at(-1)?.text.startsWith("Decision:")) {
  throw new Error("expected the approve node's message");
}
console.log("✓ migrate-event-streaming interrupts sample ran");
// :remove-end:
