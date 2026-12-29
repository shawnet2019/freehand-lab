# freehand-lab

A ready-to-launch **GitHub Codespaces** sandbox for testing [Microsoft FreeHand](https://github.com/microsoft/FreeHand) — Microsoft Research's minimalist AI agent harness (*one bash tool, self-managed context, and a cost/time meter*) — with practical beginner challenges for **PostgreSQL (`psql`)**, **Windows Power BI Desktop**, and **`ffmpeg`**.

[![Open in GitHub Codespaces](https://github.com/codespaces/badge.svg)](https://codespaces.new/shawnet2019/freehand-lab)

---

## What's Pre-Installed in This Codespace

- **Microsoft FreeHand** (`freehand-ai[copilot]`) installed with Python 3.12 via `uv`
- **Both interfaces**: Terminal CLI (`freehand`) and Browser UI (`freehand web` on port `8123`)
- **Local PostgreSQL** (`127.0.0.1:5432`) pre-seeded with a 2025–2026 retail database (`freehand_lab`)
- **`ffmpeg` & `ffprobe`** with auto-generated synthetic test media
- **Codespaces security guardrails** (see [SECURITY.md](SECURITY.md))

---

## Quick Start

### 1. Launch the Codespace
Click **Code → Codespaces → Create codespace on main** (or click the badge above). Wait ~1–2 minutes for `.devcontainer/post-create.sh` to finish, then verify FreeHand is installed:

```bash
freehand doctor
```

### 2. Interactive Login (Try Free Tiers First, Then Gemini!)
FreeHand supports **multiple saved connections at once** — you can log in interactively and switch models anytime with `/model` (CLI) or the model picker (`freehand web`):

```bash
# Option A: Try free-tier models first (no paid API key required)
freehand login openrouter --default   # Pick a :free model via /model
freehand login groq --default         # Free-tier tokens available

# Option B: GitHub Copilot subscription (device-code OAuth)
freehand login copilot --default

# Option C: Google Gemini API (built-in preset: gemini-4-neon)
freehand login gemini --default
```

> **Tip:** FreeHand's paper notes that its minimalist 1-tool harness shines brightest on frontier models. A great experiment is running a challenge on a free OpenRouter/Groq model first, resetting the lab (`bash scripts/reset-lab.sh`), and re-running the exact same prompt with **`gemini-4-neon`** to compare speed, accuracy, and token cost!

To inspect saved credentials or available models:
```bash
freehand status
freehand models
```

### 3. Start FreeHand (CLI or Web UI)

**Terminal CLI:**
```bash
freehand
```

**Browser Web UI (port `8123`):**
```bash
bash scripts/start-web.sh
```
Open the forwarded port `8123` from Codespaces' **Ports** tab (keep it **Private**!). Both interfaces share the same sessions and history.

---

## Curated Challenges

| # | Folder | Topic | What You'll Practice |
|---|---|---|---|
| 1 | [`challenges/01-psql/`](challenges/01-psql/README.md) | **PostgreSQL Basics** | Explore schema with `psql`, find data-quality bugs, fix `broken_report.sql`, check `EXPLAIN ANALYZE` |
| 2 | [`challenges/02-powerbi/`](challenges/02-powerbi/README.md) | **Power BI Desktop ↔ Codespaces DB** | Tunnel `localhost:5432` to Windows Power BI Desktop, build `pbi.*` star-schema views with FreeHand, practice DAX |
| 3 | [`challenges/03-ffmpeg/`](challenges/03-ffmpeg/README.md) | **`ffmpeg` Basics** | `ffprobe` inspection, trim/scale, audio extraction & `-14 LUFS` loudness normalization, subtitle shift & burn, thumbnails & concat |

---

## Useful Helper Scripts

| Command | Purpose |
|---|---|
| `bash scripts/install-log-hook.sh` | Wire FreeHand's `on_session_end` auto-export/push hook into `~/.freehand/config.json` |
| `bash scripts/push-log.sh [--all\|--dry-run\|--status]` | Manually export, redact, and push session trajectories (or check status) |
| `bash scripts/start-web.sh` | Launch `freehand web --no-open --port 8123` (open via local tunnel on `127.0.0.1:8123`) |
| `bash scripts/reset-lab.sh` | Reset challenge files, re-seed Postgres, and regenerate media between runs |
| `bash scripts/toggle-guard-hook.sh [status\|on\|off]` | Toggle the `pre_bash` safety hook (turn `off` to test unmodified FreeHand) |
| `bash scripts/toggle-git-push.sh [status\|enable\|disable]` | Keep `git push` disabled by default; enable only when you intentionally push |

---

## Automatic Trajectory Logging (Private Study Repo)

When you exit a FreeHand session (`Ctrl-D`), FreeHand's `on_session_end` hook automatically exports a **redacted** study bundle into `YYYY-MM-DD/<session-slug>/` (`summary.md`, `replay.html`, and raw `trajectory/` JSON/JSONL) and pushes it to your private log repository—updating its `README.md` index table automatically.

### Setup (2 Codespaces Secrets)
In **GitHub → Settings → Codespaces → Secrets** (scoped only to `freehand-lab`), add:
1. **`DEV_LOG_REPO`** — your private repo in `owner/repo` format (e.g. `your-username/your-private-log-repo`)
2. **`DEV_LOG_TOKEN`** — a fine-grained GitHub PAT scoped **only** to that private repo with **Contents: Read and write**
3. *(Optional)* **`DEV_LOG_SUBDIR`** — subfolder inside your private repo (defaults to `freehand-log`)

If these secrets are not set, sessions are still exported & redacted locally under `~/.freehand/exported-logs/` without failing.

---

## Security Highlights

Because FreeHand runs `bash` commands with no built-in sandbox and no approval prompt, this public repo configures four guardrails automatically:
1. **`shell_environment_policy`** strips `GITHUB_*`, `GH_*`, `CODESPACE*`, `DEV_LOG_*`, and `*KEY*`/`*SECRET*`/`*TOKEN*` from FreeHand's bash subprocesses (while the trusted `on_session_end` hook can still push redacted logs).
2. **`git push` is disabled** inside the Codespace by default (`origin` push URL set to `DISABLED`).
3. **`pre_bash` guard hook** blocks `git push`, `gh`, and direct reads of `~/.freehand/auth.json` or `/proc/*/environ`.
4. **PostgreSQL binds strictly to `127.0.0.1:5432`** and `freehand web` stays on **Private** loopback port `8123`.

Read [SECURITY.md](SECURITY.md) for the full threat model and honest limits before running untrusted tasks.
