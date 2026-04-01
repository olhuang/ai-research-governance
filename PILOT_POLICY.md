# PILOT_POLICY.md — AI Research 治理政策（濃縮版 Pilot）

## 目的

本文件定義 AI Research 工作區的強制治理規則。
所有 AI model 在此 workspace 內進行研究變更時必須遵守。

---

## Mandatory Read Order

任何 AI model 進場時必須按順序閱讀：
1. `PILOT_README.md` — 快速總覽
2. `SPEC.md` — 本工作區的完整規格（架構、組件、數據模型）
3. `SPEC_INDEX.md` — 實作區域到 spec 章節的映射
4. `PILOT_POLICY.md` — 本文件
5. `docs/RESEARCH_HANDOFF.md` — 當前交接狀態
6. `docs/NEXT_ACTION.md` — 下一步
7. `docs/RESEARCH_LOG.md` — 研究決策歷史
8. `data/registries/experiment_registry.json` — 實驗 Registry
9. `data/registries/hypothesis_registry.json` — 假設 Registry

---

## 核心原則

**Plan-before-Action:** 每次變更之前必須先寫 Change Plan Entry 到 `RESEARCH_LOG.md`。
沒有 Change Plan 的變更是 policy 違規。

**Generated State Contract:**
- `RESEARCH_HANDOFF.md`、`NEXT_ACTION.md`、`ai-research-state.json` 是**生成文件**
- 只能通過 `scripts/generate_handoff.py` 更新
- 禁止直接手動編輯

**Artifact 分離:**
- 可再生大檔（輸出報告、debug bundle）→ git-ignored
- 研究結論（Registry、Log）→ git-tracked

---

## Session ID

Every research session is identified by a **Session ID** with this format:

```
{model_id}_{topic}_{YYYYMMDD}_{sequence}

Examples:
  minimax_overlay_v2_20260401_01    ← Model A's first session on overlay v2
  claude_overlay_v2_20260401_02    ← Model B's second session on overlay v2
  human_review_overlay_v2_20260401  ← Human's session
```

Rules:
- Every Change Plan Entry **must** have a `<!-- SESSION: xxx -->` header
- Every Session Close Entry **must** reference the same Session ID as its Change Plan
- A Session Close **cannot** close a Session ID that was never opened
- If a session spans multiple AI models (handoff mid-session), the closing model
  uses the **original Session ID** (set by the opening model), NOT a new one
- If a new AI model starts a genuinely new session, it uses a **new Session ID**

### Linked Sessions (Handoff Chain)

If Model B takes over mid-session from Model A:
```
<!-- SESSION: minimax_overlay_v2_20260401_01 -->   ← opened by Model A
## 2026-04-01 - Overlay v2 Phase 1

<!-- SESSION: minimax_overlay_v2_20260401_01 -->   ← same ID, Model B continues
## 2026-04-01 - Complete Model A's work (Model B接手)

### Session close
<!-- session_id: minimax_overlay_v2_20260401_01 -->
```

The `linked_to` field in `experiment_registry.json` records this chain.

---

## Session Workflow

### Phase 1 — Plan（變更前必做）

在 `docs/RESEARCH_LOG.md` 寫入 Change Plan Entry：

```markdown
<!-- SESSION: {model_id}_{topic}_{YYYYMMDD}_{sequence} -->

## YYYY-MM-DD - [簡短描述]

### Change plan
<!-- session_id: {session_id} -->
- **Why**: 動機 / 假設
- **What**: 具體改什麼（檔案、參數、模組）
- **Spec affected**: SPEC_EN.md Section X, SPEC_LLM_PROMPTS.md Section Y
- **Expected outcome**: 成功衡量標準
```

Session ID 命名：`{model_id}_{topic}_{YYYYMMDD}_{sequence}`。
同一個 session 的 Change Plan 和 Session Close 使用相同的 Session ID。

**Spec Consistency：** 如果 `What` 涉及以下任何檔案，**必須**在 Change Plan
的 `Spec affected` 欄位聲明受影響的 spec 章節：
- `config_v1.63.yaml` — 策略家族配置
- `app/builder/` — 核心 builder 邏輯
- `app/engines/` — 引擎邏輯
- `app/dcb/` — DCB 邏輯
- `app/auto_paper/strategies.py` — 策略邏輯
- `SPEC_EN.md` 等 spec 檔案本身

如果改了這些檔案但 Change Plan 沒有 `Spec affected` 欄位 → finalize 會 warning。

### Phase 2 — Bootstrap（進場時執行）

```powershell
python scripts/validate_session.py --phase bootstrap
```

### Phase 3 — Finalize（離場前執行）

Session Close Entry 必須引用與 Change Plan 相同的 Session ID：

```markdown
### Session close
<!-- session_id: {same_session_id_as_change_plan} -->
- **What done**: ...
- **Spec updates**: SPEC_EN.md Section X → 更新了具體內容
- **Actual outcome**: ...
- **Verdict**: pass | fail | inconclusive
```

**Spec Consistency：** 如果本次變更涉及 spec-tracked 檔案（見 Phase 1），
Session Close **必須**在 `Spec updates` 欄位記錄具體改了哪個 spec 的哪個章節。
只寫「updated spec」是不夠的，必須具體（例如：`SPEC_EN.md Section 8 → 更新了
Overlay v2 觸發條件`）。

如果改了 spec 檔案但 Session Close 沒有 `Spec updates` 記錄 → finalize 會 warning。

```powershell
python scripts/validate_session.py --phase finalize --expect-updated docs/RESEARCH_LOG.md
```

如果還更新了 generated docs：
```powershell
python scripts/generate_handoff.py
python scripts/validate_session.py --phase finalize --expect-updated docs/RESEARCH_LOG.md --expect-updated docs/RESEARCH_HANDOFF.md --expect-updated docs/NEXT_ACTION.md
```

### Phase 4 — Commit（代碼 commit 前執行）

```powershell
python scripts/validate_session.py --phase commit
```

---

## Layer 分離

**Layer 1（可自動執行）:**
- replay 實驗
- Registry 更新
- 配置研究家族
- research-only tooling

**Layer 2（需人工審核）:**
- 核心 builder/engine 邏輯
- live/paper 預設參數
-  promotion 到 canonical 策略

---

## Artifact Git 追蹤規則

**Git-ignored（可再生）:**
- `data/outputs/` — 報告輸出
- `data/debug/` — debug bundle
- 任何 `.output.json` / `.debug.json`

**Git-tracked（權威來源）:**
- `PILOT_POLICY.md`
- `ai_research_policy.json`
- `docs/RESEARCH_LOG.md`
- `docs/RESEARCH_HANDOFF.md`
- `docs/NEXT_ACTION.md`
- `data/registries/experiment_registry.json`
- `data/registries/hypothesis_registry.json`
- `scripts/validate_session.py`
- `scripts/generate_handoff.py`
