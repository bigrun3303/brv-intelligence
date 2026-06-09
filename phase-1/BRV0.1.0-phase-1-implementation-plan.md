# BRV0.1.0 Phase 1 实施计划

> 状态：第一阶段实施计划 / 待执行  
> 所属标准：BRV0.1.0  
> 父级文档：`../BRV0.1.0-tool-integration-matrix-and-pipeline-dag.md`  
> 输出目录：`BRV/phase-1/`  
> 当前目标：把 BRV0.1.0 从“标准文档”推进到“最小可执行闭环”的工程计划。

---

## 0. 阶段定位

Phase 1 不追求完整情报引擎，不接入所有工具，不做 AI 主脑，不做复杂 UI。

Phase 1 只验证一件事：

```text
BRV0.1.0 的底层协议是否能在最小闭环中成立。
```

最小闭环是：

```text
输入公司资料
  ↓
生成 CompanyResearchContext
  ↓
根据 Tool Registry 生成 ToolInputView
  ↓
运行最少 2-3 个节点
  ↓
得到 ToolRunResult
  ↓
AdapterOutput 标准化
  ↓
生成 Candidate / Evidence / Signal
  ↓
写入 staging 表或等价文件
  ↓
生成 final resolved result 的最小版本
  ↓
可在日志/报告中看到每一步结果
```

---

## 1. Phase 1 范围

## 1.1 本阶段接入对象

Phase 1 只覆盖以下节点：

```text
STAGE_0_CONTEXT_PREPARE
  context.prepare
  context.normalize_company

STAGE_1_BASE_DISCOVERY
  website.discovery
  email.discovery_emailfinder

STAGE_4_PEOPLE_DISCOVERY
  people.crosslinked

STAGE_5_CONTACT_DISCOVERY
  contact.email_pattern_generation

STAGE_7_ENTITY_RESOLUTION
  resolution.merge_candidates

STAGE_8_SCORING
  scoring.company_person_contact_scores

STAGE_9_PERSISTENCE
  persistence.write_candidates
  persistence.write_final_results
```

## 1.2 本阶段暂不接入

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

原因：

```text
1. Phase 1 目标是协议闭环，不是效果最大化。
2. 先避免浏览器、AI API、验证工具、复杂外部依赖带来的噪声。
3. 先确认 Context / Registry / Runner / Adapter / Candidate / Evidence / DAG / Persistence 能跑通。
```

---

## 2. Phase 1 架构目标

## 2.1 最小架构

```text
BRV Phase 1 Workspace
├─ contracts/              # BRV 数据契约
├─ registry/               # 工具注册配置
├─ pipeline/               # DAG 节点定义
├─ adapters/               # 工具 adapter 协议实现位置
├─ runners/                # Tool Runner 协议实现位置
├─ persistence/            # staging / final 写入协议
├─ tests/                  # TDD 测试
├─ samples/                # 10 个测试样本
└─ runs/                   # 每次运行输出目录
```

## 2.2 Phase 1 的判断标准

完成后应该能回答：

```text
1. 一个 lead 如何变成 CompanyResearchContext？
2. 一个工具如何通过 Tool Registry 注册？
3. 一个工具如何只拿 ToolInputView，而不是完整 Context？
4. 一个工具运行后如何生成 ToolRunResult？
5. 一个 Adapter 如何生成 AdapterOutput？
6. 一个邮箱/人名/证据如何变成 Candidate / Evidence？
7. 多个 Candidate 如何初步合并？
8. 候选和最终结果如何分开入库？
9. 失败、跳过、空结果如何记录？
```

---

## 3. Phase 1 文件结构计划

> 这些是后续执行时建议创建的文件路径。当前文档本身不要求一次性创建所有实现文件。

