// :remove-start:
import {
  Annotation,
  END,
  MemorySaver,
  START,
  StateGraph,
  interrupt,
} from "@langchain/langgraph";

const StreamState = Annotation.Root({
  step: Annotation<number>(),
  done: Annotation<boolean>(),
});

function firstInterrupt(_state: typeof StreamState.State) {
  interrupt("first question");
  return { step: 1 };
}

function secondInterrupt(_state: typeof StreamState.State) {
  interrupt("second question");
  return { done: true };
}

const graph = new StateGraph(StreamState)
  .addNode("first", firstInterrupt)
  .addNode("second", secondInterrupt)
  .addEdge(START, "first")
  .addEdge("first", "second")
  .addEdge("second", END)
  .compile({ checkpointer: new MemorySaver() });

const config = { configurable: { thread_id: "stream-1" } };
const initialInput: Record<string, unknown> = {};

function displayStreamingContent(_content: string): void {
  // Application-specific UI hook
}

const questions: unknown[] = [];

async function getUserInput(interruptInfo: unknown): Promise<string> {
  questions.push(interruptInfo);
  return "ok";
}
// :remove-end:

// :snippet-start: langgraph-interrupts-hitl-stream-js
import { AIMessage } from "@langchain/core/messages";
import {
  Command,
  INTERRUPT,
  isInterrupted,
  type Interrupt,
} from "@langchain/langgraph";

let streamInput: Record<string, unknown> | Command = initialInput;

while (true) {
  let interrupts: Interrupt[] = [];
  for await (const [namespace, mode, chunk] of await graph.stream(
    streamInput,
    { ...config, streamMode: ["messages", "updates"], subgraphs: true },
  )) {
    if (mode === "messages") {
      const [message] = chunk;
      if (AIMessage.isInstance(message) && message.text) {
        displayStreamingContent(message.text);
      }
    } else if (mode === "updates" && isInterrupted(chunk)) {
      interrupts = chunk[INTERRUPT];
    }
  }

  if (interrupts.length === 0) break;

  const userResponse = await getUserInput(interrupts[0].value);
  streamInput = new Command({ resume: userResponse });
}
// :snippet-end:

// :remove-start:
const finalState = await graph.getState(config);
if (JSON.stringify(questions) !== JSON.stringify(["first question", "second question"])) {
  throw new Error(`Expected two questions, got ${JSON.stringify(questions)}`);
}
if (!finalState.values.done) {
  throw new Error(`Expected done=true, got ${JSON.stringify(finalState.values)}`);
}
console.log("✓ langgraph-interrupts-hitl-stream");
// :remove-end:
