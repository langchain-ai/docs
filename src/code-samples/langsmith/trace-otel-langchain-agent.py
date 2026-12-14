# :remove-start:
import os

if not os.environ.get("OPENAI_API_KEY"):
    print("OPENAI_API_KEY not set; skipping trace-otel-langchain-agent")
    raise SystemExit(0)
# :remove-end:

# :snippet-start: trace-otel-langchain-agent-py
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI

# Create a chain
prompt = ChatPromptTemplate.from_template("Tell me a joke about {topic}")
# KEEP MODEL
model = ChatOpenAI(model="gpt-6.1-sol")
chain = prompt | model

# Run the chain
result = chain.invoke({"topic": "programming"})
print(result.content)
# :snippet-end:

# :remove-start:
assert result.content, "expected a non-empty response"
print("✓ trace-otel-langchain-agent validated")
# :remove-end:
