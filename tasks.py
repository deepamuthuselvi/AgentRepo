"""Task Manager CLI — persists tasks to tasks.json in the current directory."""

import sys
import json
import argparse
from datetime import datetime, timezone
from pathlib import Path

TASKS_FILE = Path("tasks.json")


def _load() -> list:
    if not TASKS_FILE.exists():
        return []
    return json.loads(TASKS_FILE.read_text(encoding="utf-8"))


def _save(tasks: list) -> None:
    TASKS_FILE.write_text(json.dumps(tasks, indent=2, ensure_ascii=False), encoding="utf-8")


def _next_id(tasks: list) -> int:
    return max((t["id"] for t in tasks), default=0) + 1


def _find(tasks: list, task_id: int):
    for t in tasks:
        if t["id"] == task_id:
            return t
    return None


PRIORITY_ORDER = {"high": 0, "medium": 1, "low": 2}


def cmd_add(args) -> int:
    tasks = _load()
    task = {
        "id": _next_id(tasks),
        "title": args.title,
        "priority": args.priority,
        "status": "pending",
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    tasks.append(task)
    _save(tasks)
    print(f"Added task #{task['id']}: {task['title']} [{task['priority']}]")
    return 0


def cmd_list(args) -> int:
    tasks = _load()
    if args.status:
        tasks = [t for t in tasks if t["status"] == args.status]
    if args.priority:
        tasks = [t for t in tasks if t["priority"] == args.priority]
    tasks = sorted(tasks, key=lambda t: (PRIORITY_ORDER.get(t["priority"], 9), t["id"]))

    if not tasks:
        print("No tasks found.")
        return 0

    col_w = [4, 40, 8, 7, 26]
    header = f"{'ID':<{col_w[0]}}  {'Title':<{col_w[1]}}  {'Priority':<{col_w[2]}}  {'Status':<{col_w[3]}}  {'Created':<{col_w[4]}}"
    sep = "  ".join("-" * w for w in col_w)
    print(header)
    print(sep)
    for t in tasks:
        created = t["created_at"][:19].replace("T", " ")
        title = t["title"][:col_w[1]]
        print(
            f"{t['id']:<{col_w[0]}}  {title:<{col_w[1]}}  {t['priority']:<{col_w[2]}}  {t['status']:<{col_w[3]}}  {created:<{col_w[4]}}"
        )
    return 0


def cmd_done(args) -> int:
    tasks = _load()
    task = _find(tasks, args.id)
    if task is None:
        print(f"Error: task #{args.id} not found.", file=sys.stderr)
        return 1
    if task["status"] == "done":
        print(f"Task #{args.id} is already done.")
        return 0
    task["status"] = "done"
    _save(tasks)
    print(f"Marked task #{args.id} as done.")
    return 0


def cmd_delete(args) -> int:
    tasks = _load()
    task = _find(tasks, args.id)
    if task is None:
        print(f"Error: task #{args.id} not found.", file=sys.stderr)
        return 1
    tasks.remove(task)
    _save(tasks)
    print(f"Deleted task #{args.id}.")
    return 0


def cmd_clear_done(args) -> int:
    tasks = _load()
    before = len(tasks)
    tasks = [t for t in tasks if t["status"] != "done"]
    _save(tasks)
    removed = before - len(tasks)
    print(f"Removed {removed} completed task(s).")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="tasks.py", description="Simple CLI task manager")
    sub = parser.add_subparsers(dest="command")

    p_add = sub.add_parser("add", help="Add a new task")
    p_add.add_argument("title", help="Task title")
    p_add.add_argument("--priority", choices=["low", "medium", "high"], default="medium")

    p_list = sub.add_parser("list", help="List tasks")
    p_list.add_argument("--status", choices=["pending", "done"])
    p_list.add_argument("--priority", choices=["low", "medium", "high"])

    p_done = sub.add_parser("done", help="Mark a task as done")
    p_done.add_argument("id", type=int)

    p_del = sub.add_parser("delete", help="Delete a task")
    p_del.add_argument("id", type=int)

    sub.add_parser("clear-done", help="Remove all completed tasks")

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    dispatch = {
        "add": cmd_add,
        "list": cmd_list,
        "done": cmd_done,
        "delete": cmd_delete,
        "clear-done": cmd_clear_done,
    }

    if args.command not in dispatch:
        parser.print_help()
        return 1

    return dispatch[args.command](args)


if __name__ == "__main__":
    sys.exit(main())
