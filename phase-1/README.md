# BRV0.1.0 Phase 1 Workspace

> 状态：Phase 1 工作区  
> 所属标准：BRV0.1.0  
> 父级计划：`BRV0.1.0-phase-1-implementation-plan.md`

---

## 1. 工作区目标

本目录用于承载 BRV0.1.0 第一阶段实施内容。

Phase 1 的目标不是接入所有真实工具，而是先跑通最小协议闭环：

```text
CompanyResearchContext
  ↓
Tool Registry
  ↓
ToolInputView
  ↓
Fake/Fixture Tool Runner
  ↓
ToolRunResult
  ↓
AdapterOutput
  ↓
Candidate / Evidence / Signal
  ↓
Entity Resolution
  ↓
Scoring
  ↓
Persistence
```

---

## 2. 当前阶段范围

Phase 1 计划覆盖：

```text
context.prepare
context.normalize_company
website.discovery
email.discovery_emailfinder
people.crosslinked
contact.email_pattern_generation
resolution.merge_candidates
scoring.company_person_contact_scores
persistence.write_candidates
persistence.write_final_results
```

---

## 3. 当前阶段暂不接入

```text
holehe
PhoneInfoga
google-maps-scraper
AI_Find_Customer
ai-company-researcher
OpenOutreach
linkedinscraper
awesome-b2b-leads
```

原因：Phase 1 先验证 BRV 协议和最小闭环，不让浏览器、AI 主脑、验证工具和真实外部依赖干扰底层标准落地。

---

## 4. 目录结构

```text
phase-1/
├─ README.md
├─ BRV0.1.0-phase-1-implementation-plan.md
├─ contracts/      # JSON schema / contract definitions
├─ registry/       # Tool Registry YAML files
├─ pipeline/       # DAG definitions
├─ samples/        # Fixture/sample companies and raw outputs
├─ src/            # Phase 1 Python implementation modules
├─ tests/          # TDD tests
└─ runs/           # Per-run output/log directories
```

---

## 5. 实施纪律

```text
1. TDD 优先：先写失败测试，再写实现。
2. Incremental slice：每次只做一个小任务。
3. 不直接修改 URL Manager 主项目。
4. 不写入真实 leads.db 业务数据。
5. 不真实登录任何平台。
6. 不调用付费 API。
7. 不使用 stealth browser。
8. 真实工具先后置，先用 fixture/fake runner 跑通协议。
```

---

## 6. 回滚方式

Phase 1 当前所有新增内容都限制在本目录内。

如需回滚：

```text
删除 BRV/phase-1/ 中除父级计划文档外的新增实现文件即可。
```

当前 Task A 仅建立工作区目录和 README，不影响 URL Manager 现有代码与数据。
