# Technical Sparring Partner

A Claude Code agent that audits your actual source code and prepares you for a brutal technical interview. Not a resume screener. The opposite.

It finds the weakest parts of your codebase, classifies every pattern as Junior/Senior/Staff, and runs a live interrogation with scored answers and a drill list at the end.

---

## How It Works

Two agents collaborate:

1. **Core Agent** (`CLAUDE.md`) — reads your codebase, maps data flow, classifies every pattern, writes a structured audit handoff
2. **Interrogator** (`.claude/agents/interrogator.md`) — reads the handoff, verifies every claim against source files, then runs a layered interview and scores your answers

Each session writes JSON results to `sessions/`. The next session reads prior sessions and surfaces your recurring blind spots.

The core audit flow now also uses a local Python MCP server that exposes an `analyze_complexity` tool. The audit agent calls it before any interview grilling so it can ground its critique in actual loop depth, magic numbers, and function length.

---

## Setup

**Requirements:** Node.js, Claude Code CLI (`npm install -g @anthropic-ai/claude-code`)

```bash
# Clone this repo
git clone https://github.com/yourusername/technical-sparring-partner
cd technical-sparring-partner

# Connect the agent to the codebase you want audited
bash mcp-setup.sh /absolute/path/to/your/project
```

The setup script installs the MCP filesystem server and registers it with Claude Code. The agent can only read the directory you point it at — nothing else.

### Complexity MCP Server

If you want Claude to use the complexity scanner, run the local Python server in this repo and add it to your Claude Desktop or Claude Code config.

**Local run command:**

```bash
python mcp_server.py
```

**Claude config entry:**

```json
{
	"mcpServers": {
		"complexity-analyzer": {
			"command": "C:/Projects/Augenta/.venv/Scripts/python.exe",
			"args": ["C:/Projects/Augenta/mcp_server.py"]
		}
	}
}
```

The tool accepts a local file path and returns JSON with counts for deeply nested loops, magic numbers, and functions longer than 50 lines.

---

## Running a Session

```bash
# Step 1 — Start the audit
# Run this from inside the technical-sparring-partner directory
claude "I'm preparing for a senior-ic interview. Audit my codebase."

# Step 2 — Start the live interrogation after the audit finishes
claude "Run the interrogator."

# Step 3 — Answer every question out loud. Don't look at the code.

# Step 4 — Review your drill list after the session
cat sessions/*-results.json
```

Repeat from Step 1 for each session. The agent remembers what it found before.

**Interview levels:** `senior-ic` · `staff` · `principal` · `startup-senior`

**Timed mode** (enforces 4 minutes per target — use this when you're ready):
```bash
claude "Run the interrogator in timed mode."
```

---

## What the Agent Produces

**During the audit:**
- Pattern classification for every significant code block (JUNIOR / INTERMEDIATE / SENIOR / STAFF)
- Separation of correctness issues from style issues — never conflated
- A verdict: the single most dangerous thing about the codebase in production

**During the interrogation:**
- 3 verified targets (claims checked against source before any question is asked)
- 3 layered questions per target: Surface → Stress → Design
- A score after every answer: `WEAK / ACCEPTABLE / STRONG` with explicit gap analysis
- A synthesis question that ties the targets together

**After the session:**
- `sessions/<id>-handoff.json` — structured audit results
- `sessions/<id>-results.json` — every score and gap from the interrogation
- A plain-text drill list: the concepts you fumbled, why they matter, and a question to answer before next time

---

## File Structure

```
.
├── CLAUDE.md                        # Core agent cognition
├── mcp_server.py                    # Python MCP server with analyze_complexity
├── .claude/
│   ├── agents/
│   │   └── interrogator.md          # Interrogator sub-agent
│   └── handoff-schema.json          # Typed contract between agents
├── sessions/                        # Audit history (auto-generated)
├── mcp-setup.sh                     # MCP filesystem server setup
└── IMPROVEMENTS.md                  # Changelog and design decisions
```
