#!/usr/bin/env python3
"""
AI Research Session Validator — Pilot Version
With Session ID support.

Usage:
    python validate_session.py --phase bootstrap
    python validate_session.py --phase finalize --expect-updated docs/RESEARCH_LOG.md
    python validate_session.py --phase commit
"""

import argparse
import glob
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

WORKSPACE_ROOT = Path(__file__).parent.parent
POLICY_FILE = WORKSPACE_ROOT / "ai_research_policy.json"
RESEARCH_STATE_FILE = WORKSPACE_ROOT / "ai-research-state.json"


def load_policy():
    with open(POLICY_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def discover_spec_tracked_patterns(root: Path, policy: dict) -> list:
    """
    Auto-discover spec-tracked patterns by scanning the workspace.

    This replaces static spec_tracked_patterns with dynamic discovery.
    Scans governance directories (scripts/, docs/, data/registries/) and
    policy/spec files (PILOT_*.md, SPEC*.md, ai_research_policy.json).

    Returns a list of file paths that exist and match governance patterns.
    """
    if not policy.get("auto_discover_spec_tracked", False):
        # Return static patterns if auto-discover is disabled
        return policy.get("spec_tracked_patterns", [])

    scan_root = root / policy.get("auto_discover_scan_root", ".")
    discovered = set()

    # Patterns for governance files that should be spec-tracked
    scan_patterns = [
        "scripts/*.py",
        "docs/**/*.md",
        "data/registries/*.json",
    ]

    # Also include policy/spec root-level files
    root_files = [
        "PILOT_POLICY.md",
        "PILOT_README.md",
        "AI_RESEARCH_BOOTSTRAP_PROMPT.md",
        "SPEC.md",
        "SPEC_INDEX.md",
        "ai_research_policy.json",
    ]

    # Scan with glob patterns
    for pattern in scan_patterns:
        for f in glob.glob(str(scan_root / pattern), recursive=True):
            # Normalize path for consistency
            f = f.replace("\\", "/")
            # Filter out generated files from spec tracking
            # (generated files are tracked via research_tracked_patterns)
            if "GENERATED" not in f.upper():
                discovered.add(f)

    # Add root-level files if they exist
    for fname in root_files:
        fpath = scan_root / fname
        if fpath.exists():
            discovered.add(str(fpath).replace("\\", "/"))

    # Sort for deterministic output
    return sorted(discovered)


def get_git_root():
    """Find the git repository root."""
    try:
        import subprocess
        result = subprocess.run(
            ["git", "rev-parse", "--show-toplevel"],
            capture_output=True, text=True, cwd=WORKSPACE_ROOT
        )
        if result.returncode == 0:
            return Path(result.stdout.strip())
    except Exception:
        pass
    return WORKSPACE_ROOT


def get_git_status():
    """Get staged, modified, and untracked files from git."""
    try:
        import subprocess
        git_root = get_git_root()

        staged_result = subprocess.run(
            ["git", "diff", "--cached", "--name-only", "--diff-filter=ACM"],
            capture_output=True, text=True, cwd=git_root
        )
        staged = [str(git_root / f) for f in staged_result.stdout.strip().split("\n") if f]

        modified_result = subprocess.run(
            ["git", "diff", "--name-only", "--diff-filter=ACM"],
            capture_output=True, text=True, cwd=git_root
        )
        modified = [str(git_root / f) for f in modified_result.stdout.strip().split("\n") if f]

        untracked_result = subprocess.run(
            ["git", "ls-files", "--others", "--exclude-standard"],
            capture_output=True, text=True, cwd=git_root
        )
        untracked = [str(git_root / f) for f in untracked_result.stdout.strip().split("\n") if f]

        return staged, modified, untracked
    except Exception:
        return [], [], []


def parse_session_id_format(session_id: str, policy: dict) -> tuple:
    """
    Parse a session ID and return (is_valid, model_id, topic, date, sequence, error).
    Format: {model_id}_{topic}_{YYYYMMDD}_{sequence}
    """
    sid_cfg = policy.get("session_id", {})
    format_str = sid_cfg.get("format", "{model_id}_{topic}_{YYYYMMDD}_{sequence}")

    # Simple validation: must have at least 3 underscores
    parts = session_id.split("_")
    if len(parts) < 4:
        return False, None, None, None, None, f"Session ID '{session_id}' must have format model_id_topic_YYYYMMDD_sequence"

    seq = parts[-1]
    date = parts[-2]
    topic = parts[-3]
    model_id = "_".join(parts[:-3])

    # Validate date format
    if not re.match(r"\d{8}", date):
        return False, None, None, None, None, f"Session ID '{session_id}' date part '{date}' must be YYYYMMDD"

    # Validate sequence is numeric
    if not re.match(r"\d+", seq):
        return False, None, None, None, None, f"Session ID '{session_id}' sequence '{seq}' must be numeric"

    return True, model_id, topic, date, seq, None


def parse_sessions(log_path: Path, policy: dict) -> tuple:
    """
    Parse RESEARCH_LOG.md and extract all session blocks.
    Each session block:
      <!-- SESSION: {session_id} -->
      ## YYYY-MM-DD - Title
      ### Change plan
      <!-- session_id: {session_id} -->
      - Why / What / Expected
      [### Session close]
      [<!-- session_id: {session_id} -->]
      - What done / Actual outcome / Verdict
    """
    if not log_path.exists():
        return [], ["RESEARCH_LOG.md does not exist."]

    content = log_path.read_text(encoding="utf-8")
    sessions = []
    errors = []

    # Find all <!-- SESSION: xxx --> blocks
    # The SESSION header can appear either:
    #   A) BEFORE the ## date line:   <!-- SESSION: x --> \n ## date - Title \n
    #   B) AFTER the ## date line:    ## date - Title \n <!-- SESSION: x --> \n
    # We handle both by searching for SESSION headers and then finding
    # the nearest preceding ## date line.
    session_header_pattern = re.compile(
        r"<!--\s*SESSION:\s*([\w]+)\s*-->\s*\n",
        re.IGNORECASE
    )
    title_pattern = re.compile(
        r"(##\s+\d{4}-\d{2}-\d{2}\s+-\s+.+?)(\n|$)",
        re.IGNORECASE
    )

    for block_match in session_header_pattern.finditer(content):
        session_id = block_match.group(1).strip()
        block_start = block_match.start()
        block_end_pos = block_match.end()

        # Find the title line that precedes this SESSION header
        # Look backwards from the SESSION header for the ## date - Title line
        preceding_content = content[max(0, block_start - 300):block_start]
        title_matches = list(title_pattern.finditer(preceding_content))
        if title_matches:
            last_title = title_matches[-1]
            date = re.search(r"\d{4}-\d{2}-\d{2}", last_title.group(1)).group()
            title = re.sub(r"##\s+\d{4}-\d{2}-\d{2}\s+-\s+", "", last_title.group(1)).strip()
        else:
            date = None
            title = None

        # Find the next SESSION header or EOF to bound the body
        next_header_match = session_header_pattern.search(content, block_end_pos)
        body_end = next_header_match.start() if next_header_match else len(content)
        body_block = content[block_end_pos:body_end].strip()

        # Validate session ID format
        valid, model_id, topic, ymd, seq, parse_err = parse_session_id_format(session_id, policy)
        if not valid:
            errors.append(f"Invalid session ID '{session_id}' in log entry '{date}': {parse_err}")

        # Extract Change plan body
        plan_pattern = re.compile(
            r"###\s+Change\s+plan\s*\n"
            r"(<!--\s*session_id:\s*([\w]+)\s*-->\s*\n)?"
            r"(.*?)"
            r"(?=\n###\s+|\n##\s+|\Z)",
            re.DOTALL | re.IGNORECASE
        )
        plan_match = plan_pattern.search(body_block)
        plan_body = plan_match.group(3).strip() if plan_match else ""
        plan_session_id = plan_match.group(2).strip() if plan_match and plan_match.group(2) else None

        why_match = re.search(r"\*\*Why\*\*:\s*(.+?)(?:\n|- \*\*What\*\*)", plan_body, re.DOTALL)
        what_match = re.search(r"\*\*What\*\*:\s*(.+?)(?:\n|- \*\*Expected)", plan_body, re.DOTALL)
        expected_match = re.search(r"\*\*Expected outcome\*\*:\s*(.+?)(?:\n|$)", plan_body, re.DOTALL)

        # Extract Session close body
        close_pattern = re.compile(
            r"###\s+Session\s+close\s*\n"
            r"(<!--\s*session_id:\s*([\w]+)\s*-->\s*\n)?"
            r"(.*?)"
            r"(?=\n###\s+|\n##\s+|\Z)",
            re.DOTALL | re.IGNORECASE
        )
        close_match = close_pattern.search(body_block)
        close_body = close_match.group(3).strip() if close_match else ""
        close_session_id = close_match.group(2).strip() if close_match and close_match.group(2) else None

        what_done = re.search(r"\*\*What\s+done\*\*:\s*(.+?)(?:\n|$)", close_body, re.DOTALL)
        actual_outcome = re.search(r"\*\*Actual\s+outcome\*\*:\s*(.+?)(?:\n|- \*\*Verdict)", close_body, re.DOTALL)
        verdict_match = re.search(r"\*\*Verdict\*\*:\s*`?(\w+)`?", close_body, re.DOTALL)

        session = {
            "session_id": session_id,
            "model_id": model_id,
            "topic": topic,
            "date": date,
            "title": title,
            "_raw_body": body_block,
            "change_plan": {
                "present": bool(plan_body.strip()),
                "session_id_match": plan_session_id == session_id if plan_session_id else False,
                "has_why": bool(why_match),
                "has_what": bool(what_match),
                "has_expected": bool(expected_match),
                "why": why_match.group(1).strip() if why_match else None,
                "what": what_match.group(1).strip() if what_match else None,
                "expected": expected_match.group(1).strip() if expected_match else None,
            },
            "session_close": {
                "present": bool(close_body.strip()),
                "session_id_match": close_session_id == session_id if close_session_id else False,
                "has_what_done": bool(what_done),
                "has_actual_outcome": bool(actual_outcome),
                "has_verdict": bool(verdict_match),
                "what_done": what_done.group(1).strip() if what_done else None,
                "actual_outcome": actual_outcome.group(1).strip() if actual_outcome else None,
                "verdict": verdict_match.group(1).strip() if verdict_match else None,
            }
        }
        sessions.append(session)

    return sessions, errors


def check_bootstrap(policy: dict) -> tuple:
    """Phase 2: Bootstrap — verify required files exist."""
    errors = []
    warnings = []

    required_files = policy.get("bootstrap_required_files", [])
    for rel_path in required_files:
        file_path = WORKSPACE_ROOT / rel_path
        if not file_path.exists():
            errors.append(f"Required file missing: {rel_path}")

    # SPEC_INDEX.md must exist if spec enforcement is configured
    spec_consistency = policy.get("spec_consistency", {})
    if spec_consistency.get("enforce_on_finalize", False):
        spec_index = policy.get("spec_index", "SPEC_INDEX.md")
        if not (WORKSPACE_ROOT / spec_index).exists():
            errors.append(
                f"SPEC_INDEX.md not found. Create it to map implementation "
                f"areas to spec sections. See AI_RESEARCH_BOOTSTRAP_PROMPT.md."
            )

    staged, modified, untracked = get_git_status()
    if modified or untracked:
        warnings.append("Worktree has uncommitted changes before bootstrap.")

    return errors, warnings


def _matches_pattern(file_path: str, pattern: str) -> bool:
    """Check if a file path matches a glob-like pattern."""
    if "**" in pattern:
        prefix = pattern.split("**")[0].rstrip("/")
        return prefix in file_path or file_path.startswith(prefix + "/")
    elif pattern.endswith("/*"):
        prefix = pattern[:-2]
        dir_path = "/".join(file_path.split("/")[:-1])
        return dir_path == prefix or file_path.startswith(prefix + "/")
    else:
        return pattern in file_path or file_path.endswith("/" + pattern)


def _get_spec_affected_files(policy: dict, modified_files: list, root: Path = None) -> tuple:
    """Return (spec_files, impl_files) from modified files list."""
    spec_files = set()
    impl_files = set()

    # Auto-discover patterns if enabled
    if policy.get("auto_discover_spec_tracked", False):
        spec_patterns = discover_spec_tracked_patterns(root or WORKSPACE_ROOT, policy)
    else:
        spec_patterns = policy.get("spec_tracked_patterns", [])
    spec_file_names = set(f.split("/")[-1] for f in policy.get("spec_files", []))

    for f in modified_files:
        filename = f.split("/")[-1]
        # Check if it's a spec file itself
        if filename in spec_file_names or any(_matches_pattern(f, p) for p in policy.get("spec_files", [])):
            spec_files.add(f)
        # Check if it's a spec-tracked implementation file
        elif any(_matches_pattern(f, p) for p in spec_patterns):
            impl_files.add(f)

    return spec_files, impl_files


def check_spec_consistency(policy: dict, sessions: list) -> tuple:
    """
    Phase 3 (finalize): Check spec consistency.
    If spec-tracked files were changed, the Change Plan must mention 'Spec affected'
    and the Session Close must record what spec sections were updated.
    """
    errors = []
    warnings = []

    if not policy.get("spec_consistency", {}).get("enforce_on_finalize", False):
        return errors, warnings

    staged, modified, untracked = get_git_status()
    all_modified = list(set(modified + untracked))

    if not all_modified:
        return errors, warnings

    spec_files_changed, impl_files_changed = _get_spec_affected_files(policy, all_modified, WORKSPACE_ROOT)

    # No spec-related files changed → nothing to check
    if not spec_files_changed and not impl_files_changed:
        return errors, warnings

    spec_files_changed_str = ", ".join(sorted(spec_files_changed)) if spec_files_changed else "none"
    impl_files_changed_str = ", ".join(sorted(impl_files_changed)) if impl_files_changed else "none"

    for s in sessions:
        cp = s["change_plan"]
        sc = s["session_close"]

        if not cp["present"]:
            continue

        # Extract text from change plan for analysis
        cp_body = ""
        plan_body_match = re.search(
            r"###\s+Change\s+plan\s*\n(.*?)(?=\n###\s+|\n##\s+|\Z)",
            s.get("_raw_body", ""), re.DOTALL | re.IGNORECASE
        )
        if plan_body_match:
            cp_body = plan_body_match.group(1)

        # Rule 1: If impl files changed, Change Plan must have "Spec affected" mention
        if impl_files_changed and not spec_files_changed:
            has_spec_mention = (
                "spec affected" in cp_body.lower() or
                "spec-section" in cp_body.lower() or
                "section" in cp_body.lower()
            )
            if not has_spec_mention:
                warnings.append(
                    f"Session '{s['session_id']}' changes spec-tracked files "
                    f"({impl_files_changed_str}) but Change Plan has no 'Spec affected' section. "
                    f"Add which spec section(s) are affected."
                )

        # Rule 2: If spec files themselves changed, Session Close must record spec updates
        if spec_files_changed and sc["present"]:
            # Extract session close body
            sc_body = ""
            close_body_match = re.search(
                r"###\s+Session\s+close\s*\n(.*?)(?=\n###\s+|\n##\s+|\Z)",
                s.get("_raw_body", ""), re.DOTALL | re.IGNORECASE
            )
            if close_body_match:
                sc_body = close_body_match.group(1)

            has_spec_record = (
                "spec" in sc_body.lower() and
                ("section" in sc_body.lower() or "updated" in sc_body.lower() or "changed" in sc_body.lower())
            )
            if not has_spec_record:
                warnings.append(
                    f"Session '{s['session_id']}' modified spec file(s) "
                    f"({spec_files_changed_str}) but Session Close does not record spec section updates. "
                    f"Document which spec sections were changed."
                )

    return errors, warnings


def check_layer_boundaries(policy: dict, modified_files: list) -> tuple:
    """
    Check if any modified files violate layer boundaries.
    Layer 2 guarded files require human approval — AI cannot commit them automatically.
    """
    errors = []
    warnings = []

    layer2_patterns = policy.get("layer_boundaries", {}).get("layer2_guarded", [])
    if not layer2_patterns:
        return errors, warnings

    for f in modified_files:
        for pattern in layer2_patterns:
            if _matches_pattern(f, pattern):
                errors.append(
                    f"File '{f}' is in layer2_guarded. "
                    f"Layer 2 changes require human approval before committing. "
                    f"Revert this change or obtain human sign-off."
                )

    return errors, warnings


def check_commit_spec_coverage(policy: dict, staged: list) -> tuple:
    """
    Phase 4 (commit): Check that spec changes are paired with implementation changes.
    Cannot stage spec changes alone, or implementation changes without spec updates
    when the implementation is spec-tracked.
    """
    errors = []
    warnings = []

    if not policy.get("spec_consistency", {}).get("enforce_on_commit", False):
        return errors, warnings

    if not staged:
        return errors, warnings

    spec_files, impl_files = _get_spec_affected_files(policy, staged, WORKSPACE_ROOT)

    # Rule 1: Changed spec files but no implementation → suspicious
    if spec_files and not impl_files:
        warnings.append(
            f"Staged spec file(s) ({', '.join(sorted(spec_files))}) "
            f"without any implementation file changes. "
            f"Ensure spec changes are paired with implementation changes."
        )

    # Rule 2: Changed spec-tracked implementation but no spec files
    # → check if the log mentions spec impact
    if impl_files and not spec_files:
        # This is a warning, not an error, because some impl changes
        # (e.g., bug fixes, refactoring) don't require spec updates
        warnings.append(
            f"Implementation file(s) changed that are spec-tracked "
            f"({', '.join(sorted(impl_files))}) "
            f"but no spec files are staged. "
            f"If this change affects spec behavior, update spec section(s)."
        )

    return errors, warnings


def check_finalize(policy: dict, expect_updated: list) -> tuple:
    """Phase 3: Finalize — verify log updates and Session ID integrity."""
    errors = []
    warnings = []

    # Check expect_updated files
    for rel_path in expect_updated:
        file_path = WORKSPACE_ROOT / rel_path
        if not file_path.exists():
            errors.append(f"--expect-updated file not found: {rel_path}")
            continue
        content = file_path.read_text(encoding="utf-8")
        if len(content.strip()) < 10:
            errors.append(f"--expect-updated file is empty or too short: {rel_path}")

    # Check generated files not manually edited
    generated_files = policy.get("generated_files", [])
    for rel_path in generated_files:
        file_path = WORKSPACE_ROOT / rel_path
        if not file_path.exists():
            errors.append(f"Generated file missing: {rel_path}")
            continue
        content = file_path.read_text(encoding="utf-8")
        if "<!-- GENERATED" not in content and policy.get("generated_files_strict", False):
            warnings.append(
                f"Generated file '{rel_path}' may have been manually edited. "
                f"Use scripts/generate_handoff.py to update it."
            )

    # Parse sessions and validate Session ID chain
    log_path = WORKSPACE_ROOT / "docs" / "RESEARCH_LOG.md"
    sessions, parse_errors = parse_sessions(log_path, policy)
    errors.extend(parse_errors)

    # Rule 1: Every session must have a Change Plan with matching Session ID
    for s in sessions:
        cp = s["change_plan"]
        if not cp["present"]:
            errors.append(
                f"Session '{s['session_id']}' (date {s['date']}) is missing a Change Plan. "
                f"Every session must have a Change Plan section."
            )
        elif not cp["session_id_match"]:
            errors.append(
                f"Session '{s['session_id']}' Change Plan has mismatched session_id reference. "
                f"Change Plan session_id must match the block header."
            )
        elif not (cp["has_why"] and cp["has_expected"]):
            warnings.append(
                f"Session '{s['session_id']}' Change Plan is missing required fields "
                f"(Why or Expected Outcome)."
            )

    # Rule 2: Every Change Plan should have a Session Close with matching Session ID
    plans_without_close = [s for s in sessions if not s["session_close"]["present"]]
    if plans_without_close:
        for s in plans_without_close:
            warnings.append(
                f"Session '{s['session_id']}' (date {s['date']}) has Change Plan "
                f"but no Session Close. Add a Session Close entry before finalize."
            )

    # Rule 3: Session Close must have matching Session ID
    for s in sessions:
        sc = s["session_close"]
        if sc["present"] and not sc["session_id_match"]:
            warnings.append(
                f"Session '{s['session_id']}' Session Close has mismatched session_id reference. "
                f"Session Close session_id must match the block header."
            )
        elif sc["present"] and not sc["has_verdict"]:
            warnings.append(
                f"Session '{s['session_id']}' Session Close is missing a Verdict."
            )

    # Rule 4: Session Close without Change Plan (orphan close)
    for s in sessions:
        cp = s["change_plan"]
        sc = s["session_close"]
        if sc["present"] and not cp["present"]:
            errors.append(
                f"Session '{s['session_id']}' has a Session Close but no Change Plan. "
                f"A Session Close must close an existing Change Plan."
            )

    # Session ID duplicates
    seen_ids = set()
    for s in sessions:
        if s["session_id"] in seen_ids:
            errors.append(f"Duplicate Session ID '{s['session_id']}' found in log.")
        seen_ids.add(s["session_id"])

    # Rule 5: Spec consistency check
    spec_errors, spec_warnings = check_spec_consistency(policy, sessions)
    errors.extend(spec_errors)
    warnings.extend(spec_warnings)

    return errors, warnings


def check_commit(policy: dict) -> tuple:
    """Phase 4: Commit — verify staged files have log coverage."""
    errors = []
    warnings = []

    staged, modified, untracked = get_git_status()

    if not staged:
        warnings.append("commit validation found no staged research-related paths.")
        return errors, warnings

    research_patterns = policy.get("research_tracked_patterns", [])
    research_staged = []

    for f in staged:
        for pattern in research_patterns:
            if pattern.endswith("/**"):
                prefix = pattern[:-3]
                if prefix in f:
                    research_staged.append(f)
                    break
            elif pattern.endswith("/*"):
                prefix = pattern[:-2]
                dir_path = "/".join(f.split("/")[:-1])
                if dir_path == prefix or f.startswith(prefix):
                    research_staged.append(f)
                    break
            else:
                if pattern in f or f.endswith(pattern):
                    research_staged.append(f)
                    break

    research_staged = list(set(research_staged))

    if not research_staged:
        warnings.append("commit validation found no staged research-related paths.")
    else:
        log_path = WORKSPACE_ROOT / "docs" / "RESEARCH_LOG.md"
        if log_path.exists():
            log_content = log_path.read_text(encoding="utf-8")
            for f in research_staged:
                filename = f.split("/")[-1]
                if filename not in log_content and "/" + filename not in log_content:
                    warnings.append(
                        f"File '{filename}' is staged but has no corresponding entry in "
                        f"docs/RESEARCH_LOG.md. Write a Change Plan before committing."
                    )

    # Rule 6: Spec consistency on commit
    spec_errors, spec_warnings = check_commit_spec_coverage(policy, staged)
    errors.extend(spec_errors)
    warnings.extend(spec_warnings)

    # Rule 7: Layer 2 boundary enforcement
    layer_errors, layer_warnings = check_layer_boundaries(policy, staged)
    errors.extend(layer_errors)
    warnings.extend(layer_warnings)

    return errors, warnings


def run_phase(phase: str, expect_updated: list) -> bool:
    """Run the requested validation phase."""
    policy = load_policy()

    if phase == "bootstrap":
        errors, warnings = check_bootstrap(policy)
    elif phase == "finalize":
        errors, warnings = check_finalize(policy, expect_updated)
    elif phase == "commit":
        errors, warnings = check_commit(policy)
    else:
        print(f"Unknown phase: {phase}")
        return False

    print(f"phase: {phase}")
    print(f"status: {'FAIL' if errors else 'PASS'}")

    if errors:
        print("errors:")
        for e in errors:
            print(f"  - {e}")
    if warnings:
        print("warnings:")
        for w in warnings:
            print(f"  - {w}")

    # Session summary for finalize
    if phase == "finalize":
        log_path = WORKSPACE_ROOT / "docs" / "RESEARCH_LOG.md"
        sessions, _ = parse_sessions(log_path, policy)
        if sessions:
            print("sessions_found:")
            for s in sessions:
                cp = s["change_plan"]
                sc = s["session_close"]
                status = "complete" if sc["present"] else "pending_close"
                print(
                    f"  - session_id={s['session_id']} "
                    f"date={s['date']} "
                    f"status={status}"
                )

    print("required_read_order:")
    required = [
        "PILOT_README.md",
        "PILOT_POLICY.md",
        "docs/RESEARCH_HANDOFF.md",
        "docs/NEXT_ACTION.md",
        "docs/RESEARCH_LOG.md",
        "data/registries/experiment_registry.json",
        "data/registries/hypothesis_registry.json",
    ]
    for f in required:
        print(f"  - {f}")

    if phase == "commit":
        staged, _, _ = get_git_status()
        if staged:
            print("relevant_staged_paths:")
            for f in staged:
                print(f"  - {f}")

    return len(errors) == 0


def main():
    parser = argparse.ArgumentParser(description="AI Research Session Validator")
    parser.add_argument("--phase", required=True,
                        choices=["bootstrap", "finalize", "commit"],
                        help="Validation phase to run")
    parser.add_argument("--expect-updated", action="append", default=[],
                        help="Files that must have been updated before finalize")

    args = parser.parse_args()
    success = run_phase(args.phase, args.expect_updated)
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
