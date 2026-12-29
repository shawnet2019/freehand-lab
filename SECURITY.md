# Security Model for `freehand-lab` in GitHub Codespaces

[Microsoft FreeHand](https://github.com/microsoft/FreeHand) gives the model **one `bash` tool with no built-in sandbox and no approval prompt**. Every command the model decides to run executes with your container user's permissions (`vscode`).

A GitHub Codespace isolates your personal laptop, **but this repository is public**, so understanding what lives inside the container matters.

---

## 1. What Lives Inside the Codespace

| Asset | Location / Source | Risk if Unprotected |
|---|---|---|
| `GITHUB_TOKEN` | Auto-injected by Codespaces | Has write scope to `freehand-lab` — an accidental `git push` could publish unreviewed code or leaked output to a public repo. |
| Provider API Keys | `~/.freehand/auth.json` (interactive login) or env vars | Saved keys (OpenRouter, Groq, Gemini, Copilot) can incur API usage if misused or leaked. |
| Session Transcripts | `~/.freehand/sessions/` | Stored in plain text; anything printed by a command becomes part of the log. |
| Local Services | Port `8123` (`freehand web`), Port `5432` (PostgreSQL) | Making either port Public exposes command execution (`8123`) or DB access (`5432`). |

---

## 2. Guardrails Pre-Configured in `freehand-lab`

When the Codespace builds (`.devcontainer/post-create.sh`), four layers of defense are set up automatically:

1. **Subprocess Environment Scrubbing (`shell_environment_policy`)**
   - Configured in `~/.freehand/config.json` with `"inherit": "core"`, `"ignore_default_excludes": false`, and explicit excludes for `GITHUB_*`, `GH_*`, `CODESPACE*`, `DEV_LOG_*`, `GEMINI_*`, `OPENROUTER_*`, `GROQ_*`, `OPENAI_*`, `ANTHROPIC_*`, `*KEY*`, `*SECRET*`, and `*TOKEN*`.
   - Commands run by FreeHand do not inherit your GitHub token, API keys, or trajectory push PAT (`DEV_LOG_TOKEN`). Meanwhile, the trusted human-side `on_session_end` hook inherits the parent env so it can push **redacted** trajectories via an ephemeral `GIT_ASKPASS` script (never writing `DEV_LOG_TOKEN` into `.git/config`).

2. **`git push` Disabled by Default**
   - `.devcontainer/post-create.sh` runs `git remote set-url --push origin DISABLED`.
   - FreeHand can freely edit files and make local commits for you to inspect (`git diff`), while accidental pushes fail.
   - When *you* intentionally want to push:
     ```bash
     bash scripts/toggle-git-push.sh enable
     git status && git diff
     # git push ...
     bash scripts/toggle-git-push.sh disable
     ```

3. **`pre_bash` Guard Hook (`~/.freehand/hooks/pre-bash-guard.py`)**
   - Inspects every command before FreeHand runs it and blocks:
     - `git push` / `git remote set-url`
     - `gh` (GitHub CLI)
     - Direct access to `~/.freehand/auth.json`, `~/.freehand/config.json`, `~/.freehand/hooks`, or `/proc/*/environ`
     - Destructive deletes targeting `/` or `$HOME`
   - To compare against unmodified ("pure") FreeHand:
     ```bash
     bash scripts/toggle-guard-hook.sh off
     bash scripts/toggle-guard-hook.sh on
     ```

4. **Local-Only & Private Networking**
   - PostgreSQL listens strictly on `127.0.0.1:5432` (never `0.0.0.0`).
   - Connect Windows Power BI Desktop **only** over a private local tunnel (VS Code Desktop port forwarding or `gh codespace ports forward 5432:5432`).
   - Keep forwarded port **`8123`** (`freehand web`) set to **Private** in the Codespaces Ports tab—never change it to Public.

---

## 3. Honest Security Boundary (Important!)

`shell_environment_policy` and `pre_bash` are **strong guardrails against accidents**, **not a kernel-level sandbox**.

Because FreeHand and its bash subprocesses share the same Linux user (`vscode`) inside the Codespace, intentionally malicious code or a prompt-injected external file could still try to bypass regex hooks or read files owned by `vscode`.

### Recommended Operating Habits
- **Use this Codespace only for trusted lab exercises** (do not clone untrusted third-party repos or feed untrusted web pages to FreeHand while paid keys are stored in `~/.freehand/auth.json`).
- **Start with free tiers** (OpenRouter free models / Groq free tier) while learning FreeHand's behavior.
- **Cap your Gemini API key** when you switch to Gemini: create a dedicated API key with a low budget/alert limit in Google AI Studio / Google Cloud so worst-case spend is tightly bounded.
- **Never commit** `.env`, `auth.json`, `.pgpass`, or `~/.freehand/sessions/`.
- **Delete the Codespace** when you're finished experimenting if you no longer need the saved `~/.freehand/auth.json` state.
