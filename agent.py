"""
agent.py
--------
The control loop (the "brain") of the agent. This is where the ReAct
pattern (Reasoning + Acting) actually happens:

  1. We send the conversation so far to the local LLM (via Ollama),
     along with the list of tools it's allowed to use.
  2. The LLM replies with either:
       a) a normal text answer  -> we print it and stop, OR
       b) one or more "tool calls" -> it wants us to run a function
  3. If it asked for tool calls, we actually run those Python functions,
     take their results, and feed the results back into the conversation.
  4. We repeat from step 1. The LLM now sees the tool results and decides
     what to do next - call another tool, or give a final answer.

This keeps going until the LLM is satisfied (no more tool calls) or we
hit a safety limit (MAX_STEPS), which prevents infinite loops.
"""

import json
from datetime import date

import ollama

from tools import TOOLS_SCHEMA, AVAILABLE_TOOLS

# Any Ollama model that supports "tool calling" works here.
# Good options: "llama3.1", "llama3.2", "qwen2.5", "mistral-nemo"
MODEL = "qwen2.5:3b"

MAX_STEPS = 8  # safety limit so the agent can't loop forever

SYSTEM_PROMPT = f"""You are a helpful Task Planning Agent.
Today's date is {date.today().isoformat()}.

You help the user manage a task list using the tools available to you.
You can:
- Add individual tasks (add_task)
- List existing tasks (list_tasks)
- Mark tasks as completed (complete_task)
- Change a task's priority (update_priority)
- Delete tasks (delete_task)

When the user gives you a big goal or project (e.g. "plan a birthday party"),
break it down into clear, individual, actionable tasks and add each one
separately using add_task. Give sensible priorities and due dates when you
can infer them.

Always check list_tasks first if you need to know what already exists
before completing, updating, or deleting something by id.

Once you've finished doing what the user asked, reply with a short,
plain-text summary of what you did. Do not call any more tools at that point.
"""


def run_agent(user_message, messages=None):
    """
    Run one user turn through the ReAct loop.
    `messages` is the running conversation history (so the agent has memory
    within a session). If None, a fresh conversation is started.
    """
    if messages is None:
        messages = [{"role": "system", "content": SYSTEM_PROMPT}]

    messages.append({"role": "user", "content": user_message})

    for step in range(MAX_STEPS):
        response = ollama.chat(model=MODEL, messages=messages, tools=TOOLS_SCHEMA)
        msg = response.message

        # Add the assistant's reply (as plain dict) to the conversation history
        messages.append(msg.model_dump())

        tool_calls = msg.tool_calls

        # Case 1: no tool calls -> the LLM is giving its final answer
        if not tool_calls:
            print(f"\nAgent: {msg.content}\n")
            return messages

        # Case 2: the LLM wants to use one or more tools
        for call in tool_calls:
            name = call.function.name
            args = call.function.arguments or {}

            print(f"  -> using tool: {name}({args})")

            if name in AVAILABLE_TOOLS:
                try:
                    result = AVAILABLE_TOOLS[name](**args)
                except Exception as e:
                    result = {"status": "error", "message": str(e)}
            else:
                result = {"status": "error", "message": f"Unknown tool '{name}'"}

            # Feed the tool's result back into the conversation as a "tool" message,
            # so the LLM can read it on its next turn through the loop.
            messages.append({
                "role": "tool",
                "content": json.dumps(result),
            })

    print("\nAgent: I stopped after reaching the maximum number of steps "
          "without a final answer. Try rephrasing your request.\n")
    return messages


def main():
    print("Task Planning Agent (running locally via Ollama)")
    print(f"Model: {MODEL}")
    print("Type a goal or task request. Type 'quit' to exit.\n")

    conversation = None  # holds chat history across turns in this session

    while True:
        try:
            user_input = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            break

        if user_input.lower() in ("quit", "exit"):
            print("Goodbye!")
            break
        if not user_input:
            continue

        conversation = run_agent(user_input, conversation)


if __name__ == "__main__":
    main()
