# AI Research Pilot — 流程驗證 workspace

這是一個最小可行的 AI Research 治理流程 pilot。
用於驗證：Policy → Validator → Registry → Change Log 全鏈路是否可行。

---

## Start Here（新 AI model 進場第一步）

**複製以下指令貼進你的 AI session：**

```powershell
cd ai-research-governance
python scripts/validate_session.py --phase bootstrap
python scripts/generate_handoff.py
```

**然後閱讀：**
```
1. AI_RESEARCH_BOOTSTRAP_PROMPT.md  ← 完整自助引導（copy-paste 這個）
2. SPEC.md                         ← 本工作區的完整規格
3. SPEC_INDEX.md                  ← 實作區域 → spec 章節映射
4. docs/RESEARCH_HANDOFF.md       ← 當前狀態
5. PILOT_POLICY.md                 ← 完整政策規則
6. docs/RESEARCH_LOG.md            ← 決策歷史
```

---

## 流程總覽

```
Phase 1 (Plan)     → 寫 Change Plan Entry 到 RESEARCH_LOG.md
                    → 創建 experiment_registry entry

Phase 2 (Bootstrap)→ 運行 validate_session.py --phase bootstrap
                    → 檢查所有必要文件存在

Phase 3 (Finalize) → 運行 validate_session.py --phase finalize
                    → 檢查 Log 有更新 + generated files 未過期

Phase 4 (Commit)   → 運行 validate_session.py --phase commit
                    → 檢查 staged files 有對應的 Log entry
```

## 快速開始

```powershell
# 1. 進到 pilot 目錄
cd ai-research-governance

# 2. 第一次 Bootstrap（驗證環境）
python scripts/validate_session.py --phase bootstrap

# 3. Phase 1: 寫一個 Change Plan
#    編輯 docs/RESEARCH_LOG.md，加入新的 Change Plan Entry

# 4. Phase 3: Finalize
python scripts/validate_session.py --phase finalize --expect-updated docs/RESEARCH_LOG.md

# 5. Phase 4: Commit 檢查
python scripts/validate_session.py --phase commit
```

## 目錄結構

```
ai-research-governance/
├── PILOT_README.md           — 本文件
├── PILOT_POLICY.md           — 研究政策（濃縮版）
├── ai_research_policy.json   — 機器可讀政策配置
├── docs/
│   ├── RESEARCH_LOG.md       — 研究決策日誌（Change Plan + Session Close）
│   ├── RESEARCH_HANDOFF.md   — 交接文檔（自動生成）
│   ├── NEXT_ACTION.md       — 下一步（自動生成）
│   └── templates/
│       └── change_plan_template.md   — Change Plan 模板
├── data/
│   ├── logs/                 — (未來) structured log output
│   └── registries/
│       ├── experiment_registry.json  — 實驗結果 Registry
│       └── hypothesis_registry.json  — 假設 Registry
└── scripts/
    ├── validate_session.py   — 核心 session validator
    └── generate_handoff.py  — 狀態生成器
```

## 試驗案例

### 試驗 1：完整 session 流程
1. 執行 bootstrap
2. 在 RESEARCH_LOG.md 加入 Change Plan Entry
3. 執行 finalize（應該 PASS）
4. 在 RESEARCH_LOG.md 加入 Session Close Entry
5. 執行 finalize + commit

### 試驗 2：跳過 Change Plan（應被 validator 攔截）
1. 直接修改了代碼或配置
2. 執行 finalize → 應該 FAIL（因為沒有 Change Plan）

### 試驗 3：手動編輯生成文件（應被 validator 攔截）
1. 直接修改 RESEARCH_HANDOFF.md（generated file）
2. 執行 finalize → 應該 FAIL

### 試驗 4：Registry query
```powershell
python scripts/query_registry.py --list
python scripts/query_registry.py --family my_family
```

### 試驗 5：Spec Consistency — 改了 spec-tracked 檔案但沒有 Spec affected 聲明
1. 在 Change Plan 改了 `config_v1.63.yaml`，但沒有 `Spec affected` 欄位
2. 執行 finalize → 應該 WARNING

### 試驗 6：Spec Consistency — 改了 spec 檔案但沒有 Spec updates 記錄
1. 在 Change Plan 改了 `SPEC_EN.md`，Session Close 沒有 `Spec updates` 欄位
2. 執行 finalize → 應該 WARNING

### 試驗 7：Spec Consistency — Commit 時 staged 了 spec 但沒有 impl
1. 只 staged 了 `SPEC_EN.md`，沒有 impl 檔案
2. 執行 commit → 應該 WARNING

## Pilot 成功標準

- [x] bootstrap / finalize / commit 三個 phase 都能正常運行
- [ ] 跳過 Change Plan 能被 finalize 檢測到
- [ ] 手動編輯生成文件能被 finalize 檢測到
- [x] experiment_registry.json 可以被 query
- [ ] 可以在另一個乾淨目錄複製並重放流程
- [ ] 改了 spec-tracked 檔案但沒有 Spec affected → warning
- [ ] 改了 spec 檔案但沒有 Spec updates → warning
- [ ] staged 了 spec 但沒有 impl → warning

