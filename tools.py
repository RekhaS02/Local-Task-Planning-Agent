"""
tools.py
--------
These are the "hands" of the agent - plain Python functions that do real
work (adding/completing/deleting tasks). The LLM never runs this code
itself; it only ever asks for a tool by name with some arguments, and our
agent.py loop is what actually calls these functions and returns the result.

Each tool has two parts:
  1. The Python function itself (what actually happens).
  2. A JSON "schema" describing the tool's name, purpose, and parameters,
     so the LLM knows the tool exists and how to call it correctly.
"""

import uuid
from storage import load_tasks, save_tasks


def add_task(title, priority="medium", due_date=None):
    """Add a new task to the list."""
    tasks = load_tasks()
    task = {
        "id": str(uuid.uuid4())[:8],   # short random id, e.g. "a1b2c3d4"
        "title": title,
        "priority": priority,          # "low" | "medium" | "high"
        "due_date": due_date,          # "YYYY-MM-DD" or None
        "status": "pending",           # "pending" | "completed"
    }
    tasks.append(task)
    save_tasks(tasks)
    return {"status": "success", "task": task}


def list_tasks(status_filter="all"):
    """List tasks, optionally filtered by status ('pending', 'completed', or 'all')."""
    tasks = load_tasks()
    if status_filter != "all":
        tasks = [t for t in tasks if t["status"] == status_filter]
    return {"count": len(tasks), "tasks": tasks}


def complete_task(task_id):
    """Mark a task as completed by its id."""
    tasks = load_tasks()
    for t in tasks:
        if t["id"] == task_id:
            t["status"] = "completed"
            save_tasks(tasks)
            return {"status": "success", "task": t}
    return {"status": "error", "message": f"No task found with id '{task_id}'"}


def update_priority(task_id, priority):
    """Change a task's priority by its id."""
    tasks = load_tasks()
    for t in tasks:
        if t["id"] == task_id:
            t["priority"] = priority
            save_tasks(tasks)
            return {"status": "success", "task": t}
    return {"status": "error", "message": f"No task found with id '{task_id}'"}


def delete_task(task_id):
    """Remove a task by its id."""
    tasks = load_tasks()
    new_tasks = [t for t in tasks if t["id"] != task_id]
    if len(new_tasks) == len(tasks):
        return {"status": "error", "message": f"No task found with id '{task_id}'"}
    save_tasks(new_tasks)
    return {"status": "success", "deleted_id": task_id}


# Lookup table: tool name (string) -> actual Python function.
# agent.py uses this to call the right function when the LLM picks a tool.
AVAILABLE_TOOLS = {
    "add_task": add_task,
    "list_tasks": list_tasks,
    "complete_task": complete_task,
    "update_priority": update_priority,
    "delete_task": delete_task,
}

# Schemas describing each tool to the LLM, in the standard
# OpenAI-style "function calling" format that Ollama also understands.
TOOLS_SCHEMA = [
    {
        "type": "function",
        "function": {
            "name": "add_task",
            "description": "Add a new task to the user's task list. Use this once per individual task "
                            "when breaking a goal down into steps.",
            "parameters": {
                "type": "object",
                "properties": {
                    "title": {"type": "string", "description": "Short, clear description of the task"},
                    "priority": {"type": "string", "enum": ["low", "medium", "high"],
                                 "description": "How important/urgent the task is"},
                    "due_date": {"type": "string",
                                 "description": "Optional due date in YYYY-MM-DD format"},
                },
                "required": ["title"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_tasks",
            "description": "List the user's tasks, optionally filtered by status.",
            "parameters": {
                "type": "object",
                "properties": {
                    "status_filter": {"type": "string", "enum": ["all", "pending", "completed"],
                                       "description": "Which tasks to return"},
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "complete_task",
            "description": "Mark a task as completed, given its id.",
            "parameters": {
                "type": "object",
                "properties": {
                    "task_id": {"type": "string", "description": "The id of the task to complete"},
                },
                "required": ["task_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "update_priority",
            "description": "Change the priority of an existing task.",
            "parameters": {
                "type": "object",
                "properties": {
                    "task_id": {"type": "string", "description": "The id of the task to update"},
                    "priority": {"type": "string", "enum": ["low", "medium", "high"]},
                },
                "required": ["task_id", "priority"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "delete_task",
            "description": "Permanently remove a task, given its id.",
            "parameters": {
                "type": "object",
                "properties": {
                    "task_id": {"type": "string", "description": "The id of the task to delete"},
                },
                "required": ["task_id"],
            },
        },
    },
]
