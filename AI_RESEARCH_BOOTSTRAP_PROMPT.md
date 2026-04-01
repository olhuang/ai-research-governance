# AI Research Pilot — Bootstrap Prompt

> This file is the **canonical pasteable kickoff prompt** for any AI model
> resuming or starting the research loop in this workspace.
> Copy the relevant sections into your AI session to get started.

---

## Step 1 — Immediate Actions

Run these commands **in order** when you first enter this workspace:

```powershell
cd ai-research-governance

# 1. Bootstrap — validates environment and shows current state
python scripts/validate_session.py --phase bootstrap

# 2. Generate handoff — updates RESEARCH_HANDOFF.md and NEXT_ACTION.md
python scripts/generate_handoff.py
```

---

## Step 2 — Read These Files in Order

After bootstrapping, read these files **in order** before making any changes:

```
1. docs/RESEARCH_HANDOFF.md    ← Current session status + immediate action
2. docs/NEXT_ACTION.md         ← What to do next
3. SPEC_INDEX.md              ← Spec map: implementation area → spec section
4. SPEC.md                    ← This workspace's own spec (architecture, components)
5. PILOT_POLICY.md             ← All mandatory rules (Layer 1/2, Phases, Spec)
6. docs/RESEARCH_LOG.md       ← Full decision history
7. data/registries/experiment_registry.json  ← Machine-readable experiment records
```

---

## Step 3 — Core Rules to Remember

### Rule 1: Plan Before Action

Before changing **anything** (config, code, strategy), write a Change Plan Entry:

```
docs/RESEARCH_LOG.md
  <!-- SESSION: {model_id}_{topic}_{YYYYMMDD}_{sequence} -->

  ## YYYY-MM-DD - [Short description]

  ### Change plan
  <!-- session_id: {model_id}_{topic}_{YYYYMMDD}_{sequence} -->
  - **Why**: ...
  - **What**: ...
  - **Spec affected**: none | SPEC_EN.md Section X
  - **Expected outcome**: ...

  ### Session close          ← after your work is done
  <!-- session_id: {model_id}_{topic}_{YYYYMMDD}_{sequence} -->
  - **What done**: ...
  - **Spec updates**: ...
  - **Verdict**: pass | fail | inconclusive
```

### Rule 2: Session ID Format

Every session has a unique ID: `{model_id}_{topic}_{YYYYMMDD}_{sequence}`

Examples:
```
minimax_overlay_v2_20260401_01    ← your first session on overlay v2
minimax_overlay_v2_20260401_02    ← your second session on overlay v2
claude_overlay_v2_20260401_03     ← another model took over
```

The Session Close uses the **same ID** as the Change Plan — even if a different model closed it.

### Rule 3: Generated Files — Do Not Edit Manually

These files are **auto-generated**. Do not edit them directly:

```
docs/RESEARCH_HANDOFF.md   → run python scripts/generate_handoff.py
docs/NEXT_ACTION.md        → run python scripts/generate_handoff.py
ai-research-state.json    → run python scripts/generate_handoff.py
```

If you edit them manually, `finalize` will warn.

### Rule 4: Spec Consistency

If your Change Plan touches any of these files, you **must** document the spec impact:

**Spec-tracked files** (spec must be updated when these change):
- `config_v1.63.yaml`
- `app/builder/`
- `app/engines/`
- `app/dcb/`
- `app/auto_paper/strategies.py`

**Spec files** (the spec documents themselves):
- `SPEC_EN.md`
- `SPEC_LLM_PROMPTS.md`
- `SPEC_API_UI.md`

In your Change Plan → `Spec affected: SPEC_EN.md Section 8`
In your Session Close → `Spec updates: SPEC_EN.md Section 8 → updated trigger condition`

If you change spec-tracked files without spec documentation, `finalize` will warn.

### Rule 5: Layer 1 vs Layer 2

**Layer 1 (you can do automatically):**
- replay experiments
- Registry updates
- research-only tooling
- configuring research profiles

**Layer 2 (requires human approval):**
- modifying `app/builder/`, `app/engines/`, `app/dcb/`
- changing live/paper defaults
- promoting replay-only logic into canonical strategy behavior

---

## Step 4 — Session Workflow Commands

### Phase 1: Plan (before any change)
Write Change Plan in `docs/RESEARCH_LOG.md`

### Phase 2: Bootstrap (when entering)
```powershell
python scripts/validate_session.py --phase bootstrap
```

### Phase 3: Finalize (before leaving)
```powershell
# After your work is done and Session Close is written
python scripts/validate_session.py --phase finalize --expect-updated docs/RESEARCH_LOG.md

# If you also updated generated docs:
python scripts/generate_handoff.py
python scripts/validate_session.py --phase finalize --expect-updated docs/RESEARCH_LOG.md --expect-updated docs/RESEARCH_HANDOFF.md --expect-updated docs/NEXT_ACTION.md
```

### Phase 4: Commit
```powershell
python scripts/validate_session.py --phase commit
```

---

## Step 5 — If Session Was Interrupted (Handoff Scenario)

If the previous model left mid-session, look at `docs/RESEARCH_HANDOFF.md`:

```
## Session Resume Status

⚠️ Status: incomplete_session

Pending session IDs: [minimax_overlay_v2_20260401_01]

Immediate action required:
  1. Review git diff
  2. Write Session Close for: minimax_overlay_v2_20260401_01
  3. python generate_handoff.py
  4. finalize
  5. git add + git commit
```

Then complete the interrupted session before starting new work.

---

## Quick Reference Card

```
BOOTSTRAP     python scripts/validate_session.py --phase bootstrap
FINALIZE      python scripts/validate_session.py --phase finalize --expect-updated docs/RESEARCH_LOG.md
COMMIT        python scripts/validate_session.py --phase commit
GENERATE      python scripts/generate_handoff.py
QUERY         python scripts/query_registry.py --list
               python scripts/query_registry.py --family my_family
               python scripts/query_registry.py --summary
```

---

## Key Files in This Workspace

| File | Purpose |
|------|---------|
| `SPEC.md` | **This workspace's own spec** — architecture, components, data models |
| `SPEC_INDEX.md` | Maps implementation areas to spec sections — **read before changing anything** |
| `PILOT_POLICY.md` | Full policy — all rules |
| `AI_RESEARCH_POLICY.json` | Machine-readable policy config |
| `docs/RESEARCH_LOG.md` | Decision history (Change Plan + Session Close) |
| `docs/RESEARCH_HANDOFF.md` | Current state (auto-generated) |
| `docs/NEXT_ACTION.md` | Next step (auto-generated) |
| `data/registries/experiment_registry.json` | Experiment records |
| `data/registries/hypothesis_registry.json` | Hypothesis records |
| `AI_RESEARCH_STATE.json` | Machine-readable state (auto-generated) |
| `AI_RESEARCH_BOOTSTRAP_PROMPT.md` | This file — AI model kickoff prompt |
