# SPEC.md — AI Research Pilot Specification

> This document is the **authoritative specification** for the AI Research Pilot
> workspace itself. It describes the system's architecture, components, data
> models, and design decisions.

**Version:** 1.0
**Status:** Active
**Last Updated:** 2026-04-01

---

## 1. Overview

The AI Research Pilot is a **minimal viable governance workspace** for validating
the full AI research loop: Plan → Bootstrap → Finalize → Commit, with Session ID
tracking, Spec Consistency enforcement, and machine-readable registries.

It is a **self-contained workspace** that can be copied to any location and used
to govern research without depending on the main Decision-Risk OS repository.

---

## 2. System Architecture

```
┌──────────────────────────────────────────────────────────────────┐
│  AI Research Pilot Workspace                                       │
│                                                                   │
│  ┌─────────────┐    ┌──────────────────┐    ┌──────────────┐  │
│  │  Policy      │    │  Validator        │    │  Registry     │  │
│  │  Layer       │───▶│  (bootstrap/       │───▶│  (experiment_│  │
│  │  PILOT_POLICY│    │   finalize/commit) │    │   registry)  │  │
│  └─────────────┘    └──────────────────┘    └──────────────┘  │
│         │                     │                      │          │
│         ▼                     ▼                      ▼          │
│  ┌─────────────────────────────────────────────────────────┐    │
│  │  RESEARCH_LOG.md  (Session ID + Change Plan + Session Close)│    │
│  └─────────────────────────────────────────────────────────┘    │
│                              │                                     │
│                              ▼                                     │
│  ┌─────────────────────────────────────────────────────────┐    │
│  │  RESEARCH_HANDOFF.md / NEXT_ACTION.md (auto-generated)    │    │
│  └─────────────────────────────────────────────────────────┘    │
└──────────────────────────────────────────────────────────────────┘
```

---

## 3. Component Inventory

### 3.1 Policy Layer

| File | Type | Purpose |
|------|------|---------|
| `PILOT_POLICY.md` | Markdown | Human-readable policy — mandatory rules, Layer 1/2 separation, session workflow |
| `ai_research_policy.json` | JSON | Machine-readable policy config — file patterns, validator settings, spec enforcement |
| `SPEC_INDEX.md` | Markdown | Maps implementation areas to spec sections |

### 3.2 Validator

| File | Type | Purpose |
|------|------|---------|
| `scripts/validate_session.py` | Python | Core validator — bootstrap / finalize / commit phases |

**Bootstrap checks:**
- All required files exist
- `SPEC_INDEX.md` exists (if spec enforcement is on)
- Worktree is clean

**Finalize checks (Rules 1-5):**
- Rule 1: Every session has a Change Plan with matching Session ID
- Rule 2: Every Change Plan has a Session Close
- Rule 3: Session Close has matching Session ID
- Rule 4: Session Close has a Verdict
- Rule 5: Session Close without Change Plan → orphan error
- Session ID duplicates → error
- Spec consistency (if enforcement enabled)

**Commit checks (Rules A-B):**
- Staged files have corresponding log entries
- Spec consistency on commit (if enforcement enabled)

### 3.3 Handoff Generator

| File | Type | Purpose |
|------|------|---------|
| `scripts/generate_handoff.py` | Python | Generates `RESEARCH_HANDOFF.md`, `NEXT_ACTION.md`, `ai-research-state.json` |

**Generates:**
- `ai-research-state.json` — machine-readable state with session resume status
- `docs/RESEARCH_HANDOFF.md` — human-readable handoff with Session Resume Status block
- `docs/NEXT_ACTION.md` — next action summary

**Session Resume Status values:**
- `clean` — working tree clean, all sessions closed
- `pending_close` — Change Plans exist without Session Close
- `staged_uncommitted` — files staged but not committed
- `working_tree_dirty` — uncommitted changes exist
- `incomplete_session` — uncommitted changes + pending closes (most severe)

### 3.4 Registry

| File | Type | Purpose |
|------|------|---------|
| `data/registries/experiment_registry.json` | JSON | Experiment records — one entry per completed session |
| `data/registries/hypothesis_registry.json` | JSON | Hypothesis tracking — linked to experiments |

