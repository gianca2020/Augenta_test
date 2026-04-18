#!/usr/bin/env bash
# =============================================================================
# MCP Setup: Give the Technical Sparring Partner Agent eyes on your codebase
# =============================================================================
#
# The Model Context Protocol (MCP) lets Claude read your local filesystem
# through a structured server instead of requiring manual copy-paste.
#
# HOW IT WORKS:
#   1. You run an MCP server process (a small Node.js or Python process).
#   2. Claude Code connects to it via stdio or SSE transport.
#   3. The agent calls tools like `read_file`, `list_directory`, `search_files`
#      on the server, which responds with your actual file contents.
#   4. The server enforces an allowlist of directories — Claude can only see
#      what you explicitly expose. No root access, no surprises.
#
# ARCHITECTURE DIAGRAM:
#
#   [Your Codebase on Disk]
#          ↓
#   [MCP Filesystem Server] ← enforces directory allowlist
#          ↓  (stdio transport)
#   [Claude Code Agent]
#          ↓
#   [CLAUDE.md Cognition + interrogator sub-agent]
#
# =============================================================================

set -euo pipefail

# --- Step 1: Install the official MCP filesystem server (pinned version) ---
# Pin the version so a breaking upstream release can't silently corrupt the agent.
# To upgrade: check https://github.com/modelcontextprotocol/servers/releases, update
# the version below, verify the changelog, then re-run this script.
MCP_FS_VERSION="0.6.2"
echo "Installing MCP filesystem server@${MCP_FS_VERSION}..."
npm install -g "@modelcontextprotocol/server-filesystem@${MCP_FS_VERSION}"

# --- Step 2: Register it in Claude Code's MCP config ---
# This adds the server to .claude/settings.json so Claude Code discovers it
# automatically. Replace TARGET_DIR with the repo you want audited.

TARGET_DIR="${1:?Usage: $0 <absolute-path-to-repo>}"
if [[ ! -d "$TARGET_DIR" ]]; then
  echo "ERROR: '$TARGET_DIR' is not a directory." >&2
  exit 1
fi

echo "Registering MCP server for directory: $TARGET_DIR"

claude mcp add filesystem-audit \
  --transport stdio \
  -- npx @modelcontextprotocol/server-filesystem "$TARGET_DIR"

# --- Step 3: Verify the server is registered ---
echo ""
echo "Registered MCP servers:"
claude mcp list

# =============================================================================
# WHAT THIS UNLOCKS FOR THE AGENT:
#
# Tool: read_file
#   The agent can call this to read any file under TARGET_DIR.
#   Used by CLAUDE.md cognition in Step 1 (Ingest & Map).
#
# Tool: list_directory
#   The agent scans the repo structure to build its dependency graph
#   before reading individual files.
#
# Tool: search_files
#   The agent can grep for patterns across the codebase.
#   Example: find all places where auth is checked, or where raw SQL is built.
#
# SECURITY NOTE:
#   The server only exposes TARGET_DIR. It will refuse path traversal attempts.
#   Run it as your own user, not as root. If you're auditing sensitive repos,
#   consider running the server in a read-only bind mount or Docker container.
#
# =============================================================================
# ADVANCED: MULTI-REPO AUDIT
#
# To expose multiple repos simultaneously (e.g., frontend + backend + infra),
# pass multiple directories to the server:
#
#   claude mcp add filesystem-audit \
#     --transport stdio \
#     -- npx @modelcontextprotocol/server-filesystem \
#        /path/to/frontend \
#        /path/to/backend \
#        /path/to/infra
#
# The agent will see all three as separate roots and can trace dependencies
# across service boundaries — ideal for microservice architecture audits.
#
# =============================================================================
# USAGE AFTER SETUP:
#
#   # Start a full audit:
#   claude "Read my project structure and run the Technical Sparring Partner audit."
#
#   # Trigger the interrogator sub-agent:
#   claude "Run the interrogator on the 3 riskiest files you found."
#
#   # Targeted deep-dive:
#   claude "Audit only the auth and data-access layers. Classify every pattern."
#
# =============================================================================

echo ""
echo "Setup complete. Run: claude \"Audit my codebase and prepare my interrogation.\""
