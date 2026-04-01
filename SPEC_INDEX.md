# SPEC_INDEX.md

This file maps implementation areas to their corresponding spec sections.
It answers two questions:
1. **"Where is the spec for this area?"**
2. **"When I change X, which spec section should I update?"**

---

## Spec Documents

| Spec File | Purpose | Location |
|-----------|---------|----------|
| `SPEC.md` | **This workspace's own spec** — governance system architecture, components, data models | `./SPEC.md` |
| `SPEC_INDEX.md` | This file — maps implementation areas to spec sections | `./SPEC_INDEX.md` |

---

## Implementation → Spec Mapping

Use this table to fill in your Change Plan's `Spec affected` field.
Only files within this pilot workspace are listed. For other projects' specs,
see their respective workspaces.

| Implementation Area | Spec File | Relevant Sections |
|---------------------|-----------|-------------------|
| `scripts/validate_session.py` | SPEC.md | Section 3.2 (Validator), Section 6 (Spec Consistency), Section 7 (Layer Separation) |
| `scripts/generate_handoff.py` | SPEC.md | Section 3.3 (Handoff Generator), Section 9 (Data Flow) |
| `scripts/query_registry.py` | SPEC.md | Section 3.4 (Registry) |
| `AI_RESEARCH_BOOTSTRAP_PROMPT.md` | SPEC.md | Section 3.6 (Bootstrap Prompt), Section 11 (Bootstrap Prompt Flow) |
| `PILOT_POLICY.md` | SPEC.md | Section 4 (Session Workflow), Section 7 (Layer Separation) |
| `ai_research_policy.json` | SPEC.md | Section 3.1 (Policy Layer), Section 6 (Spec Consistency), Section 7 (Layer Separation) |
| `spec_tracked_patterns` (auto-discovered) | SPEC.md | Section 6 (Spec Consistency Enforcement) |
| `layer_boundaries` | SPEC.md | Section 7 (Layer 1 vs Layer 2 Separation) |
| `SPEC_INDEX.md` | SPEC.md | Section 3.1 (Policy Layer) |
| `SPEC.md` | SPEC.md | Section 1 (Overview), Section 12 (File Manifest) |
| `docs/RESEARCH_LOG.md` | SPEC.md | Section 3.5 (Log) |
| `docs/RESEARCH_HANDOFF.md` | SPEC.md | Section 3.3 (Handoff Generator), Section 10 (Generated Files) |
| `docs/NEXT_ACTION.md` | SPEC.md | Section 3.3 (Handoff Generator), Section 10 (Generated Files) |
| `data/registries/experiment_registry.json` | SPEC.md | Section 3.4 (Registry) |
| `data/registries/hypothesis_registry.json` | SPEC.md | Section 3.4 (Registry) |
| `ai-research-state.json` | SPEC.md | Section 3.3 (Handoff Generator), Section 10 (Generated Files) |

---

## How to Use This Index

### Before Making an Implementation Change

1. Find your change's **implementation area** in the table above
2. Note the **spec file** and **relevant sections**
3. Write in your Change Plan:
   ```
   - **Spec affected**: SPEC_EN.md Section 4 (Builder)
   ```

### After Completing Implementation

1. Update the **relevant spec section** in the spec file
2. Write in your Session Close:
   ```
   - **Spec updates**: SPEC_EN.md Section 4 → Updated Builder entry criteria
     to reflect new signal_valid_from_bid requirement
   ```

### If Your Change Has No Spec Impact

- Pure tooling, refactoring, bug fixes that don't change behavior → `Spec affected: none`
- Research-only changes that don't touch production logic → `Spec affected: none`

---

## Spec Update Checklist

When updating a spec section, ensure:

- [ ] Section number and title is cited in the update
- [ ] What changed (implementation) is stated
- [ ] Why it changed (rationale from Change Plan) is stated
- [ ] Implementation file(s) are listed
- [ ] Session ID of the triggering Change Plan is referenced

Example spec update (governance change):
```
## Section 3.2 — Validator

**Updated:** 2026-04-01
**Session:** minimax_governance_01_20260401
**What:** Added Rule 6 — spec consistency check on commit phase
**Why:** Prevent committing implementation changes without spec update record

Implementation files:
- `scripts/validate_session.py` — added `check_commit_spec_coverage()`
- `ai_research_policy.json` — added `spec_consistency.enforce_on_commit`
```

Example spec update (strategy change):
```
## Section 4 — Builder Entry Criteria

**Updated:** 2026-04-01
**Session:** minimax_overlay_v2_20260401_01
**What:** Added `signal_valid_from_bid` requirement to Builder entry
**Why:** Prevent stale signal entries in high-frequency replay scenarios

Implementation files:
- `app/builder/builder.py` — added `signal_valid_from_bid` check
- `config_v1.63.yaml` — added `signal_valid_from_bid: true` to profile defaults
```

---

## For New Projects

This pilot workspace is self-contained. When adapting it to a new project:

1. Create your own `SPEC.md` (this workspace's spec — governance architecture)
2. Create `SPEC_INDEX.md` mapping your implementation areas to your spec sections
3. Update `ai_research_policy.json` to reference your spec files
4. Update `scripts/validate_session.py` if you add new spec-tracked patterns
5. Each time you create a new implementation area, add it to `SPEC_INDEX.md`

---

## Spec Section Numbering Convention

Keep spec sections numbered consistently:
- Section 1: Overview / Architecture
- Section 2: Core invariants (DCB, Immutability)
- Section 3: Configuration
- Section 4: Builder / Signal Generation
- Section 5: Engines / Execution
- Section 6: Decision Logic
- Section 7: Risk Management
- Section 8: Strategy Families
- Section 9: Orchestration
- Section 10: Replay / Backtest / Profiles
- Section 11: Persistence / Stores
- Section 12: Paper Trading
- Section 13: LLM Integration (if applicable)
- Section 14: Research Loop