**experiment_registry.json schema:**
```json
{
  "version": "1.1",
  "workspace": "ai-research-governance",
  "experiments": [{
    "experiment_id": "pilot_init_2026_04_01",
    "session_id": "minimax_pilot_init_20260401_01",
    "family": "governance_pilot",
    "title": "...",
    "what_changed": "...",
    "key_findings": "...",
    "verdict": "pass",
    "status": "complete",
    "linked_to": null,
    "created_by": "minimax",
    "created_at": "ISO8601",
    "next_action": "..."
  }]
}
```

### 3.5 Log

| File | Type | Purpose |
|------|------|---------|
| `docs/RESEARCH_LOG.md` | Markdown | Canonical decision history — Change Plan + Session Close per session |

**Entry format:**
```markdown
<!-- SESSION: {model_id}_{topic}_{YYYYMMDD}_{sequence} -->

## YYYY-MM-DD - [Title]

### Change plan
<!-- session_id: {session_id} -->
- **Why**: ...
- **What**: ...
- **Spec affected**: ...
- **Expected outcome**: ...

### Session close
<!-- session_id: {session_id} -->
- **What done**: ...
- **Spec updates**: ...
- **Actual outcome**: ...
- **Verdict**: `pass` | `fail` | `inconclusive`
```

### 3.6 Bootstrap Prompt

| File | Type | Purpose |
|------|------|---------|
| `AI_RESEARCH_BOOTSTRAP_PROMPT.md` | Markdown | Copy-paste kickstart prompt for incoming AI model |

---

## 4. Session Workflow

### Phase 1 — Plan (before any change)

1. AI model reads `SPEC_INDEX.md` to find relevant spec sections
2. AI model writes in `RESEARCH_LOG.md`:
   - `<!-- SESSION: {id} -->` header
   - `### Change plan` with Why / What / Spec affected / Expected outcome
3. If experiment: add entry to `experiment_registry.json`

### Phase 2 — Bootstrap (on entry)

```powershell
python scripts/validate_session.py --phase bootstrap
```

Validates: required files exist, SPEC_INDEX exists, worktree clean.

### Phase 3 — Finalize (before exit)

```powershell
python scripts/validate_session.py --phase finalize --expect-updated docs/RESEARCH_LOG.md
```

Validates: Log updated, generated files not manually edited, Session ID chain intact,
spec consistency enforced.

### Phase 4 — Commit

```powershell
python scripts/validate_session.py --phase commit
```

Validates: staged files have log coverage, spec changes paired with implementation.

---

## 5. Session ID System

**Format:** `{model_id}_{topic}_{YYYYMMDD}_{sequence}`

**Rules:**
- Every Change Plan and Session Close pair shares one Session ID
- Session Close uses the **same** Session ID as the Change Plan it closes
- If a different model closes a session, they reuse the **original** Session ID
- If a model starts a new session, they generate a **new** Session ID
- Session IDs are unique — duplicates are an error

**Example chain:**
```
minimax_overlay_v2_20260401_01  ← Model A opened
minimax_overlay_v2_20260401_02  ← Model A continued (new session)
claude_overlay_v2_20260401_03   ← Model B took over (new session, closes 02's work)
```

---

## 6. Spec Consistency Enforcement

**Tracked implementation patterns:**
- `config_v1.63.yaml`
- `app/builder/**/*.py`
- `app/engines/**/*.py`
- `app/dcb/**/*.py`
- `app/auto_paper/strategies.py`
- `app/orchestrator.py`

**Spec files:**
- `SPEC.md` — this workspace's own spec
- `SPEC_INDEX.md` — maps implementation areas to spec sections

**Enforcement rules:**

| Phase | Rule | Condition | Severity |
|-------|------|-----------|----------|
| finalize | Rule 5 | Impl changed, no `Spec affected` in Change Plan | warning |
| finalize | Rule 6 | Spec file changed, no `Spec updates` in Session Close | warning |
| commit | Rule 7 | Spec file staged, no impl file staged | warning |
| commit | Rule 8 | Impl (spec-tracked) staged, no spec file staged | warning |

---

## 7. Layer 1 vs Layer 2 Separation

**Layer 1 (AI can do automatically):**
- Replay experiments
- Registry updates
- Research-only tooling
- Configuring research profiles

**Layer 2 (requires human approval):**
- Modifying `app/builder/`, `app/engines/`, `app/dcb/`
- Changing live/paper defaults
- Promoting replay-only logic into canonical strategy

**Enforcement:** Layer 2 boundaries are enforced by `validate_session.py` at commit phase. If AI stages a Layer 2 file without human approval, commit fails with an error.

---

