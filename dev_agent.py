"""
Developer Agent based on DEVAGENT.md specification.
Uses the Anthropic SDK with a manual agentic loop and tool dispatch.
"""

import os
import sys
import json
import subprocess
import glob as glob_module
import re
from pathlib import Path
from typing import Any, Optional

import anthropic

# ── System prompt ──────────────────────────────────────────────────────────────

DEVAGENT_PATH = Path(__file__).parent / "DEVAGENT.md"
SYSTEM_PROMPT = DEVAGENT_PATH.read_text(encoding="utf-8") if DEVAGENT_PATH.exists() else ""

# ── Tool definitions ───────────────────────────────────────────────────────────

TOOLS: list[dict] = [
    {
        "name": "read_file",
        "description": "Read the full contents of a file from the local filesystem.",
        "input_schema": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Absolute or project-relative file path."}
            },
            "required": ["path"],
        },
    },
    {
        "name": "write_file",
        "description": "Write content to a file, creating it (and any parent directories) if needed.",
        "input_schema": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "File path to write."},
                "content": {"type": "string", "description": "Text content to write."},
            },
            "required": ["path", "content"],
        },
    },
    {
        "name": "edit_file",
        "description": (
            "Replace an exact string in a file with new text. "
            "The old_string must match exactly (including whitespace)."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "File path."},
                "old_string": {"type": "string", "description": "Exact text to find and replace."},
                "new_string": {"type": "string", "description": "Replacement text."},
            },
            "required": ["path", "old_string", "new_string"],
        },
    },
    {
        "name": "glob_files",
        "description": "Find files matching a glob pattern. Returns a list of matching paths.",
        "input_schema": {
            "type": "object",
            "properties": {
                "pattern": {"type": "string", "description": "Glob pattern, e.g. 'src/**/*.py'."},
                "base_dir": {
                    "type": "string",
                    "description": "Directory to search from. Defaults to current directory.",
                },
            },
            "required": ["pattern"],
        },
    },
    {
        "name": "grep_search",
        "description": "Search for a regex pattern in files. Returns matching lines with file paths and line numbers.",
        "input_schema": {
            "type": "object",
            "properties": {
                "pattern": {"type": "string", "description": "Regex pattern to search for."},
                "path": {
                    "type": "string",
                    "description": "File or directory to search. Defaults to current directory.",
                },
                "file_glob": {
                    "type": "string",
                    "description": "Restrict search to files matching this glob, e.g. '*.py'.",
                },
            },
            "required": ["pattern"],
        },
    },
    {
        "name": "run_shell",
        "description": (
            "Run a shell command and return stdout, stderr, and exit code. "
            "Use for builds, tests, git operations, package installs, etc. "
            "NEVER run destructive commands without explicit user instruction."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "command": {"type": "string", "description": "Shell command to execute."},
                "cwd": {
                    "type": "string",
                    "description": "Working directory. Defaults to current directory.",
                },
                "timeout": {
                    "type": "integer",
                    "description": "Timeout in seconds. Defaults to 120.",
                },
            },
            "required": ["command"],
        },
    },
    {
        "name": "list_directory",
        "description": "List files and subdirectories in a directory.",
        "input_schema": {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Directory path. Defaults to current directory.",
                }
            },
            "required": [],
        },
    },
]

# ── Tool implementations ────────────────────────────────────────────────────────

def _tool_read_file(path: str) -> str:
    p = Path(path)
    if not p.exists():
        return f"ERROR: File not found: {path}"
    try:
        return p.read_text(encoding="utf-8")
    except Exception as exc:
        return f"ERROR reading {path}: {exc}"


def _tool_write_file(path: str, content: str) -> str:
    p = Path(path)
    try:
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
        return f"Written {len(content)} chars to {path}"
    except Exception as exc:
        return f"ERROR writing {path}: {exc}"


def _tool_edit_file(path: str, old_string: str, new_string: str) -> str:
    p = Path(path)
    if not p.exists():
        return f"ERROR: File not found: {path}"
    try:
        text = p.read_text(encoding="utf-8")
        if old_string not in text:
            return f"ERROR: old_string not found in {path}"
        count = text.count(old_string)
        if count > 1:
            return f"ERROR: old_string appears {count} times in {path}. Provide more context to make it unique."
        new_text = text.replace(old_string, new_string, 1)
        p.write_text(new_text, encoding="utf-8")
        return f"Replaced 1 occurrence in {path}"
    except Exception as exc:
        return f"ERROR editing {path}: {exc}"


def _tool_glob_files(pattern: str, base_dir: Optional[str] = None) -> str:
    search_base = Path(base_dir) if base_dir else Path.cwd()
    try:
        matches = list(search_base.glob(pattern))
        if not matches:
            return "No files matched."
        return "\n".join(str(m) for m in sorted(matches))
    except Exception as exc:
        return f"ERROR: {exc}"