```text
BRV/phase-1/
├─ README.md
├─ BRV0.1.0-phase-1-implementation-plan.md
├─ contracts/
│  ├─ context.schema.json
│  ├─ tool-registry.schema.json
│  ├─ tool-run-result.schema.json
│  ├─ adapter-output.schema.json
│  ├─ entity-candidate.schema.json
│  └─ evidence.schema.json
├─ registry/
│  ├─ website_builtin.yaml
│  ├─ emailfinder.yaml
│  └─ crosslinked.yaml
├─ pipeline/
│  └─ phase1-dag.yaml
├─ samples/
│  ├─ sample-companies.json
│  └─ README.md
├─ src/
│  ├─ brv_context.py
│  ├─ brv_registry.py
│  ├─ brv_runner.py
│  ├─ brv_adapter.py
│  ├─ brv_entities.py
│  ├─ brv_pipeline.py
│  └─ brv_persistence.py
└─ tests/
   ├─ test_context_contract.py
   ├─ test_registry_contract.py
   ├─ test_adapter_output_contract.py
   ├─ test_entity_candidate_contract.py
   ├─ test_phase1_dag.py
   └─ test_phase1_minimal_flow.py
```

---

## 4. 中型任务拆解

# Task A：建立 Phase 1 Workspace

## 目标

创建 BRV Phase 1 的独立工作目录，使所有后续文件都位于：

```text
BRV/phase-1/
```

## 小任务

```text
A1. 创建 phase-1 目录
A2. 创建 README.md
A3. 创建 contracts / registry / pipeline / samples / src / tests / runs 目录
A4. README 写明 Phase 1 范围、暂不接入对象、执行边界
A5. 验证目录结构完整
```

## 验收

```text
BRV/phase-1/README.md 存在
BRV/phase-1/contracts/ 存在
BRV/phase-1/registry/ 存在
BRV/phase-1/pipeline/ 存在
BRV/phase-1/src/ 存在
BRV/phase-1/tests/ 存在
```

---

# Task B：定义 Contract Schema

## 目标

把 BRV0.1.0 中最关键的 6 个协议落成 schema 文件。

## 小任务

```text
B1. 写 context.schema.json
B2. 写 tool-registry.schema.json
B3. 写 tool-run-result.schema.json
B4. 写 adapter-output.schema.json
B5. 写 entity-candidate.schema.json
B6. 写 evidence.schema.json
B7. 写 schema fixture 测试，验证合法样例通过、非法样例失败
```

## TDD 验收

每个 schema 至少覆盖：

```text
合法最小样例 PASS
缺少必填字段 FAIL
枚举值错误 FAIL
额外危险字段按策略处理
```

## 设计要求

```text
JSON 字段使用 camelCase
枚举值使用 UPPER_SNAKE_CASE
schemaVersion 必须为 BRV0.1.0
```

---

# Task C：定义 Tool Registry 三个第一批工具

## 目标

为 Phase 1 三个节点建立工具注册文件：

```text
website_builtin
emailfinder
crosslinked
```

## 小任务

```text
C1. 创建 registry/website_builtin.yaml
C2. 创建 registry/emailfinder.yaml
C3. 创建 registry/crosslinked.yaml
C4. 写 Registry Loader 测试
C5. 验证每个工具的 category / runner / requires / produces / constraints 完整
```

## 验收

```text
website_builtin produces COMPANY_CANDIDATE / EMAIL_CONTACT_CANDIDATE / PHONE_CONTACT_CANDIDATE / EVIDENCE
emailfinder requires company.domain
crosslinked requires company.name，company.domain 可选
所有工具 requiresLogin=false
所有工具 requiresPaidApi=false
所有工具 usesStealth=false
```

---

# Task D：定义 Phase 1 DAG

## 目标

将 Phase 1 节点以 DAG 配置形式固定下来。

## 小任务

```text
D1. 创建 pipeline/phase1-dag.yaml
D2. 定义 context.prepare
D3. 定义 context.normalize_company
D4. 定义 website.discovery
D5. 定义 email.discovery_emailfinder
D6. 定义 people.crosslinked
D7. 定义 contact.email_pattern_generation
D8. 定义 resolution.merge_candidates
D9. 定义 scoring.company_person_contact_scores
D10. 定义 persistence.write_candidates
D11. 定义 persistence.write_final_results
D12. 写 DAG 校验测试：无环、依赖存在、stage 顺序合法
```

## DAG 验收

```text
DAG 无环
所有 dependsOn 节点存在
所有 toolName 在 registry 中存在，internal 节点除外
Stage 顺序不倒流
verification 不在 Phase 1 出现
AI 主脑节点不在 Phase 1 出现
```

---

# Task E：实现最小 Context 与 ToolInputView 生成逻辑

## 目标

让 lead 输入可以变成 CompanyResearchContext，并为工具生成最小输入视图。

## 小任务

