"""
storage.py
----------
Tiny helper module that reads and writes tasks.json.
This is the agent's "long-term memory" for tasks - a plain JSON file
on disk, so tasks survive between runs of the program.
"""

import json
import os

# tasks.json will live in the same folder as this script
TASKS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tasks.json")


def load_tasks():
    """Read all tasks from tasks.json. Returns an empty list if the file doesn't exist yet."""
    if not os.path.exists(TASKS_FILE):
        return []
    with open(TASKS_FILE, "r") as f:
        try:
            return json.load(f)
        except json.JSONDecodeError:
            return []


def save_tasks(tasks):
    """Write the full task list back to tasks.json, pretty-printed."""
    with open(TASKS_FILE, "w") as f:
        json.dump(tasks, f, indent=2)
