#!/usr/bin/env python3
"""Export, redact, and push Microsoft FreeHand session trajectories to a private log repo.

Usage:
  # Automatically called by FreeHand's on_session_end hook:
  python3 ~/.freehand/hooks/export-freehand-log.py --from-hook

  # Manual CLI usage:
  python3 scripts/export-freehand-log.py --latest
  python3 scripts/export-freehand-log.py --all
  python3 scripts/export-freehand-log.py --session <SESSION_ID>
  python3 scripts/export-freehand-log.py --latest --no-push

Environment variables (configure as Codespaces Secrets):
  DEV_LOG_REPO    Target private repo in owner/repo format (e.g. alice/my-logs)
  DEV_LOG_TOKEN   Fine-grained GitHub PAT with Contents: Read & Write on DEV_LOG_REPO
  DEV_LOG_SUBDIR  Subfolder inside target repo (default: freehand-log)
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

MAX_RAW_FILE_BYTES = 2 * 1024 * 1024  # 2 MiB cap per raw trajectory file
MAX_MD_OUTPUT_CHARS = 4000
INDEX_START = "<!-- FREEHAND_LOG_INDEX_START -->"
INDEX_END = "<!-- FREEHAND_LOG_INDEX_END -->"

SECRET_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    # GitHub tokens
    (re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}\b"), "[REDACTED_GH_TOKEN]"),
    (re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b"), "[REDACTED_GH_PAT]"),
    # Google / Gemini API keys
    (re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b"), "[REDACTED_GOOGLE_KEY]"),
    # OpenAI / Anthropic / OpenRouter / Groq keys
    (re.compile(r"\bsk-(?:proj|ant|or-v1)-[A-Za-z0-9_-]{16,}\b"), "[REDACTED_API_KEY]"),
    (re.compile(r"\bgsk_[A-Za-z0-9]{20,}\b"), "[REDACTED_GROQ_KEY]"),
    (re.compile(r"\bsk-[A-Za-z0-9]{20,}\b"), "[REDACTED_API_KEY]"),
    # Bearer / Basic Authorization headers & URL-embedded credentials
    (re.compile(r"(Authorization\s*[:=]\s*Bearer\s+)[A-Za-z0-9._~+/-]{12,}", re.IGNORECASE), r"\1[REDACTED_BEARER]"),
    (re.compile(r"(Authorization\s*[:=]\s*Basic\s+)[A-Za-z0-9+/=]{12,}", re.IGNORECASE), r"\1[REDACTED_BASIC]"),
    (re.compile(r"(https?://[^/\s:@]+:)[^/\s@]+(@)"), r"\1[REDACTED_PASS]\2"),
    # Common env-var secret assignments
    (
        re.compile(
            r"(\b(?:GITHUB_TOKEN|GH_TOKEN|DEV_LOG_TOKEN|GEMINI_API_KEY|OPENROUTER_API_KEY|"
            r"GROQ_API_KEY|OPENAI_API_KEY|ANTHROPIC_API_KEY|API_KEY|SECRET_KEY|ACCESS_TOKEN)\s*=\s*['\"]?)"
            r"[^\s'\"\\,;]{8,}",
            re.IGNORECASE,
        ),
        r"\1[REDACTED]",
    ),
]


def freehand_home() -> Path:
    return Path(os.environ.get("FREEHAND_HOME") or (Path.home() / ".freehand")).expanduser()


def log_line(msg: str) -> None:
    ts = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    log_path = freehand_home() / "dev-log-push.log"
    try:
        log_path.parent.mkdir(parents=True, exist_ok=True)
        with log_path.open("a", encoding="utf-8") as fh:
            fh.write(f"[{ts}] {msg}\n")
    except OSError:
        pass


def collect_env_secrets() -> list[str]:
    """Collect non-empty sensitive env var values so literal occurrences are always redacted."""
    sensitive = ("TOKEN", "KEY", "SECRET", "PASS")
    values: list[str] = []
    for k, v in os.environ.items():
        if any(tag in k.upper() for tag in sensitive) and len(v) >= 8:
            values.append(v)
    # Longest first so partial substrings don't prevent full redaction
    values.sort(key=len, reverse=True)
    return values


def redact_text(text: str, literal_secrets: list[str]) -> str:
    for secret in literal_secrets:
        if secret in text:
            text = text.replace(secret, "[REDACTED_ENV_SECRET]")
    for pattern, replacement in SECRET_PATTERNS:
        text = pattern.sub(replacement, text)
    return text


def redact_file(path: Path, literal_secrets: list[str]) -> None:
    try:
        raw = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return
    cleaned = redact_text(raw, literal_secrets)
    if cleaned != raw:
        path.write_text(cleaned, encoding="utf-8")


def strip_context_block(text: str) -> str:
    if text.startswith("<context>") and "</context>" in text:
        return text.split("</context>", 1)[1].strip()
    return text.strip()


def slugify(text: str, max_len: int = 42) -> str:
    text = text.lower()
    text = re.sub(r"[^a-z0-9]+", "-", text).strip("-")
    if not text:
        return "session"
    return text[:max_len].rstrip("-") or "session"


def load_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def load_journal(session_dir: Path) -> list[dict[str, Any]]:
    jpath = session_dir / "log" / "journal.jsonl"
    if not jpath.is_file():
        return []
    events: list[dict[str, Any]] = []
    try:
        for line in jpath.read_text(encoding="utf-8", errors="replace").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                ev = json.loads(line)
                if isinstance(ev, dict):
                    events.append(ev)
            except ValueError:
                continue
    except OSError:
        return []
    return events


def parse_created_date(meta: dict[str, Any], events: list[dict[str, Any]], session_dir: Path) -> str:
    for candidate in (meta.get("created"), events[0].get("ts") if events else None):
        if isinstance(candidate, (int, float)) and candidate > 1_000_000_000:
            return dt.datetime.fromtimestamp(candidate, tz=dt.timezone.utc).strftime("%Y-%m-%d")
        if isinstance(candidate, str):
            m = re.match(r"(\d{4}-\d{2}-\d{2})", candidate)
            if m:
                return m.group(1)
    try:
        mtime = session_dir.stat().st_mtime
        return dt.datetime.fromtimestamp(mtime, tz=dt.timezone.utc).strftime("%Y-%m-%d")
    except OSError:
        return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")


def render_summary_md(
    session_id: str,
    date_str: str,
    meta: dict[str, Any],
    cfg: dict[str, Any],
    events: list[dict[str, Any]],
    transcript: Any,
) -> tuple[str, dict[str, Any]]:
    """Build a readable Markdown trajectory summary and return (markdown, stats)."""
    provider = str(cfg.get("provider") or meta.get("provider") or "unknown")
    model = str(cfg.get("model") or meta.get("model") or "unknown")
    effort = str(cfg.get("reasoning_effort") or "default")
    cwd = str(meta.get("cwd") or cfg.get("workdir") or "")

    user_prompts: list[str] = []
    bash_count = 0
    sections: list[str] = []

    if events:
        turn_num = 0
        for ev in events:
            kind = str(ev.get("kind") or "")
            if kind == "user" and not ev.get("context_only"):
                turn_num += 1
                txt = strip_context_block(str(ev.get("text") or ""))
                if txt:
                    user_prompts.append(txt)
                    sections.append(f"## Turn {turn_num} — User\n\n{txt}\n")
            elif kind in ("tool_call", "call", "bash"):
                cmd = ev.get("command") or ev.get("cmd")
                if not cmd and isinstance(ev.get("arguments"), str):
                    try:
                        args = json.loads(ev["arguments"])
                        cmd = args.get("command") or args.get("cmd")
                    except ValueError:
                        cmd = ev["arguments"]
                if cmd:
                    bash_count += 1
                    sections.append(f"### Bash Command #{bash_count}\n\n```bash\n{str(cmd).strip()}\n```\n")
            elif kind in ("tool_result", "result", "bash_result"):
                out = str(ev.get("output") or ev.get("text") or ev.get("stdout") or "").strip()
                rc = ev.get("exit_code", ev.get("returncode"))
                header = f"**Command output** (exit `{rc}`):" if rc is not None else "**Command output:**"
                if out:
                    if len(out) > MAX_MD_OUTPUT_CHARS:
                        out = out[:MAX_MD_OUTPUT_CHARS] + "\n... [truncated in summary; see trajectory/]"
                    sections.append(f"{header}\n\n```text\n{out}\n```\n")
                else:
                    sections.append(f"{header} *(no output)*\n")
            elif kind == "assistant":
                txt = str(ev.get("text") or "").strip()
                if txt:
                    sections.append(f"### Assistant\n\n{txt}\n")
            elif kind == "refusal":
                txt = str(ev.get("text") or ev.get("reason") or "").strip()
                if txt:
                    sections.append(f"> **Refusal:** {txt}\n")
    elif isinstance(transcript, (dict, list)):
        items = transcript.get("items", []) if isinstance(transcript, dict) else transcript
        turn_num = 0
        for item in items:
            if not isinstance(item, dict):
                continue
            role = item.get("role")
            content = item.get("content")
            if isinstance(content, list):
                text = "\n".join(str(c.get("text") or "") for c in content if isinstance(c, dict)).strip()
            else:
                text = str(content or "").strip()
            if role == "user":
                cleaned = strip_context_block(text)
                if cleaned:
                    turn_num += 1
                    user_prompts.append(cleaned)
                    sections.append(f"## Turn {turn_num} — User\n\n{cleaned}\n")
            elif role == "assistant" and text:
                sections.append(f"### Assistant\n\n{text}\n")
            elif item.get("type") == "function_call" or item.get("arguments"):
                bash_count += 1
                raw_args = str(item.get("arguments") or "")
                try:
                    parsed = json.loads(raw_args)
                    cmd = parsed.get("command") or raw_args
                except ValueError:
                    cmd = raw_args
                sections.append(f"### Bash Command #{bash_count}\n\n```bash\n{str(cmd).strip()}\n```\n")
            elif item.get("type") == "function_call_output":
                out = str(item.get("output") or "").strip()
                if len(out) > MAX_MD_OUTPUT_CHARS:
                    out = out[:MAX_MD_OUTPUT_CHARS] + "\n... [truncated in summary; see trajectory/]"
                sections.append(f"**Command output:**\n\n```text\n{out}\n```\n")

    first_prompt = user_prompts[0] if user_prompts else ""
    title = first_prompt.splitlines()[0][:80] if first_prompt else f"Session {session_id}"

    header = [
        f"# {title}",
        "",
        "| Field | Value |",
        "|---|---|",
        f"| **Date (UTC)** | `{date_str}` |",
        f"| **Session ID** | `{session_id}` |",
        f"| **Provider / Model** | `{provider}` / `{model}` (`effort={effort}`) |",
        f"| **Working Directory** | `{cwd or 'n/a'}` |",
        f"| **User Turns** | `{len(user_prompts)}` |",
        f"| **Bash Commands** | `{bash_count}` |",
        "| **Artifacts** | [`replay.html`](replay.html) · [`trajectory/`](trajectory/) |",
        "",
        "---",
        "",
    ]
    md = "\n".join(header + sections) + "\n"
    stats = {
        "date": date_str,
        "session_id": session_id,
        "provider": provider,
        "model": model,
        "turns": len(user_prompts),
        "bash_count": bash_count,
        "first_prompt": first_prompt,
        "title": title,
    }
    return md, stats


def export_session_bundle(session_dir: Path, out_root: Path, literal_secrets: list[str]) -> tuple[Path, dict[str, Any]] | None:
    session_id = session_dir.name
    meta = load_json(session_dir / "session.json") or {}
    cfg = load_json(session_dir / "config.json") or {}
    transcript = load_json(session_dir / "transcript.json")
    events = load_journal(session_dir)

    md, stats = render_summary_md(session_id, parse_created_date(meta, events, session_dir), meta, cfg, events, transcript)
    if stats["turns"] == 0:
        return None  # Skip empty sessions (opened and closed with no messages)

    short_id = re.sub(r"[^a-zA-Z0-9]", "", session_id)[:8] or "sess"
    slug = f"{short_id}-{slugify(stats['first_prompt'])}"
    rel_dir = Path(stats["date"]) / slug
    bundle_dir = out_root / rel_dir
    traj_dir = bundle_dir / "trajectory"

    if bundle_dir.exists():
        shutil.rmtree(bundle_dir)
    traj_dir.mkdir(parents=True, exist_ok=True)

    # 1. Write redacted summary.md
    (bundle_dir / "summary.md").write_text(redact_text(md, literal_secrets), encoding="utf-8")

    # 2. Copy & redact raw trajectory JSON/JSONL/text files
    for fname in ("session.json", "config.json", "transcript.json"):
        src = session_dir / fname
        if src.is_file() and src.stat().st_size <= MAX_RAW_FILE_BYTES:
            dst = traj_dir / fname
            shutil.copy2(src, dst)
            redact_file(dst, literal_secrets)

    journal_src = session_dir / "log" / "journal.jsonl"
    if journal_src.is_file() and journal_src.stat().st_size <= MAX_RAW_FILE_BYTES:
        dst = traj_dir / "journal.jsonl"
        shutil.copy2(journal_src, dst)
        redact_file(dst, literal_secrets)

    # Copy small bash output logs if FreeHand stored them under log/ or out/
    for sub in ("out", "outputs", "log"):
        sub_path = session_dir / sub
        if not sub_path.is_dir():
            continue
        for f in sorted(sub_path.iterdir()):
            if not f.is_file() or f.name == "journal.jsonl":
                continue
            if f.suffix.lower() not in (".txt", ".log", ".out", ".json", ".jsonl", ".md", ""):
                continue
            if f.stat().st_size > MAX_RAW_FILE_BYTES:
                continue
            out_sub = traj_dir / sub
            out_sub.mkdir(parents=True, exist_ok=True)
            dst = out_sub / f.name
            shutil.copy2(f, dst)
            redact_file(dst, literal_secrets)

    # 3. Generate FreeHand's official self-contained HTML replay (then redact it too)
    freehand_bin = shutil.which("freehand") or str(Path.home() / ".local" / "bin" / "freehand")
    if Path(freehand_bin).exists():
        html_out = bundle_dir / "replay.html"
        proc = subprocess.run(
            [freehand_bin, "sessions", "export", session_id, "-o", str(html_out)],
            capture_output=True,
            text=True,
            timeout=30,
        )
        if proc.returncode == 0 and html_out.is_file():
            redact_file(html_out, literal_secrets)

    stats["rel_dir"] = rel_dir.as_posix()
    stats["slug"] = slug
    return bundle_dir, stats


def update_index_readme(subdir_path: Path, exported_stats: list[dict[str, Any]]) -> None:
    readme = subdir_path / "README.md"
    if not readme.is_file():
        readme.write_text(
            "# FreeHand Lab Trajectories\n\n"
            "## Session Index\n\n"
            "| Date | Session | Provider / Model | Turns | Links |\n"
            "|---|---|---|---|---|\n"
            f"{INDEX_START}\n{INDEX_END}\n",
            encoding="utf-8",
        )
    content = readme.read_text(encoding="utf-8")
    if INDEX_START not in content or INDEX_END not in content:
        content = content.rstrip() + f"\n\n{INDEX_START}\n{INDEX_END}\n"

    before, rest = content.split(INDEX_START, 1)
    middle, after = rest.split(INDEX_END, 1)
    existing_rows = [ln.strip() for ln in middle.splitlines() if ln.strip().startswith("|")]

    rows_by_key: dict[str, str] = {}
    order: list[str] = []
    for row in existing_rows:
        m = re.search(r"\]\(([^)]+/summary\.md)\)", row)
        key = m.group(1) if m else row
        rows_by_key[key] = row
        order.append(key)

    for st in exported_stats:
        rel = st["rel_dir"]
        summary_link = f"{rel}/summary.md"
        replay_link = f"{rel}/replay.html"
        safe_title = st["title"].replace("|", "/").replace("\n", " ")[:60]
        row = (
            f"| `{st['date']}` | `{st['slug']}` — {safe_title} "
            f"| `{st['provider']}` / `{st['model']}` | {st['turns']} "
            f"| [summary]({summary_link}) · [replay]({replay_link}) |"
        )
        if summary_link in rows_by_key:
            rows_by_key[summary_link] = row
        else:
            rows_by_key[summary_link] = row
            order.insert(0, summary_link)

    new_middle = "\n".join(rows_by_key[k] for k in order)
    updated = f"{before}{INDEX_START}\n{new_middle}\n{INDEX_END}{after}"
    readme.write_text(updated, encoding="utf-8")


def push_to_dev_log(bundles: list[tuple[Path, dict[str, Any]]]) -> bool:
    repo = (os.environ.get("DEV_LOG_REPO") or "").strip()
    token = (os.environ.get("DEV_LOG_TOKEN") or "").strip()
    subdir = (os.environ.get("DEV_LOG_SUBDIR") or "freehand-log").strip().strip("/")

    if not repo or not token:
        log_line("DEV_LOG_REPO or DEV_LOG_TOKEN not set; exported locally only.")
        return False

    if not re.match(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$", repo):
        log_line(f"Invalid DEV_LOG_REPO format: {repo!r}; expected owner/repo.")
        return False

    remote_url = f"https://github.com/{repo}.git"
    cache_dir = Path.home() / ".cache" / "freehand-dev-log"
    cache_dir.parent.mkdir(parents=True, exist_ok=True)

    # Ephemeral GIT_ASKPASS script so DEV_LOG_TOKEN is never stored in .git/config or process argv.
    with tempfile.NamedTemporaryFile("w", prefix="fh-askpass-", delete=False) as tf:
        askpass_path = Path(tf.name)
        tf.write(
            "#!/usr/bin/env sh\n"
            'case "$1" in\n'
            '  *Username*) printf "%s\\n" "x-access-token" ;;\n'
            '  *) printf "%s\\n" "$DEV_LOG_TOKEN" ;;\n'
            "esac\n"
        )
    os.chmod(askpass_path, stat.S_IRUSR | stat.S_IXUSR)

    git_env = dict(os.environ)
    git_env["GIT_ASKPASS"] = str(askpass_path)
    git_env["GIT_TERMINAL_PROMPT"] = "0"

    def run_git(args: list[str], cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["git", "-c", "credential.helper=", *args],
            cwd=str(cwd) if cwd else None,
            env=git_env,
            capture_output=True,
            text=True,
            timeout=45,
        )

    try:
        if (cache_dir / ".git").is_dir():
            run_git(["remote", "set-url", "origin", remote_url], cwd=cache_dir)
            r = run_git(["fetch", "--depth", "1", "origin", "main"], cwd=cache_dir)
            if r.returncode != 0:
                shutil.rmtree(cache_dir, ignore_errors=True)
            else:
                run_git(["checkout", "-B", "main", "origin/main"], cwd=cache_dir)

        if not (cache_dir / ".git").is_dir():
            r = run_git(["clone", "--depth", "1", "--branch", "main", remote_url, str(cache_dir)])
            if r.returncode != 0:
                # Handle empty remote repo gracefully
                r = run_git(["clone", remote_url, str(cache_dir)])
                if r.returncode != 0:
                    log_line(f"Failed to clone {repo}: {r.stderr.strip()[:200]}")
                    return False
                run_git(["checkout", "-B", "main"], cwd=cache_dir)

        target_subdir = cache_dir / subdir
        target_subdir.mkdir(parents=True, exist_ok=True)

        stats_list: list[dict[str, Any]] = []
        for bundle_path, st in bundles:
            dest = target_subdir / st["rel_dir"]
            if dest.exists():
                shutil.rmtree(dest)
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copytree(bundle_path, dest)
            stats_list.append(st)

        update_index_readme(target_subdir, stats_list)

        # Configure git author locally inside cached clone
        run_git(["config", "user.name", os.environ.get("GIT_AUTHOR_NAME") or "freehand-lab"], cwd=cache_dir)
        run_git(["config", "user.email", os.environ.get("GIT_AUTHOR_EMAIL") or "freehand-lab@users.noreply.github.com"], cwd=cache_dir)

        run_git(["add", subdir], cwd=cache_dir)
        status = run_git(["status", "--porcelain"], cwd=cache_dir)
        if not status.stdout.strip():
            log_line(f"No new changes to push to {repo}/{subdir}.")
            return True

        slugs = ", ".join(st["slug"] for st in stats_list[:3])
        msg = f"Add FreeHand trajectory: {slugs}" if len(stats_list) == 1 else f"Add {len(stats_list)} FreeHand trajectories ({slugs})"
        c = run_git(["commit", "-m", msg], cwd=cache_dir)
        if c.returncode != 0:
            log_line(f"git commit failed: {c.stderr.strip()[:200]}")
            return False

        p = run_git(["push", "origin", "main"], cwd=cache_dir)
        if p.returncode != 0:
            log_line(f"git push failed for {repo}: {p.stderr.strip()[:200]}")
            return False

        log_line(f"Pushed {len(stats_list)} session(s) to {repo}/{subdir}: {slugs}")
        return True
    finally:
        try:
            askpass_path.unlink(missing_ok=True)
        except OSError:
            pass


def list_session_dirs() -> list[Path]:
    sroot = freehand_home() / "sessions"
    if not sroot.is_dir():
        return []
    dirs = [d for d in sroot.iterdir() if d.is_dir() and not d.name.startswith(".")]
    dirs.sort(key=lambda d: d.stat().st_mtime, reverse=True)
    return dirs


def main() -> int:
    parser = argparse.ArgumentParser(description="Export and push redacted FreeHand trajectories.")
    parser.add_argument("--from-hook", action="store_true", help="Read on_session_end JSON payload from stdin")
    parser.add_argument("--session", help="Specific FreeHand session ID to export")
    parser.add_argument("--latest", action="store_true", help="Export the most recent session")
    parser.add_argument("--all", action="store_true", help="Export all local sessions")
    parser.add_argument("--no-push", action="store_true", help="Export locally only (do not push)")
    args = parser.parse_args()

    targets: list[Path] = []
    if args.from_hook:
        raw = sys.stdin.read()
        try:
            payload = json.loads(raw) if raw.strip() else {}
        except ValueError:
            payload = {}
        sid = str(payload.get("session") or "").strip()
        if sid:
            candidate = freehand_home() / "sessions" / sid
            if candidate.is_dir():
                targets = [candidate]
        if not targets:
            all_dirs = list_session_dirs()
            if all_dirs:
                targets = [all_dirs[0]]
    elif args.session:
        candidate = freehand_home() / "sessions" / args.session
        if not candidate.is_dir():
            print(f"Session not found: {candidate}", file=sys.stderr)
            return 1
        targets = [candidate]
    elif args.all:
        targets = list_session_dirs()
    else:
        all_dirs = list_session_dirs()
        if all_dirs:
            targets = [all_dirs[0]]

    if not targets:
        if not args.from_hook:
            print("No FreeHand sessions found under ~/.freehand/sessions/")
        return 0

    literal_secrets = collect_env_secrets()
    out_root = freehand_home() / "exported-logs"
    out_root.mkdir(parents=True, exist_ok=True)

    bundles: list[tuple[Path, dict[str, Any]]] = []
    for sdir in targets:
        res = export_session_bundle(sdir, out_root, literal_secrets)
        if res is not None:
            bundles.append(res)
            if not args.from_hook:
                print(f"Exported: {res[0]}")

    if not bundles:
        if not args.from_hook:
            print("Skipped: no non-empty sessions to export.")
        return 0

    if args.no_push:
        if not args.from_hook:
            print("Dry-run (--no-push): skipped remote push.")
        return 0

    pushed = push_to_dev_log(bundles)
    if not args.from_hook:
        if pushed:
            repo = os.environ.get("DEV_LOG_REPO", "")
            subdir = os.environ.get("DEV_LOG_SUBDIR", "freehand-log")
            print(f"Pushed {len(bundles)} session(s) to {repo}/{subdir}/")
        else:
            print("Exported locally only. Set DEV_LOG_REPO and DEV_LOG_TOKEN (Codespaces Secrets) to enable remote push.")
            print("Check ~/.freehand/dev-log-push.log for details.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
