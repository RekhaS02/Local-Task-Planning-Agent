# Task Planning AI Agent (Local, via Ollama)

A small AI agent that runs entirely on your own machine - no API key, no
cloud calls. You give it a goal in plain English ("plan a birthday party",
"mark the cake task done", "what's still pending?") and it figures out
which steps to take on its own, using a set of tools you define in Python.

It follows the **ReAct** pattern (Reasoning + Acting): the model reasons
about what to do, picks a tool, your code runs the tool, the result goes
back to the model, and it repeats until the goal is done.

## How it's organized

```
task-planning-agent/
├── agent.py         # the control loop (the "brain") - talks to Ollama, runs tools
├── tools.py          # the actual task functions (add/list/complete/etc.) + their schemas
├── storage.py        # reads/writes tasks.json so tasks persist between runs
├── requirements.txt
└── tasks.json         # created automatically the first time you add a task
```

## 1. Install Ollama

Download and install Ollama from https://ollama.com (available for macOS,
Windows, and Linux). Then pull a model that supports **tool calling**:

```bash
ollama pull llama3.1
```

Other tool-calling-capable models you can swap in instead (edit `MODEL` in
`agent.py`): `qwen2.5`, `llama3.2`, `mistral-nemo`.

## 2. Set up the Python project

```bash
cd task-planning-agent
python3 -m venv .venv
source .venv/bin/activate      # on Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## 3. Run it

Make sure Ollama is running in the background (it usually starts
automatically after install, or run `ollama serve`), then:

```bash
python3 agent.py
```

Example session:

```
You: Help me plan a small birthday party next month
  -> using tool: add_task({'title': 'Pick a date and book a venue', 'priority': 'high'})
  -> using tool: add_task({'title': 'Create guest list and send invites', 'priority': 'high'})
  -> using tool: add_task({'title': 'Order a cake', 'priority': 'medium'})

Agent: I've broken your party planning into 3 tasks: booking a venue,
sending invites, and ordering a cake. All set as pending.

You: mark the cake task as done
  -> using tool: list_tasks({'status_filter': 'pending'})
  -> using tool: complete_task({'task_id': 'af9f549e'})

Agent: Done! "Order a cake" is now marked completed.
```

## How the code works (plain-English walkthrough)

**storage.py** is just a file reader/writer. It loads `tasks.json` into a
Python list, and saves a list back to `tasks.json`. This is the agent's
memory - without it, all tasks would disappear every time you closed the
program.

**tools.py** defines what the agent is *able to do*. Each tool is a normal
Python function (e.g. `add_task`, `complete_task`). Next to the functions,
`TOOLS_SCHEMA` describes each one in a format the LLM can read: its name,
what it does, and what parameters it needs. The LLM never runs this code -
it only ever says "I'd like to call `add_task` with `title='Order a
cake'`", and it's our own Python code that actually executes it.

**agent.py** is the loop that ties it together:
1. Send the conversation so far to the model, along with the tool schemas.
2. The model replies either with a final text answer, or with one or more
   tool calls it wants to make.
3. If there are tool calls, look up the matching Python function in
   `AVAILABLE_TOOLS`, call it with the arguments the model provided, and
   get back a result (e.g. `{"status": "success", "task": {...}}`).
4. Add that result to the conversation as a `"tool"` message, and go back
   to step 1 - now the model can see the result and decide what to do
   next.
5. This repeats until the model stops calling tools (it's satisfied) or
   a safety limit (`MAX_STEPS`) is hit, which stops it from looping forever.

This is the same basic loop used by most "agent" frameworks - the only
difference between this and a simple chatbot is that the model is allowed
to take several actions in a row before replying, instead of just
generating one block of text.

## Notes / things to tune

- **MAX_STEPS** in `agent.py` caps how many tool calls the agent can chain
  per turn - raise it for more complex multi-step goals.
- Not all local models support tool calling well. If the agent never calls
  any tools, try `qwen2.5` or a larger model size.
- Tasks are stored per-machine in `tasks.json`, which is gitignored since
  it's personal data, not source code.