```text
E1. 写 Context 最小合法输入测试
E2. 实现 context.prepare
E3. 写 domain 提取测试
E4. 实现 context.normalize_company
E5. 写 CrossLinkedInputView 生成测试
E6. 写 EmailFinderInputView 生成测试
E7. 实现 ToolInputView 生成器
```

## 验收

```text
输入 website=https://abcsteel.com → domain=abcsteel.com
输入 company.name + domain → CrossLinkedInputView 可生成
输入 domain → EmailFinderInputView 可生成
缺少 company.name 时 CrossLinked 节点 SKIPPED + MISSING_INPUT
缺少 domain 时 EmailFinder 节点 SKIPPED + MISSING_INPUT
```

---

# Task F：实现最小 Runner 协议

## 目标

先不真实调用外部工具，用 fake runner / fixture runner 验证 Runner 协议。

## 原因

Phase 1 第一段不要被外部工具安装问题阻断。先验证协议闭环。

## 小任务

```text
F1. 写 ToolRunResult schema 测试
F2. 实现 FakeRunner：根据 toolName 返回 fixture raw output
F3. 实现 skipped ToolRunResult
F4. 实现 failed ToolRunResult
F5. 实现 timeout ToolRunResult 的结构，不必真的 sleep 超时
```

## 验收

```text
成功工具返回 SUCCESS
缺输入工具返回 SKIPPED + MISSING_INPUT
fake parse 失败返回 FAILED + PARSE_ERROR
ToolRunResult 一定包含 runId / nodeId / toolName / status
```

---

# Task G：实现最小 Adapter 协议

## 目标

为三个 Phase 1 工具建立 adapter 输出标准。

## 小任务

```text
G1. 写 website AdapterOutput RED 测试
G2. 实现 website adapter fixture parser
G3. 写 EmailFinder AdapterOutput RED 测试
G4. 实现 EmailFinder adapter fixture parser
G5. 写 CrossLinked AdapterOutput RED 测试
G6. 实现 CrossLinked adapter fixture parser
G7. 验证 AdapterOutput schema
```

## 验收

```text
website adapter 输出 CompanyCandidate + ContactCandidate + Evidence
emailfinder adapter 输出 EmailContactCandidate + EmailPattern + Evidence
crosslinked adapter 输出 PersonCandidate + EmailPattern + Evidence
Adapter 不输出 finalScore
Adapter 不输出 resolvedEntityKey
Adapter 不输出 sourceType=HUMAN
```

---

# Task H：实现最小 Entity Resolution

## 目标

把多个 Candidate 合并为最小 resolved result。

## 小任务

```text
H1. 写 email 完全相同合并测试
H2. 写 domain 相同公司合并测试
H3. 写 person normalizedName + companyDomain 合并测试
H4. 实现 merge_candidates
H5. 回填 resolvedEntityKey
```

## 验收

```text
同一 email 只形成一个 ResolvedContact
同一 domain 只形成一个 ResolvedCompany
同一 normalizedName + companyDomain 只形成一个 ResolvedPerson
Evidence 能通过 provisionalEntityKey 关联到 resolvedEntityKey
```

---

# Task I：实现最小 Scoring

## 目标

先做最小可解释评分，不追求业务最优。

## 小任务

```text
I1. 写 company score 基础测试
I2. 写 person title score 基础测试
I3. 写 contact status score 基础测试
I4. 实现 scoring helper
I5. 输出 recommendation
```

## 验收

```text
Procurement Manager 分数高于 Sales Manager
generic email 低于 person candidate email
有 evidence 的 candidate 高于无 evidence candidate
score 输出不覆盖 Candidate，只生成 Score/Recommendation
```

---

# Task J：实现最小 Persistence

## 目标

把候选和最终结果分开写入。

## 小任务

```text
J1. 定义 staging 写入结构
J2. 写 source_runs 写入测试
J3. 写 candidate_entities 写入测试
J4. 写 evidence 写入测试
J5. 写 final people/contacts 写入测试
J6. 验证 HUMAN source 不被自动覆盖
```

## 验收

```text
每个 ToolRunResult 都写 source_runs
每个 AdapterOutput 都写 candidate_entities/evidence
Entity Resolution 后写 final entities
sourceType=HUMAN 的记录不被 AUTOMATED 覆盖
```

---

