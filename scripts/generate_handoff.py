#!/usr/bin/env python3
"""
AI Research Handoff Generator — Pilot Version

Generates RESEARCH_HANDOFF.md and NEXT_ACTION.md from experiment_registry.
Run this after updating the experiment_registry.

Usage:
    python generate_handoff.py
"""

import json
import re
from datetime import datetime, timezone
from pathlib import Path

WORKSPACE_ROOT = Path(__file__).parent.parent
POLICY_FILE = WORKSPACE_ROOT / "ai_research_policy.json"
STATE_FILE = WORKSPACE_ROOT / "ai-research-state.json"
HANDOFF_FILE = WORKSPACE_ROOT / "docs" / "RESEARCH_HANDOFF.md"
NEXT_ACTION_FILE = WORKSPACE_ROOT / "docs" / "NEXT_ACTION.md"
REGISTRY_FILE = WORKSPACE_ROOT / "data" / "registries" / "experiment_registry.json"


def load_policy():
    with open(POLICY_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def load_registry():
    if not REGISTRY_FILE.exists():
        return {"experiments": []}
    with open(REGISTRY_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def get_git_status() -> dict:
    """Get uncommitted changes in working tree."""
    try:
        import subprocess
        git_root = WORKSPACE_ROOT

        modified_result = subprocess.run(
            ["git", "diff", "--name-only"],
            capture_output=True, text=True, cwd=git_root
        )
        modified = [f.strip() for f in modified_result.stdout.strip().split("\n") if f.strip()]

        staged_result = subprocess.run(
            ["git", "diff", "--cached", "--name-only", "--diff-filter=ACM"],
            capture_output=True, text=True, cwd=git_root
        )
        staged = [f.strip() for f in staged_result.stdout.strip().split("\n") if f.strip()]

        untracked_result = subprocess.run(
            ["git", "ls-files", "--others", "--exclude-standard"],
            capture_output=True, text=True, cwd=git_root
        )
        untracked = [f.strip() for f in untracked_result.stdout.strip().split("\n") if f.strip()]

        return {
            "has_uncommitted": bool(modified or untracked),
            "has_staged": bool(staged),
            "modified": modified,
            "staged": staged,
            "untracked": untracked,
        }
    except Exception:
        return {
            "has_uncommitted": False,
            "has_staged": False,
            "modified": [],
            "staged": [],
            "untracked": [],
        }


def check_pending_closes() -> dict:
    """Check RESEARCH_LOG.md for Change Plans without Session Closes."""
    log_path = WORKSPACE_ROOT / "docs" / "RESEARCH_LOG.md"
    if not log_path.exists():
        return {"change_plans": 0, "session_closes": 0, "pending": 0, "pending_session_ids": []}

    content = log_path.read_text(encoding="utf-8")

    # Find all sessions with their SESSION IDs
    session_pattern = re.compile(
        r"<!--\s*SESSION:\s*([\w]+)\s*-->\s*\n"
        r"(##\s+\d{4}-\d{2}-\d{2}\s+-.*?)"
        r"(###\s+Session\s+close|$)",
        re.DOTALL | re.IGNORECASE
    )

    pending_session_ids = []
    change_plans = 0
    session_closes = 0

    for m in session_pattern.finditer(content):
        session_id = m.group(1).strip()
        body = m.group(2)
        close_marker = m.group(3).strip()

        # Check if Change Plan section exists in this session
        has_plan = bool(re.search(r"###\s+Change\s+plan", body, re.IGNORECASE))
        has_close = "### Session close" in close_marker

        if has_plan:
            change_plans += 1
        if has_close:
            session_closes += 1
        if has_plan and not has_close:
            pending_session_ids.append(session_id)

    return {
        "change_plans": change_plans,
        "session_closes": session_closes,
        "pending": len(pending_session_ids),
        "pending_session_ids": pending_session_ids,
    }


def get_session_resume_status() -> dict:
    """Determine the session resume status for handoff."""
    git_status = get_git_status()
    pending = check_pending_closes()

    pending_ids = pending.get("pending_session_ids", [])

    if git_status["has_staged"]:
        status = "staged_uncommitted"
        detail = (
            f"Files are staged but not committed:\n"
            f"  staged: {git_status['staged']}"
        )
        immediate_action = (
            "Run finalize and complete the commit:\n"
            "  python validate_session.py --phase finalize --expect-updated docs/RESEARCH_LOG.md\n"
            "  git commit"
        )
    elif git_status["has_uncommitted"]:
        if pending["pending"] > 0:
            status = "incomplete_session"
            detail = (
                f"Working tree has uncommitted changes AND {pending['pending']} "
                f"Change Plan(s) without Session Close:\n"
                f"  modified: {git_status['modified']}\n"
                f"  untracked: {git_status['untracked']}\n"
                f"  pending session IDs: {pending_ids}"
            )
            immediate_action = (
                f"INCOMPLETE SESSION — {pending['pending']} Change Plan(s) lack Session Close.\n"
                "To resume:\n"
                "  1. Review git diff to understand what was changed\n"
                f"  2. Write Session Close entry for: {pending_ids}\n"
                "  3. python generate_handoff.py\n"
                "  4. python validate_session.py --phase finalize --expect-updated docs/RESEARCH_LOG.md\n"
                "  5. git add + git commit"
            )
        else:
            status = "working_tree_dirty"
            detail = (
                f"Working tree has uncommitted changes:\n"
                f"  modified: {git_status['modified']}\n"
                f"  untracked: {git_status['untracked']}"
            )
            immediate_action = (
                "Working tree has uncommitted changes.\n"
                "  1. Review changes: git diff\n"
                "  2. Write Session Close entry in docs/RESEARCH_LOG.md\n"
                "  3. python generate_handoff.py\n"
                "  4. python validate_session.py --phase finalize --expect-updated docs/RESEARCH_LOG.md\n"
                "  5. git add + git commit"
            )
    elif pending["pending"] > 0:
        status = "pending_close"
        detail = (
            f"No uncommitted changes, but {pending['pending']} Change Plan(s) lack Session Close.\n"
            f"Pending session IDs: {pending_ids}"
        )
        immediate_action = (
            f"{pending['pending']} Change Plan(s) need Session Close entries.\n"
            f"Session IDs: {pending_ids}\n"
            "  1. Review docs/RESEARCH_LOG.md\n"
            "  2. Write Session Close for each pending session\n"
            "  3. python generate_handoff.py\n"
            "  4. python validate_session.py --phase finalize --expect-updated docs/RESEARCH_LOG.md"
        )
    else:
        status = "clean"
        detail = "No uncommitted changes. All Change Plans have Session Closes."
        immediate_action = (
            "Working tree is clean. Ready for next session.\n"
            "  1. Run bootstrap: python validate_session.py --phase bootstrap\n"
            "  2. Read docs/RESEARCH_LOG.md\n"
            "  3. Write new Change Plan before making changes"
        )

    return {
        "status": status,
        "detail": detail,
        "immediate_action": immediate_action,
        "git": git_status,
        "pending": pending,
        "pending_session_ids": pending_ids,
    }


def generate_state_json(registry: dict, resume_status: dict) -> dict:
    """Generate ai_research_state.json from registry."""
    experiments = registry.get("experiments", [])
    latest = experiments[-1] if experiments else None

    pass_count = sum(1 for e in experiments if e.get("verdict") == "pass")
    fail_count = sum(1 for e in experiments if e.get("verdict") == "fail")
    inconclusive_count = sum(1 for e in experiments if e.get("verdict") == "inconclusive")

    next_action = "No next action defined. Add experiments to registry."
    if latest:
        next_action = latest.get("next_action", next_action)

    state = {
        "version": 1,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "workspace": "ai_research_pilot",
        "total_experiments": len(experiments),
        "pass_count": pass_count,
        "fail_count": fail_count,
        "inconclusive_count": inconclusive_count,
        "latest_experiment": latest.get("experiment_id") if latest else None,
        "current_objective": registry.get("current_objective", "Define current_objective in registry."),
        "one_line_next_action": next_action,
        "session_resume_status": resume_status["status"],
        "pending_change_plans": resume_status["pending"]["pending"],
        "pending_session_ids": resume_status.get("pending_session_ids", []),
        "paths": {
            "registry": str(REGISTRY_FILE.relative_to(WORKSPACE_ROOT)),
            "handoff": str(HANDOFF_FILE.relative_to(WORKSPACE_ROOT)),
            "next_action": str(NEXT_ACTION_FILE.relative_to(WORKSPACE_ROOT)),
            "state": str(STATE_FILE.relative_to(WORKSPACE_ROOT)),
            "workspace_root": "."
        }
    }
    return state


def generate_handoff_md(registry: dict, state: dict, resume_status: dict) -> str:
    """Generate RESEARCH_HANDOFF.md from registry."""
    experiments = registry.get("experiments", [])
    current_objective = registry.get("current_objective", "Not set")
    latest = experiments[-1] if experiments else None

    status_icons = {
        "clean": "✅",
        "staged_uncommitted": "⚠️",
        "incomplete_session": "🚨",
        "working_tree_dirty": "⚠️",
        "pending_close": "⚠️",
    }
    icon = status_icons.get(resume_status["status"], "?")

    lines = [
        "# RESEARCH_HANDOFF.md",
        "",
        "> **Note:** This file is **generated** by `scripts/generate_handoff.py`.",
        "> **Do not edit manually.** Run `python scripts/generate_handoff.py` to regenerate.",
        "",
        "<!-- GENERATED by generate_handoff.py at {time} -->".format(
            time=datetime.now(timezone.utc).isoformat()
        ),
        "",
        "## Session Resume Status",
        "",
        f"**{icon} Status: `{resume_status['status']}`**",
        "",
        f"{resume_status['detail']}",
        "",
        "**Immediate action required:**",
        f"{resume_status['immediate_action']}",
        "",
        "---",
        "",
        "## Current Best Known State",
        "",
        "**One-line next action:**",
        f"- {state.get('one_line_next_action', 'Not set')}",
        "",
        "**Current primary objective:**",
        f"- {current_objective}",
        "",
        "---",
        "",
        "## Experiment Registry Summary",
        "",
        f"- Total experiments: {len(experiments)}",
        f"- Pass: {state.get('pass_count', 0)}",
        f"- Fail: {state.get('fail_count', 0)}",
        f"- Inconclusive: {state.get('inconclusive_count', 0)}",
        "",
    ]

    if experiments:
        lines.append("### Latest Experiment")
        lines.append(f"- **ID:** `{latest.get('experiment_id', 'N/A')}`")
        lines.append(f"- **Title:** {latest.get('title', 'N/A')}")
        lines.append(f"- **Verdict:** `{latest.get('verdict', 'N/A')}`")
        lines.append(f"- **Date:** {latest.get('created_at', 'N/A')}")
        if latest.get("key_findings"):
            lines.append(f"- **Key findings:** {latest.get('key_findings')}")
        lines.append("")

    lines.extend([
        "---",
        "",
        "## How To Resume Research",
        "",
        "**Standard resume (✅ clean status):**",
        "1. `python scripts/validate_session.py --phase bootstrap`",
        "2. Read `NEXT_ACTION.md` for immediate next step",
        "3. Read `docs/RESEARCH_LOG.md` for full decision history",
        "4. Write a new Change Plan entry before making any changes",
        "",
        "**If session was interrupted (🚨/⚠️ status above):**",
        "1. Follow the **Immediate action required** section above",
        "2. Use `git diff` to review what was changed",
        "3. Complete the interrupted session before starting new work",
        "",
        "---",
        "",
        f"*Generated at {datetime.now(timezone.utc).isoformat()} UTC*",
    ])

    return "\n".join(lines)


def generate_next_action_md(registry: dict, state: dict) -> str:
    """Generate NEXT_ACTION.md from registry."""
    experiments = registry.get("experiments", [])
    latest = experiments[-1] if experiments else None
    next_action = state.get("one_line_next_action", "No action defined.")
    current_objective = registry.get("current_objective", "Not set")

    lines = [
        "# NEXT_ACTION.md",
        "",
        "> **Note:** This file is **generated** by `scripts/generate_handoff.py`.",
        "> **Do not edit manually.**",
        "",
        "<!-- GENERATED by generate_handoff.py at {time} -->".format(
            time=datetime.now(timezone.utc).isoformat()
        ),
        "",
        "## Current Objective",
        "",
        f"{current_objective}",
        "",
        "---",
        "",
        "## Next Action",
        "",
        f"{next_action}",
        "",
        "---",
        "",
        "## Status",
        "",
        f"- Latest experiment: `{latest.get('experiment_id', 'N/A') if latest else 'None'}`",
        f"- Latest verdict: `{latest.get('verdict', 'N/A') if latest else 'None'}`",
        f"- Total experiments: {len(experiments)}",
        "",
        f"*Generated at {datetime.now(timezone.utc).isoformat()} UTC*",
    ]

    return "\n".join(lines)


def main():
    print("Generating research handoff documents...")

    registry = load_registry()
    resume_status = get_session_resume_status()
    state = generate_state_json(registry, resume_status)

    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2, ensure_ascii=False)
    print(f"  Written: {STATE_FILE.relative_to(WORKSPACE_ROOT)}")

    handoff_content = generate_handoff_md(registry, state, resume_status)
    HANDOFF_FILE.parent.mkdir(parents=True, exist_ok=True)
    HANDOFF_FILE.write_text(handoff_content, encoding="utf-8")
    print(f"  Written: {HANDOFF_FILE.relative_to(WORKSPACE_ROOT)}")

    next_action_content = generate_next_action_md(registry, state)
    NEXT_ACTION_FILE.parent.mkdir(parents=True, exist_ok=True)
    NEXT_ACTION_FILE.write_text(next_action_content, encoding="utf-8")
    print(f"  Written: {NEXT_ACTION_FILE.relative_to(WORKSPACE_ROOT)}")

    print("Done.")


if __name__ == "__main__":
    main()
