# Feature: Task Manager CLI

## Overview
Build a command-line task manager that allows users to create, list, complete, and delete tasks. Tasks are persisted to a local JSON file.

## User Stories

1. **Add a task** — As a user, I can add a new task with a title and optional priority (low, medium, high). Default priority is medium.
2. **List tasks** — As a user, I can list all tasks, filtered optionally by status (pending/done) or priority.
3. **Complete a task** — As a user, I can mark a task as done by its ID.
4. **Delete a task** — As a user, I can delete a task by its ID.
5. **Clear done tasks** — As a user, I can remove all completed tasks at once.

## Acceptance Criteria

- Tasks are stored in `tasks.json` in the current working directory.
- Each task has: `id` (int, auto-increment), `title` (str), `priority` (low/medium/high), `status` (pending/done), `created_at` (ISO timestamp).
- CLI entry point: `python tasks.py <command> [args]`
- Commands:
  - `add "<title>" [--priority low|medium|high]`
  - `list [--status pending|done] [--priority low|medium|high]`
  - `done <id>`
  - `delete <id>`
  - `clear-done`
- On `list`, output a formatted table with columns: ID, Title, Priority, Status, Created.
- If `tasks.json` does not exist, it is created automatically on first use.
- Exit code 0 on success, 1 on error (e.g., task ID not found).

## Technical Constraints

- Python 3.9+, standard library only (no third-party packages).
- Single file: `tasks.py`
- No frameworks (no Click, no Typer).

## Out of Scope

- Due dates, tags, or sub-tasks.
- Remote sync or multi-user support.
- Interactive TUI.