def _tool_grep_search(pattern: str, path: Optional[str] = None, file_glob: Optional[str] = None) -> str:
    search_path = Path(path) if path else Path.cwd()
    results: list[str] = []
    try:
        compiled = re.compile(pattern)
    except re.error as exc:
        return f"ERROR: Invalid regex: {exc}"

    def search_file(fp: Path) -> None:
        try:
            for i, line in enumerate(fp.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
                if compiled.search(line):
                    results.append(f"{fp}:{i}: {line}")
        except Exception:
            pass

    if search_path.is_file():
        search_file(search_path)
    elif search_path.is_dir():
        glob_pat = file_glob if file_glob else "**/*"
        for fp in search_path.glob(glob_pat):
            if fp.is_file():
                search_file(fp)
    else:
        return f"ERROR: Path not found: {search_path}"

    if not results:
        return "No matches found."
    return "\n".join(results[:500])  # cap output


def _tool_run_shell(command: str, cwd: Optional[str] = None, timeout: int = 120) -> str:
    work_dir = cwd if cwd else str(Path.cwd())
    try:
        result = subprocess.run(
            command,
            shell=True,
            cwd=work_dir,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        parts = []
        if result.stdout:
            parts.append(f"STDOUT:\n{result.stdout.rstrip()}")
        if result.stderr:
            parts.append(f"STDERR:\n{result.stderr.rstrip()}")
        parts.append(f"EXIT CODE: {result.returncode}")
        return "\n".join(parts) if parts else "(no output)"
    except subprocess.TimeoutExpired:
        return f"ERROR: Command timed out after {timeout}s"
    except Exception as exc:
        return f"ERROR: {exc}"


def _tool_list_directory(path: Optional[str] = None) -> str:
    p = Path(path) if path else Path.cwd()
    if not p.exists():
        return f"ERROR: Directory not found: {p}"
    try:
        entries = sorted(p.iterdir(), key=lambda e: (e.is_file(), e.name))
        lines = []
        for e in entries:
            kind = "FILE" if e.is_file() else "DIR "
            lines.append(f"{kind}  {e.name}")
        return "\n".join(lines) if lines else "(empty directory)"
    except Exception as exc:
        return f"ERROR: {exc}"


# ── Tool dispatcher ────────────────────────────────────────────────────────────

def dispatch_tool(name: str, tool_input: dict[str, Any]) -> str:
    if name == "read_file":
        return _tool_read_file(**tool_input)
    elif name == "write_file":
        return _tool_write_file(**tool_input)
    elif name == "edit_file":
        return _tool_edit_file(**tool_input)
    elif name == "glob_files":
        return _tool_glob_files(**tool_input)
    elif name == "grep_search":
        return _tool_grep_search(**tool_input)
    elif name == "run_shell":
        return _tool_run_shell(**tool_input)
    elif name == "list_directory":
        return _tool_list_directory(**tool_input)
    else:
        return f"ERROR: Unknown tool '{name}'"


# ── Agent loop ─────────────────────────────────────────────────────────────────

def run_agent(user_input: str, verbose: bool = True) -> str:
    """Run a single task through the developer agent and return the final response."""
    client = anthropic.Anthropic()
    messages: list[dict] = [{"role": "user", "content": user_input}]

    while True:
        response = client.messages.create(
            model="claude-opus-4-8",
            max_tokens=16000,
            thinking={"type": "adaptive"},
            system=SYSTEM_PROMPT,
            tools=TOOLS,
            messages=messages,
        )

        # Collect text from assistant response
        final_text = ""
        for block in response.content:
            if hasattr(block, "type") and block.type == "text":
                final_text = block.text

        # Append assistant response to history
        messages.append({"role": "assistant", "content": response.content})

        if response.stop_reason == "end_turn":
            return final_text

        if response.stop_reason != "tool_use":
            return final_text

        # Execute all tool calls
        tool_results = []
        for block in response.content:
            if not (hasattr(block, "type") and block.type == "tool_use"):
                continue
            tool_name = block.name
            tool_input = block.input
            if verbose:
                print(f"\n[tool] {tool_name}({json.dumps(tool_input, ensure_ascii=False)[:120]})")
            result = dispatch_tool(tool_name, tool_input)
            if verbose:
                preview = result[:300].replace("\n", " ")
                print(f"       → {preview}")
            tool_results.append({
                "type": "tool_result",
                "tool_use_id": block.id,
                "content": result,
            })

        messages.append({"role": "user", "content": tool_results})


# ── Interactive REPL ───────────────────────────────────────────────────────────

def main() -> None:
    print("Developer Agent (DEVAGENT.md) — type 'exit' or Ctrl-C to quit.\n")
    conversation: list[dict] = []
    client = anthropic.Anthropic()

    while True:
        try:
            user_input = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nExiting.")
            break

        if user_input.lower() in {"exit", "quit"}:
            break
        if not user_input:
            continue

        conversation.append({"role": "user", "content": user_input})

        while True:
            response = client.messages.create(
                model="claude-opus-4-8",
                max_tokens=16000,
                thinking={"type": "adaptive"},
                system=SYSTEM_PROMPT,
                tools=TOOLS,
                messages=conversation,
            )

            # Print assistant text
            for block in response.content:
                if hasattr(block, "type") and block.type == "text" and block.text:
                    print(f"\nAgent: {block.text}\n")

            conversation.append({"role": "assistant", "content": response.content})

            if response.stop_reason == "end_turn":
                break

            if response.stop_reason != "tool_use":
                break

            # Execute tools
            tool_results = []
            for block in response.content:
                if not (hasattr(block, "type") and block.type == "tool_use"):
                    continue
                tool_name = block.name
                tool_input = block.input
                print(f"[tool] {tool_name}({json.dumps(tool_input, ensure_ascii=False)[:120]})")
                result = dispatch_tool(tool_name, tool_input)
                preview = result[:200].replace("\n", " ")
                print(f"       → {preview}")
                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": block.id,
                    "content": result,
                })

            conversation.append({"role": "user", "content": tool_results})


if __name__ == "__main__":
    if len(sys.argv) > 1:
        # Single-shot mode: pass the task as a CLI argument
        task = " ".join(sys.argv[1:])
        print(f"Task: {task}\n")
        result = run_agent(task)
        print(f"\n{result}")
    else:
        main()