## 8. Artifact Separation

**Git-ignored (regenerable):**
- `data/outputs/`
- `data/debug/`
- `*.output.json`, `*.debug.json`

**Git-tracked (authoritative):**
- All policy, log, registry, script, and spec files
- `AI_RESEARCH_STATE.json`

---

## 9. Data Flow

```
Research Decision
       │
       ▼
Change Plan written in RESEARCH_LOG.md
       │  (Session ID assigned)
       ▼
Implementation changes (code/config/docs)
       │
       ▼
Session Close written (same Session ID)
       │
       ▼
python generate_handoff.py
       │
       ├─▶ RESEARCH_HANDOFF.md (Session Resume Status)
       ├─▶ NEXT_ACTION.md
       └─▶ ai-research-state.json (with session_resume_status)
       │
       ▼
python validate_session.py --phase finalize
       │
       ▼
git add + git commit
       │
       ▼
experiment_registry.json updated (by AI model)
```

---

## 10. Generated Files Contract

These files are **auto-generated only**. Do not edit them manually:

| File | Generator |
|------|-----------|
| `docs/RESEARCH_HANDOFF.md` | `generate_handoff.py` |
| `docs/NEXT_ACTION.md` | `generate_handoff.py` |
| `ai-research-state.json` | `generate_handoff.py` |

To update them: run `python scripts/generate_handoff.py`

---

## 11. Bootstrap Prompt Flow

```
New AI model enters workspace
       │
       ▼
Step 1: Run bootstrap + generate_handoff
       │
       ▼
Step 2: Read files in order:
         1. RESEARCH_HANDOFF.md (current state)
         2. NEXT_ACTION.md (next step)
         3. SPEC_INDEX.md (spec map)
         4. PILOT_POLICY.md (full rules)
         5. RESEARCH_LOG.md (history)
         6. experiment_registry.json
       │
       ▼
Step 3: Know the core rules:
         - Plan Before Action
         - Session ID format
         - Generated Files contract
         - Spec Consistency
         - Layer 1/2 separation
       │
       ▼
Step 4: Start session workflow
       │
       ▼
Step 5 (if interrupted): Check Session Resume Status in RESEARCH_HANDOFF.md
```

---

## 12. File Manifest

```
ai-research-governance/
├── SPEC.md                              ← This file (governance spec)
├── SPEC_INDEX.md                        ← Implementation → spec section map
├── PILOT_POLICY.md                      ← Human-readable policy
├── PILOT_README.md                      ← Entry hall / quick overview
├── AI_RESEARCH_BOOTSTRAP_PROMPT.md      ← AI model kickoff prompt
├── ai_research_policy.json              ← Machine-readable policy config
├── ai-research-state.json               ← Auto-generated state
├── .gitignore
├── docs/
│   ├── RESEARCH_LOG.md                  ← Decision history
│   ├── RESEARCH_HANDOFF.md             ← Auto-generated handoff
│   ├── NEXT_ACTION.md                  ← Auto-generated next step
│   └── templates/
│       └── change_plan_template.md
├── data/registries/
│   ├── experiment_registry.json         ← Experiment records
│   └── hypothesis_registry.json         ← Hypothesis records
└── scripts/
    ├── validate_session.py             ← Validator
    ├── generate_handoff.py            ← Handoff/state generator
    └── query_registry.py               ← Registry query tool
```

---

## 13. Design Decisions

### Why Markdown for logs instead of JSON?

Logs are human-editable and human-readable. JSON is used for machine-readable
registries (`experiment_registry.json`). The log is the canonical human record;
registries are derived from it.

### Why `<!-- SESSION: xxx -->` instead of YAML frontmatter?

Keeps the format compatible with standard Markdown parsers and git diffs.
YAML frontmatter would require a YAML parser per entry.

### Why not enforce spec consistency as errors instead of warnings?

Spec enforcement as errors would be too strict for a pilot. Some implementation
changes (bug fixes, refactoring) legitimately don't require spec updates.
Warnings allow human review without blocking the session.

### Why Session Resume Status instead of just checking git status?

Git status tells you *what* changed, not *what to do about it*. Session Resume
Status provides a human-readable diagnosis and specific action steps for the
next model to take.

### Why separate SPEC_INDEX.md from the spec files themselves?

SPEC_INDEX.md is the **map**; the spec files are the **territory**.
The index can be created before spec files exist (new project), and can be
updated without modifying spec content.
