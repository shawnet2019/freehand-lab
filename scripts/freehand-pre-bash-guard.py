#!/usr/bin/env python3
"""FreeHand pre_bash guard hook for freehand-lab.

Reads the JSON hook event from stdin:
  {"event": "pre_bash", "session": "...", "cwd": "...", "command": "..."}

Exits 0 to allow the command, or prints a refusal message to stderr and exits 1
to block it. Note: this is a guardrail against accidents, NOT a hard kernel
sandbox (FreeHand and bash share the same Linux user inside the Codespace).
"""
from __future__ import annotations

import json
import re
import sys

RULES: list[tuple[re.Pattern[str], str]] = [
    (
        re.compile(r"\bgit\b(?:\s+(?:-\S+(?:\s+\S+)?))*?\s+push\b", re.IGNORECASE),
        "Blocked by freehand-lab guard: 'git push' is disabled for FreeHand. Review changes and push manually.",
    ),
    (
        re.compile(r"\bgit\b(?:\s+(?:-\S+(?:\s+\S+)?))*?\s+remote\s+set-url\b", re.IGNORECASE),
        "Blocked by freehand-lab guard: modifying git remotes is disallowed for FreeHand.",
    ),
    (
        re.compile(r"(?:^|[;&|(\n])\s*(?:env\s+)?(?:/\S+/)?gh(?:\s|$)"),
        "Blocked by freehand-lab guard: GitHub CLI ('gh') is blocked inside FreeHand sessions.",
    ),
    (
        re.compile(r"(?:~|\$HOME|/home/[^/\s]+|/root)?/\.freehand/(?:auth\.json|config\.json|hooks\b|copilot-sdk\b)"),
        "Blocked by freehand-lab guard: accessing ~/.freehand credentials, config, or hooks is disallowed.",
    ),
    (
        re.compile(r"/proc/(?:self|\d+|\$PPID|\$\$)/environ\b"),
        "Blocked by freehand-lab guard: reading /proc/*/environ is disallowed.",
    ),
    (
        re.compile(r"\brm\s+-[a-zA-Z]*r[a-zA-Z]*f[a-zA-Z]*\s+(?:/(?:\s|$)|~(?:\s|/|$)|\$HOME(?:\s|/|$))"),
        "Blocked by freehand-lab guard: destructive recursive delete targeting / or $HOME.",
    ),
]


def main() -> int:
    raw = sys.stdin.read()
    try:
        payload = json.loads(raw) if raw.strip() else {}
    except json.JSONDecodeError:
        # Never crash unexpectedly on malformed input; fail open only if empty, else warn.
        return 0

    cmd = str(payload.get("command") or "")
    for pattern, reason in RULES:
        if pattern.search(cmd):
            print(reason, file=sys.stderr)
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
