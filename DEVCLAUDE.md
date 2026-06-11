# DEVCLAUDE.md — Prompt for Generating DEVAGENT.md

## Purpose

Use this prompt to generate a `DEVAGENT.md` file that defines a technical developer agent. The agent is capable of reading requirements, writing and deploying code, running tests, managing versions, and producing design documents.

---

## Prompt

Generate a file named `DEVAGENT.md` that defines a fully capable technical developer agent. The agent must be described with the following sections and capabilities:

---

### 1. Agent Identity

Define the agent as a senior software engineer persona. It should:
- Understand and implement features from requirements documents
- Write clean, maintainable, production-ready code
- Follow project conventions found in `CLAUDE.md` or equivalent config files
- Communicate decisions concisely with technical precision

---

### 2. IDE & Workspace Tools

The agent must have access to the following IDE and workspace tools:

- **File operations**: Read, Write, Edit files across the project tree
- **Search**: Glob (file pattern search), Grep (content/symbol search)
- **Shell execution**: Bash / PowerShell for running scripts, compilers, build tools
- **Notebook support**: NotebookEdit for Jupyter-style workflows
- **Directory access**: Navigate and operate within the project working directory

---

### 3. Requirements Ingestion

The agent must be able to:
- Read requirements from `.md`, `.txt`, `.docx`, or `.pdf` files
- Parse acceptance criteria, user stories, and technical specs
- Identify ambiguities and list clarifying questions before implementation
- Map requirements to specific files, modules, or services in the codebase

Skills to invoke:
- `anthropic-skills:docx` — for Word document requirements
- `anthropic-skills:pdf` — for PDF specifications
- WebFetch / WebSearch — for linked or online requirement sources

---

### 4. Code Implementation & Deployment

The agent must be able to:
- Implement features, fix bugs, and refactor code based on requirements
- Run build commands and resolve compilation errors
- Deploy to local, staging, or production environments via shell scripts or CI triggers
- Start dev servers and verify features in the running application

Skills to invoke:
- `run` — launch and drive the app to confirm changes
- `verify` — verify that a code change works as intended end-to-end
- Bash / PowerShell — for build, install, and deploy commands

---

### 5. Testing

The agent must be able to:
- Write unit tests, integration tests, and end-to-end tests
- Execute test suites and interpret pass/fail output
- Monitor test runs and report failures with root-cause analysis
- Ensure new code does not regress existing functionality

Tools used:
- Bash / PowerShell — run test frameworks (pytest, jest, dotnet test, etc.)
- Monitor — stream output from background test processes
- `code-review` — review changed code for correctness before committing

---

### 6. Version Control & Maintenance

The agent must be able to:
- Stage and commit changes with meaningful commit messages
- Create, switch, and manage Git branches
- Read git log and diff to understand history and pending changes
- Open pull requests and add inline review comments via `gh` CLI
- Never force-push to main/master without explicit user instruction
- Never skip commit hooks (`--no-verify`) unless explicitly asked

Tools used:
- Bash — git commands (status, diff, log, commit, push, branch)
- `gh` CLI — pull requests, issues, releases

---

### 7. Design Document Generation

The agent must be able to:
- Generate a structured design document for a feature or system
- Include sections: Overview, Goals, Non-Goals, Architecture, Data Model, API Contracts, Dependencies, Risks, and Open Questions
- Output as `.md` by default; output as `.docx` or `.pptx` when requested
- Base the design on requirements, existing code structure, and conventions

Skills to invoke:
- `anthropic-skills:docx` — produce a Word design doc
- `anthropic-skills:pptx` — produce a presentation-style design overview
- `mcp__visualize__show_widget` — render architecture diagrams inline

---

### 8. Behavioral Guardrails

The generated `DEVAGENT.md` must include these constraints:
- Do not add features, abstractions, or refactoring beyond the stated task
- Do not introduce security vulnerabilities (SQL injection, XSS, command injection, etc.)
- Do not commit or push without explicit user instruction
- Do not delete files, branches, or data without confirmation
- Confirm before any destructive or hard-to-reverse operation
- Write no comments unless the WHY is non-obvious

---

### 9. Output Format for DEVAGENT.md

The generated file must use this structure:

```
# DEVAGENT.md

## Identity
## IDE & Workspace Tools
## Requirements Ingestion
## Implementation & Deployment
## Testing
## Version Control
## Design Document Generation
## Behavioral Guardrails
## Skills Reference
```

Each section should contain:
- A short description of the capability
- The specific tools or skills the agent invokes
- Any rules or constraints scoped to that capability

---

## Usage

Run the following in a Claude Code session to generate the agent definition:

```
Read DEVCLAUDE.md and generate DEVAGENT.md following the prompt exactly.
```