# Task K：Phase 1 最小闭环 E2E

## 目标

用 fixture 数据跑通完整最小闭环。

## 小任务

```text
K1. 准备 sample company fixture
K2. 准备 website raw output fixture
K3. 准备 emailfinder raw output fixture
K4. 准备 crosslinked raw output fixture
K5. 跑 Phase 1 DAG
K6. 验证输出 source_runs / candidates / evidence / final entities
K7. 生成 run summary report
```

## E2E 验收

```text
给定 ABC Building Materials LLC + abcsteel.com
最终至少生成：
- 1 个 ResolvedCompany
- 1 个 ResolvedPerson
- 1 个 ResolvedContact
- 2 条以上 Evidence
- 3 条 source_runs
- 1 个 Recommendation
```

---

## 5. Phase 1 样本设计

Phase 1 先不跑真实工具，但需要准备样本结构。

```json
{
  "sampleId": "sample_001",
  "companyName": "ABC Building Materials LLC",
  "website": "https://abcsteel.com",
  "domain": "abcsteel.com",
  "country": "UAE",
  "countryCode": "AE",
  "productContext": "GI Coil / Rebar / Steel Pipe",
  "expectedNotes": "Should behave like a steel/building materials distributor fixture."
}
```

样本类别：

```text
3 个中东钢材/建材经销商 fixture
2 个非洲进口商 fixture
2 个东南亚建材公司 fixture
1 个南美钢材贸易商 fixture
1 个明显噪声供应商 fixture
1 个印度/美国排除样本 fixture
```

---

## 6. 第一阶段不变量

Phase 1 必须保持这些不变量：

```text
1. 不真实登录任何平台
2. 不调用付费 API
3. 不使用 stealth browser
4. 不把 adapter 输出直接当 final result
5. 不覆盖 sourceType=HUMAN 数据
6. 每个节点都产生 ToolRunResult
7. 失败、跳过、空结果都可见
8. Candidate / Evidence / Signal 分离
9. Entity Resolution 只在专门节点发生
10. Scoring 只消费 resolved entities，不消费 raw output
```

---

## 7. 建议执行顺序

严格顺序：

```text
A. Workspace
B. Contract Schema
C. Tool Registry
D. Phase 1 DAG
E. Context + ToolInputView
F. Fake Runner
G. Adapter Output
H. Entity Resolution
I. Scoring
J. Persistence
K. E2E Fixture Flow
```

不要跳过 schema 和 fake runner。  
不要一开始接真实 CrossLinked / EmailFinder。  
先把协议跑通，再把 fake runner 替换成真实 runner。

---

## 8. Phase 1 完成标准

Phase 1 完成后，应该满足：

```text
1. BRV/phase-1/ 有完整工作区结构
2. 6 个核心 contract schema 已定义
3. 3 个 Phase 1 工具 registry 已定义
4. Phase 1 DAG 已定义且无环
5. CompanyResearchContext 可生成
6. ToolInputView 可生成
7. FakeRunner 可生成 ToolRunResult
8. Adapter 可生成 AdapterOutput
9. Candidate / Evidence 可生成
10. Entity Resolution 可输出 resolved entities
11. Scoring 可输出 recommendation
12. Persistence 可区分 staging 与 final
13. E2E fixture 能跑通最小闭环
```

---

## 9. 回滚与安全

Phase 1 所有文件都应放在：

```text
BRV/phase-1/
```

不直接修改 URL Manager 主项目，不直接改 leads.db 真实业务数据。

如需回滚：

```text
删除 BRV/phase-1/ 即可回退 Phase 1 计划/工作区
```

如果后续进入真实接入阶段，再单独制定：

```text
URL Manager DB migration plan
Dashboard integration plan
Tool install plan
真实 runner 替换计划
```

---

## 10. 下一步

本计划完成后，下一步应执行：

```text
Task A：建立 Phase 1 Workspace
```

然后按 TDD 方式推进：

```text
先 schema 测试
再 contract schema
再 registry 测试
再 registry 配置
再 DAG 测试
再 DAG 配置
最后 fake E2E
```

推荐第一段实际实施目标：

```text
只完成 A-D：Workspace + Contract Schema + Tool Registry + Phase 1 DAG
```

这样可以先把“静态协议”落地，再进入 Runner / Adapter / E2E。
