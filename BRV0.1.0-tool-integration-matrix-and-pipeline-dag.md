# BRV0.1.0 工具接入矩阵 + Pipeline DAG 节点清单

> 状态：正式版 / 设计标准文档  
> 适用范围：BRV / URL Manager / Key Person Intelligence Engine / leads.db / Dashboard  
> 目标：把候选工具映射到 BRV0.1.0 底层协议，并定义标准化后的 Pipeline DAG 节点排列、并行、跳过、重试、合并、入库规则。

---

## 0. 文档定位

本文档不是实现代码，也不是工具安装说明。它用于回答：

```text
1. 每个工具在 BRV0.1.0 里属于什么能力类别？
2. 每个工具需要什么输入？
3. 每个工具产出什么标准化对象？
4. 每个工具应该在哪个 Pipeline Stage 运行？
5. 哪些工具可以并行，哪些工具必须等待前置结果？
6. 哪些条件下工具应该跳过、重试、降级或阻断？
7. 多工具结果如何进入候选池、证据池、信号池？
8. 最终如何合并、评分、入库、供 Dashboard 消费？
```

核心原则：

```text
工具 = 专科医生
Pipeline = 会诊流程
leads.db = 病历系统
Dashboard = 会诊报告界面
Scoring = 主治医生最终判断
```

BRV0.1.0 的目标不是做一个“工具集合”，而是构建一个统一的：

```text
公司关键人情报引擎
```

---

## 1. 设计边界

### 1.1 当前阶段做什么

本文档只定义设计标准：

```text
工具接入矩阵
Pipeline DAG 节点清单
节点依赖关系
节点跳过条件
重试规则
候选/证据/信号写入规则
最终入库规则
```

### 1.2 当前阶段不做什么

```text
不安装工具
不 clone 仓库
不修改 URL Manager 代码
不启动服务
不写 adapter 实现
不跑真实公司样本
不做工具效果验收
```

### 1.3 强约束

```text
不登录 LinkedIn 或其他平台
不使用 stealth browser 绕过检测
不接付费 API 作为核心依赖
不绕过验证码 / Cloudflare
不大规模并发爬取
不覆盖人工编辑数据
所有工具输出必须标准化后才可入库
所有失败必须记录 source_runs，不允许无声失败
```

---

## 2. BRV0.1.0 工具接入总矩阵

### 2.1 工具分组

| 分组 | 定位 | 工具 | 当前接入策略 |
|---|---|---|---|
| A1 发现类 | 优先本地最小跑通，适合 adapter 化 | Website 内置抓取、CrossLinked、theHarvester、EmailFinder | 第一批评估/接入 |
| A2 验证/补全类 | 依赖候选邮箱/电话/公司名，适合后置运行 | holehe、PhoneInfoga、google-maps-scraper | 第二批评估/接入 |
| B 工作流/主脑类 | 先研究 workflow/schema/prompt，再决定复用方式 | AI_Find_Customer、ai-company-researcher | 不直接作为第一批工具依赖 |
| C 参考类 | 产品/流程/思路参考，不进入核心依赖 | OpenOutreach、linkedinscraper、awesome-b2b-leads | 仅参考 |

---

## 3. 工具接入矩阵：A1 发现类

### 3.1 Website 内置抓取

| 字段 | 标准值 |
|---|---|
| toolName | `website_builtin` |
| displayName | `Website Built-in Discovery` |
| category | `WEBSITE_DISCOVERY` |
| runner.type | `PYTHON_MODULE` 或 `INTERNAL` |
| stage | `STAGE_1_BASE_DISCOVERY` |
| requires | `company.website` |
| optionalRequires | `company.domain`, `businessContext.productContext` |
| produces | `COMPANY_CANDIDATE`, `EMAIL_CONTACT_CANDIDATE`, `PHONE_CONTACT_CANDIDATE`, `SOCIAL_CONTACT_CANDIDATE`, `EVIDENCE` |
| constraints.requiresLogin | `false` |
| constraints.requiresPaidApi | `false` |
| constraints.usesBrowser | `false` 默认，必要时可由 Playwright 版本扩展 |
| parallelSafe | `true`，但同域名需要限速 |
| onFailure | `CONTINUE` |
| onEmpty | `CONTINUE` |
| 第一批接入 | 是 |

#### ToolInputView

```json
{
  "schemaVersion": "BRV0.1.0",
  "runId": "run_xxx",
  "website": "https://abcsteel.com",
  "domain": "abcsteel.com",
  "productContext": "GI Coil / Rebar / Steel Pipe"
}
```

#### 设计目的

```text
从官网提取基础事实：公司名、邮箱、电话、社媒、About/Contact/Team/News 页面证据。
它是最基础的数据入口，不负责最终判断目标客户质量。
```

---

### 3.2 CrossLinked

| 字段 | 标准值 |
|---|---|
| toolName | `crosslinked` |
| displayName | `CrossLinked` |
| category | `PEOPLE_DISCOVERY` |
| runner.type | `SUBPROCESS` |
| stage | `STAGE_4_PEOPLE_DISCOVERY` |
| requires | `company.name` |
| optionalRequires | `company.domain`, `businessContext.targetRoleKeywords` |
| produces | `PERSON_CANDIDATE`, `EMAIL_PATTERN`, `EVIDENCE` |
| constraints.requiresLogin | `false` |
| constraints.requiresPaidApi | `false` |
| constraints.usesBrowser | `false` |
| constraints.usesStealth | `false` |
| parallelSafe | `false` |
| maxConcurrency | `1` |
| onFailure | `CONTINUE` |
| onEmpty | `CONTINUE` |
| 第一批接入 | 是 |

#### ToolInputView

```json
{
  "schemaVersion": "BRV0.1.0",
  "runId": "run_xxx",
  "companyName": "ABC Building Materials LLC",
  "domain": "abcsteel.com",
  "targetRoleKeywords": [
    "procurement",
    "purchasing",
    "sourcing",
    "supply chain",
    "import"
  ]
}
```

#### 设计目的

```text
从 LinkedIn 公开索引或公开资料中发现人员姓名、职位、可能的公司关联、邮箱格式线索。
CrossLinked 只产出 PersonCandidate / EmailPattern / Evidence，不直接判定“关键人”。
```

#### 跳过条件

```text
company.name 缺失 → SKIPPED + MISSING_INPUT
policy.allowLoginRequiredTools=false 且工具变体需要登录 → POLICY_BLOCKED
```

---

### 3.3 theHarvester

| 字段 | 标准值 |
|---|---|
| toolName | `theharvester` |
| displayName | `theHarvester` |
| category | `DOMAIN_OSINT` |
| runner.type | `SUBPROCESS` |
| stage | `STAGE_1_BASE_DISCOVERY` 或 `STAGE_5_CONTACT_DISCOVERY` |
| requires | `company.domain` |
| produces | `EMAIL_CONTACT_CANDIDATE`, `SOCIAL_CONTACT_CANDIDATE`, `EVIDENCE` |
| constraints.requiresLogin | `false` |
| constraints.requiresPaidApi | `false`，仅启用免费公开源 |
| constraints.usesBrowser | `false` |
| parallelSafe | `true`，但受 source 限速约束 |
| onFailure | `CONTINUE` |
| onEmpty | `CONTINUE` |
| 第一批接入 | 是 |

#### ToolInputView

```json
{
  "schemaVersion": "BRV0.1.0",
  "runId": "run_xxx",
  "domain": "abcsteel.com",
  "allowedSources": ["bing", "duckduckgo", "crtsh"]
}
```

#### 设计目的

```text
从 domain OSINT 中补充公开邮箱、主机、公开痕迹。
不负责判断邮箱是否可用，也不负责判定人员是否关键。
```

#### 跳过条件

```text
company.domain 缺失 → SKIPPED + MISSING_INPUT
所选 source 需要 API key 且 policy.allowPaidApiTools=false → POLICY_BLOCKED
```

---

### 3.4 EmailFinder

| 字段 | 标准值 |
|---|---|
| toolName | `emailfinder` |
| displayName | `EmailFinder` |
| category | `EMAIL_DISCOVERY` |
| runner.type | `SUBPROCESS` 或 `PYTHON_MODULE` |
| stage | `STAGE_5_CONTACT_DISCOVERY` |
| requires | `company.domain` |
| produces | `EMAIL_CONTACT_CANDIDATE`, `EMAIL_PATTERN`, `EVIDENCE` |
| constraints.requiresLogin | `false` |
| constraints.requiresPaidApi | `false` |
| constraints.usesBrowser | `false` |
| parallelSafe | `true`，但搜索源限速 |
| onFailure | `CONTINUE` |
| onEmpty | `CONTINUE` |
| 第一批接入 | 是 |

#### ToolInputView

```json
{
  "schemaVersion": "BRV0.1.0",
  "runId": "run_xxx",
  "domain": "abcsteel.com"
}
```

#### 设计目的

```text
寻找公开出现的公司域名邮箱，并辅助推断邮箱格式。
它不负责验证邮箱真实性，不负责把通用邮箱冒充个人邮箱。
```

---

## 4. 工具接入矩阵：A2 验证/补全类

### 4.1 holehe

| 字段 | 标准值 |
|---|---|
| toolName | `holehe` |
| displayName | `holehe` |
| category | `EMAIL_VERIFICATION` |
| runner.type | `PYTHON_MODULE` 或 `SUBPROCESS` |
| stage | `STAGE_6_VERIFICATION` |
| requires | `EMAIL_CONTACT_CANDIDATE` |
| produces | `VERIFICATION_SIGNAL`, `EVIDENCE` |
| constraints.requiresLogin | `false` |
| constraints.requiresPaidApi | `false` |
| constraints.usesBrowser | `false` |
| parallelSafe | `true`，但必须低并发限速 |
| onFailure | `CONTINUE` |
| onEmpty | `CONTINUE` |
| 第一批接入 | 否，第二批 |

#### ToolInputView

```json
{
  "schemaVersion": "BRV0.1.0",
  "runId": "run_xxx",
  "emails": [
    "david.brown@abcsteel.com",
    "sales@abcsteel.com"
  ]
}
```

#### 设计目的

```text
给邮箱候选增加活性信号。
没有 holehe 结果不等于邮箱无效，只能作为评分加分/参考信号。
```

---

### 4.2 PhoneInfoga

| 字段 | 标准值 |
|---|---|
| toolName | `phoneinfoga` |
| displayName | `PhoneInfoga` |
| category | `PHONE_VERIFICATION` |
| runner.type | `SUBPROCESS` |
| stage | `STAGE_6_VERIFICATION` |
| requires | `PHONE_CONTACT_CANDIDATE` |
| optionalRequires | `company.countryCode` |
| produces | `VERIFICATION_SIGNAL`, `EVIDENCE` |
| constraints.requiresLogin | `false` |
| constraints.requiresPaidApi | `false` |
| constraints.usesBrowser | `false` |
| parallelSafe | `true`，但批量时需限速 |
| onFailure | `CONTINUE` |
| onEmpty | `CONTINUE` |
| 第一批接入 | 否，第二批 |

#### ToolInputView

```json
{
  "schemaVersion": "BRV0.1.0",
  "runId": "run_xxx",
  "phones": [
    "+971 4 123 4567"
  ],
  "expectedCountryCode": "AE"
}
```

#### 设计目的

```text
验证电话国家、格式、运营商等信号。
PhoneInfoga 不负责判断电话属于谁。
```

---

### 4.3 google-maps-scraper

| 字段 | 标准值 |
|---|---|
| toolName | `google_maps_scraper` |
| displayName | `Google Maps Scraper` |
| category | `COMPANY_VERIFICATION` |
| runner.type | `SUBPROCESS` 或 `LOCAL_HTTP` |
| stage | `STAGE_1_BASE_DISCOVERY` |
| requires | `company.name` |
| optionalRequires | `company.country`, `company.city`, `company.domain` |
| produces | `COMPANY_CANDIDATE`, `PHONE_CONTACT_CANDIDATE`, `SOCIAL_CONTACT_CANDIDATE`, `EVIDENCE` |
| constraints.requiresLogin | `false` |
| constraints.requiresPaidApi | `false` |
| constraints.usesBrowser | `true` |
| constraints.usesStealth | `false` |
| parallelSafe | `false` |
| maxConcurrency | `1` |
| onFailure | `CONTINUE` |
| onEmpty | `CONTINUE` |
| 第一批接入 | 否，第二批 |

#### ToolInputView

```json
{
  "schemaVersion": "BRV0.1.0",
  "runId": "run_xxx",
  "companyName": "ABC Building Materials LLC",
  "country": "UAE",
  "city": "Dubai",
  "domain": "abcsteel.com"
}
```

#### 设计目的

```text
补充公司真实性证据：地址、电话、官网、类别、评分、社媒。
它不负责发现关键人。
```

#### 特殊运行注意

```text
Browser/Playwright 工具必须走 Tool Registry 声明 usesBrowser=true。
如果运行环境不支持浏览器，节点返回 CONFIG_ERROR 或 TOOL_NOT_INSTALLED，不阻断整个 Pipeline。
```

---

## 5. 工具接入矩阵：B 工作流/主脑类

### 5.1 AI_Find_Customer

| 字段 | 标准值 |
|---|---|
| toolName | `ai_find_customer_logic` |
| displayName | `AI Find Customer Logic` |
| category | `TARGET_FIT_ANALYSIS` |
| runner.type | 初期 `INTERNAL`，后期视情况 `LOCAL_HTTP` |
| stage | `STAGE_3_COMPANY_RESEARCH` |
| requires | `CompanyContextAggregation` |
| optionalRequires | `businessContext.productContext`, `targetMarket` |
| produces | `TARGET_FIT_SIGNAL`, `RESEARCH_SUMMARY`, `EVIDENCE` |
| 第一批接入 | 否，先研究/抽象 |

#### 设计定位

```text
不建议直接把整个 AI_Find_Customer 系统作为工具塞入 Pipeline。
先抽取其外贸/B2B目标客户判断逻辑、搜索思路、prompt/schema。
在 BRV 中更适合抽象为 Target Fit Analysis Engine。
```

---

### 5.2 ai-company-researcher

| 字段 | 标准值 |
|---|---|
| toolName | `ai_company_researcher_logic` |
| displayName | `AI Company Researcher Logic` |
| category | `COMPANY_RESEARCH` |
| runner.type | 初期 `INTERNAL`，后期视情况 `LOCAL_HTTP` |
| stage | `STAGE_3_COMPANY_RESEARCH` |
| requires | `CompanyContextAggregation` |
| optionalRequires | `websiteText`, `mapsEvidence`, `publicSearchEvidence` |
| produces | `RESEARCH_SUMMARY`, `TARGET_FIT_SIGNAL`, `EVIDENCE` |
| 第一批接入 | 否，先研究/抽象 |

#### 设计定位

```text
该项目适合作为公司研究 workflow 参考。
保留：公司研究流程、fallback search、report schema、human review 思路。
舍弃：FireCrawl/OpenAI/LangSmith 强绑定、原 UI、原 DB。
```

---

## 6. Pipeline DAG 节点清单

## 6.1 Stage 总览

```text
STAGE_0_CONTEXT_PREPARE
STAGE_1_BASE_DISCOVERY
STAGE_2_CONTEXT_AGGREGATION
STAGE_3_COMPANY_RESEARCH
STAGE_4_PEOPLE_DISCOVERY
STAGE_5_CONTACT_DISCOVERY
STAGE_6_VERIFICATION
STAGE_7_ENTITY_RESOLUTION
STAGE_8_SCORING
STAGE_9_PERSISTENCE
```

---

## 6.2 STAGE_0_CONTEXT_PREPARE

### Node 0.1：context.prepare

| 字段 | 标准值 |
|---|---|
| nodeId | `context.prepare` |
| stage | `STAGE_0_CONTEXT_PREPARE` |
| toolName | `internal_context_prepare` |
| category | `INTERNAL` |
| dependsOn | `[]` |
| requires | `leadId` |
| produces | `CompanyResearchContext` |
| onFailure | `STOP_PIPELINE` |

#### 目的

```text
从 leads.db / URL Manager 输入生成 CompanyResearchContext。
```

#### 失败规则

```text
company.name / company.website / company.domain 三者都缺失 → CONTEXT_INVALID → STOP_PIPELINE
```

---

### Node 0.2：context.normalize_company

| 字段 | 标准值 |
|---|---|
| nodeId | `context.normalize_company` |
| stage | `STAGE_0_CONTEXT_PREPARE` |
| dependsOn | `context.prepare` |
| produces | `normalizedName`, `domain`, `countryCode` |
| onFailure | `CONTINUE` |

#### 目的

```text
标准化公司名、域名、国家代码，为后续工具生成稳定输入。
```

---

## 6.3 STAGE_1_BASE_DISCOVERY

### Node 1.1：website.discovery

| 字段 | 标准值 |
|---|---|
| nodeId | `website.discovery` |
| stage | `STAGE_1_BASE_DISCOVERY` |
| toolName | `website_builtin` |
| dependsOn | `context.normalize_company` |
| requires | `company.website` |
| produces | `COMPANY_CANDIDATE`, `EMAIL_CONTACT_CANDIDATE`, `PHONE_CONTACT_CANDIDATE`, `SOCIAL_CONTACT_CANDIDATE`, `EVIDENCE` |
| parallelGroup | `base_discovery` |
| onFailure | `CONTINUE` |
| onEmpty | `CONTINUE` |

---

### Node 1.2：domain.osint_theharvester

| 字段 | 标准值 |
|---|---|
| nodeId | `domain.osint_theharvester` |
| stage | `STAGE_1_BASE_DISCOVERY` |
| toolName | `theharvester` |
| dependsOn | `context.normalize_company` |
| requires | `company.domain` |
| produces | `EMAIL_CONTACT_CANDIDATE`, `SOCIAL_CONTACT_CANDIDATE`, `EVIDENCE` |
| parallelGroup | `base_discovery` |
| onFailure | `CONTINUE` |
| onEmpty | `CONTINUE` |

#### 跳过

```text
domain 缺失 → SKIPPED + MISSING_INPUT
```

---

### Node 1.3：email.discovery_emailfinder

| 字段 | 标准值 |
|---|---|
| nodeId | `email.discovery_emailfinder` |
| stage | `STAGE_1_BASE_DISCOVERY` 或 `STAGE_5_CONTACT_DISCOVERY` |
| toolName | `emailfinder` |
| dependsOn | `context.normalize_company` |
| requires | `company.domain` |
| produces | `EMAIL_CONTACT_CANDIDATE`, `EMAIL_PATTERN`, `EVIDENCE` |
| parallelGroup | `base_discovery` |
| onFailure | `CONTINUE` |
| onEmpty | `CONTINUE` |

---

### Node 1.4：maps.company_verification

| 字段 | 标准值 |
|---|---|
| nodeId | `maps.company_verification` |
| stage | `STAGE_1_BASE_DISCOVERY` |
| toolName | `google_maps_scraper` |
| dependsOn | `context.normalize_company` |
| requires | `company.name` |
| optionalRequires | `company.country`, `company.city` |
| produces | `COMPANY_CANDIDATE`, `PHONE_CONTACT_CANDIDATE`, `SOCIAL_CONTACT_CANDIDATE`, `EVIDENCE` |
| parallelGroup | `maps_discovery` |
| onFailure | `CONTINUE` |
| onEmpty | `CONTINUE` |

#### 并行限制

```text
google_maps_scraper parallelSafe=false，不能与自身并行。
可与 website.discovery 并行，但建议限速。
```

---

## 6.4 STAGE_2_CONTEXT_AGGREGATION

### Node 2.1：aggregation.company_context

| 字段 | 标准值 |
|---|---|
| nodeId | `aggregation.company_context` |
| stage | `STAGE_2_CONTEXT_AGGREGATION` |
| toolName | `internal_company_context_aggregation` |
| dependsOn | `website.discovery`, `domain.osint_theharvester`, `email.discovery_emailfinder`, `maps.company_verification` |
| consumes | `COMPANY_CANDIDATE`, `CONTACT_CANDIDATE`, `EVIDENCE` |
| produces | `CompanyContextAggregation` |
| onFailure | `CONTINUE` |

#### 目的

```text
把 Stage 1 的零散候选汇总成公司上下文，为公司研究和目标客户判断提供输入。
```

#### 规则

```text
只要至少一个上游节点 SUCCESS / PARTIAL / EMPTY，即可运行。
所有上游都 FAILED / SKIPPED 时，仍生成空 aggregation，并记录 warning。
```

---

### Node 2.2：aggregation.contact_seed_pool

| 字段 | 标准值 |
|---|---|
| nodeId | `aggregation.contact_seed_pool` |
| stage | `STAGE_2_CONTEXT_AGGREGATION` |
| dependsOn | `aggregation.company_context` |
| consumes | `EMAIL_CONTACT_CANDIDATE`, `PHONE_CONTACT_CANDIDATE`, `SOCIAL_CONTACT_CANDIDATE` |
| produces | `ContactSeedPool` |
| onFailure | `CONTINUE` |

#### 目的

```text
整理候选邮箱、电话、社媒，为后续验证和邮箱格式识别准备输入。
```

---

## 6.5 STAGE_3_COMPANY_RESEARCH

### Node 3.1：research.company_profile

| 字段 | 标准值 |
|---|---|
| nodeId | `research.company_profile` |
| stage | `STAGE_3_COMPANY_RESEARCH` |
| toolName | `ai_company_researcher_logic` |
| dependsOn | `aggregation.company_context` |
| consumes | `CompanyContextAggregation`, `EVIDENCE` |
| produces | `RESEARCH_SUMMARY`, `TARGET_FIT_SIGNAL`, `EVIDENCE` |
| onFailure | `CONTINUE` |
| onEmpty | `CONTINUE` |

#### 目的

```text
生成公司研究摘要：业务类型、主要产品、是否目标客户、是否需要继续深挖关键人。
```

---

### Node 3.2：analysis.target_fit

| 字段 | 标准值 |
|---|---|
| nodeId | `analysis.target_fit` |
| stage | `STAGE_3_COMPANY_RESEARCH` |
| toolName | `ai_find_customer_logic` |
| dependsOn | `aggregation.company_context` |
| consumes | `CompanyContextAggregation`, `businessContext.productContext` |
| produces | `TARGET_FIT_SIGNAL`, `RESEARCH_SUMMARY`, `EVIDENCE` |
| onFailure | `CONTINUE` |
| onEmpty | `CONTINUE` |

#### 目的

```text
从外贸/B2B角度判断该公司是否像目标客户，是否像供应商噪声。
```

---

## 6.6 STAGE_4_PEOPLE_DISCOVERY

### Node 4.1：people.crosslinked

| 字段 | 标准值 |
|---|---|
| nodeId | `people.crosslinked` |
| stage | `STAGE_4_PEOPLE_DISCOVERY` |
| toolName | `crosslinked` |
| dependsOn | `aggregation.company_context`, `analysis.target_fit` |
| requires | `company.name` |
| consumes | `TARGET_FIT_SIGNAL` |
| produces | `PERSON_CANDIDATE`, `EMAIL_PATTERN`, `EVIDENCE` |
| runCondition | `targetFitScore >= 40 OR targetFitScore unavailable` |
| onFailure | `CONTINUE` |
| onEmpty | `CONTINUE` |

#### 跳过规则

```text
targetFitScore < 40 → SKIPPED + LOW_TARGET_FIT
company.name 缺失 → SKIPPED + MISSING_INPUT
```

---

### Node 4.2：people.website_team_news

| 字段 | 标准值 |
|---|---|
| nodeId | `people.website_team_news` |
| stage | `STAGE_4_PEOPLE_DISCOVERY` |
| toolName | `website_people_extractor` |
| dependsOn | `website.discovery` |
| consumes | `WEBSITE_PAGE`, `EVIDENCE` |
| produces | `PERSON_CANDIDATE`, `EVIDENCE` |
| onFailure | `CONTINUE` |
| onEmpty | `CONTINUE` |

#### 目的

```text
从官网 Team / About / News / Management 页面提取人名和职位。
```

---

### Node 4.3：people.public_search_profiles

| 字段 | 标准值 |
|---|---|
| nodeId | `people.public_search_profiles` |
| stage | `STAGE_4_PEOPLE_DISCOVERY` |
| toolName | `public_search_people` |
| dependsOn | `aggregation.company_context` |
| requires | `company.name` |
| produces | `PERSON_CANDIDATE`, `EVIDENCE` |
| onFailure | `CONTINUE` |
| onEmpty | `CONTINUE` |

#### 目的

```text
通过公开搜索结果补充关键人候选。
不登录 LinkedIn，不使用 stealth，不自动访问受限资料。
```

---

## 6.7 STAGE_5_CONTACT_DISCOVERY

### Node 5.1：contact.email_pattern_generation

| 字段 | 标准值 |
|---|---|
| nodeId | `contact.email_pattern_generation` |
| stage | `STAGE_5_CONTACT_DISCOVERY` |
| toolName | `internal_email_pattern_generator` |
| dependsOn | `people.crosslinked`, `email.discovery_emailfinder`, `aggregation.contact_seed_pool` |
| consumes | `PERSON_CANDIDATE`, `EMAIL_PATTERN`, `EMAIL_CONTACT_CANDIDATE` |
| produces | `EMAIL_CONTACT_CANDIDATE`, `EVIDENCE` |
| onFailure | `CONTINUE` |
| onEmpty | `CONTINUE` |

#### 目的

```text
根据人员姓名 + 公司域名 + 已知邮箱格式，生成候选个人邮箱。
```

#### 严格规则

```text
生成邮箱只能标记为 CANDIDATE 或 INFERRED，不能标记为 VERIFIED。
```

---

### Node 5.2：contact.department_email_detection

| 字段 | 标准值 |
|---|---|
| nodeId | `contact.department_email_detection` |
| stage | `STAGE_5_CONTACT_DISCOVERY` |
| toolName | `internal_department_email_detector` |
| dependsOn | `aggregation.contact_seed_pool` |
| consumes | `EMAIL_CONTACT_CANDIDATE` |
| produces | `EMAIL_CONTACT_CANDIDATE`, `EVIDENCE` |
| onFailure | `CONTINUE` |
| onEmpty | `CONTINUE` |

#### 目的

```text
识别 procurement@ / purchasing@ / import@ / sales@ 等部门邮箱。
```

---

## 6.8 STAGE_6_VERIFICATION

### Node 6.1：verification.mx_check

| 字段 | 标准值 |
|---|---|
| nodeId | `verification.mx_check` |
| stage | `STAGE_6_VERIFICATION` |
| toolName | `internal_mx_checker` |
| dependsOn | `contact.email_pattern_generation`, `aggregation.contact_seed_pool` |
| consumes | `EMAIL_CONTACT_CANDIDATE` |
| produces | `VERIFICATION_SIGNAL`, `EVIDENCE` |
| onFailure | `CONTINUE` |
| onEmpty | `CONTINUE` |

---

### Node 6.2：verification.holehe

| 字段 | 标准值 |
|---|---|
| nodeId | `verification.holehe` |
| stage | `STAGE_6_VERIFICATION` |
| toolName | `holehe` |
| dependsOn | `contact.email_pattern_generation`, `aggregation.contact_seed_pool` |
| consumes | `EMAIL_CONTACT_CANDIDATE` |
| produces | `VERIFICATION_SIGNAL`, `EVIDENCE` |
| runCondition | `emailCandidateCount > 0` |
| onFailure | `CONTINUE` |
| onEmpty | `CONTINUE` |

---

### Node 6.3：verification.phoneinfoga

| 字段 | 标准值 |
|---|---|
| nodeId | `verification.phoneinfoga` |
| stage | `STAGE_6_VERIFICATION` |
| toolName | `phoneinfoga` |
| dependsOn | `aggregation.contact_seed_pool`, `maps.company_verification`, `website.discovery` |
| consumes | `PHONE_CONTACT_CANDIDATE` |
| produces | `VERIFICATION_SIGNAL`, `EVIDENCE` |
| runCondition | `phoneCandidateCount > 0` |
| onFailure | `CONTINUE` |
| onEmpty | `CONTINUE` |

---

## 6.9 STAGE_7_ENTITY_RESOLUTION

### Node 7.1：resolution.merge_candidates

| 字段 | 标准值 |
|---|---|
| nodeId | `resolution.merge_candidates` |
| stage | `STAGE_7_ENTITY_RESOLUTION` |
| toolName | `internal_entity_resolution` |
| dependsOn | 所有发现/验证节点 |
| consumes | `COMPANY_CANDIDATE`, `PERSON_CANDIDATE`, `CONTACT_CANDIDATE`, `VERIFICATION_SIGNAL`, `EVIDENCE` |
| produces | `RESOLVED_COMPANY`, `RESOLVED_PERSON`, `RESOLVED_CONTACT`, `EVIDENCE_LINK` |
| onFailure | `STOP_DEPENDENTS` |

#### 目的

```text
将多工具候选实体合并为去重后的 resolved entities。
```

#### 严格规则

```text
Adapter 不允许做最终合并。
合并只能在 STAGE_7 执行。
```

---

## 6.10 STAGE_8_SCORING

### Node 8.1：scoring.company_person_contact_scores

| 字段 | 标准值 |
|---|---|
| nodeId | `scoring.company_person_contact_scores` |
| stage | `STAGE_8_SCORING` |
| toolName | `internal_scoring_engine` |
| dependsOn | `resolution.merge_candidates` |
| consumes | `RESOLVED_COMPANY`, `RESOLVED_PERSON`, `RESOLVED_CONTACT`, `VERIFICATION_SIGNAL`, `EVIDENCE_LINK` |
| produces | `COMPANY_SCORE`, `PERSON_SCORE`, `CONTACT_SCORE`, `RECOMMENDATION` |
| onFailure | `STOP_DEPENDENTS` |

---

## 6.11 STAGE_9_PERSISTENCE

### Node 9.1：persistence.write_candidates

| 字段 | 标准值 |
|---|---|
| nodeId | `persistence.write_candidates` |
| stage | `STAGE_9_PERSISTENCE` |
| toolName | `internal_candidate_persistence` |
| trigger | 每个 AdapterOutput 完成后即时执行 |
| consumes | `ToolRunResult`, `AdapterOutput` |
| produces | `source_runs`, `candidate_entities`, `evidence`, `signals` |
| onFailure | `CONTINUE_WITH_UI_ERROR` |

#### 目的

```text
保证即使 Pipeline 中途失败，也能看到工具运行状态和候选数据。
```

---

### Node 9.2：persistence.write_final_results

| 字段 | 标准值 |
|---|---|
| nodeId | `persistence.write_final_results` |
| stage | `STAGE_9_PERSISTENCE` |
| toolName | `internal_final_persistence` |
| dependsOn | `scoring.company_person_contact_scores` |
| consumes | `RESOLVED_*`, `SCORE_*`, `RECOMMENDATION` |
| produces | `final companies`, `final people`, `final contacts`, `lead status` |
| onFailure | `STOP_PIPELINE_WITH_UI_ERROR` |

---

# 7. DAG 并行、跳过、重试、入库总规则

## 7.1 并行规则

```text
同一 Stage 内，满足以下条件可以并行：
1. 节点之间没有 dependsOn 依赖
2. parallelGroup 不冲突
3. tool.constraints.parallelSafe=true
4. 没有共享 rate limit 资源
```

推荐并行：

```text
website.discovery
email.discovery_emailfinder
domain.osint_theharvester
```

不推荐并行：

```text
google_maps_scraper 多实例并行
CrossLinked 多实例并行
同一 domain 的多搜索工具高速并行
```

---

## 7.2 跳过规则

```text
缺少必填输入 → SKIPPED + MISSING_INPUT
policy 禁止 → POLICY_BLOCKED
tool enabled=false → DISABLED
targetFitScore < 40 → 跳过深度 people discovery
无 email candidates → 跳过 email verification
无 phone candidates → 跳过 phone verification
```

---

## 7.3 重试规则

| error.code | 是否重试 | 处理 |
|---|---:|---|
| TIMEOUT | 是 | 最多 maxRetries |
| NETWORK_ERROR | 是 | 最多 maxRetries |
| RATE_LIMITED | 否，立即不重试 | 进入 cooldown |
| PARSE_ERROR | 否 | 标记 adapter 问题 |
| MISSING_INPUT | 否 | 跳过 |
| POLICY_BLOCKED | 否 | 跳过 |
| TOOL_NOT_INSTALLED | 否 | UI 提示安装 |
| CONFIG_ERROR | 否 | UI 提示配置 |

---

## 7.4 入库规则

```text
1. source_runs 必须最先写
2. 每个 AdapterOutput 完成后写 candidate_entities/evidence/signals
3. Entity Resolution 后回填 resolved_entity_key
4. Scoring 后写 final entities 和 scores
5. 人工字段不被自动覆盖
6. 所有失败也必须入 source_runs
```

---

# 8. 第一阶段建议执行范围

BRV0.1.0 下第一阶段不建议接全量工具。

建议最小闭环：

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

第一阶段暂不接：

```text
holehe
PhoneInfoga
google-maps-scraper
AI_Find_Customer
ai-company-researcher
```

原因：

```text
先验证 BRV 协议、Runner、AdapterOutput、Candidate、Evidence、DAG、入库闭环。
不要一开始把浏览器、验证工具、AI 主脑都混进来。
```

---

# 9. 设计自检结论

本设计已检查以下逻辑点：

```text
1. 工具输出和最终结论已分离
2. Candidate / Evidence / Signal 已分离
3. Tool Registry 与 PipelineNode 职责已分离
4. Tool Runner 与 Adapter 职责已分离
5. Adapter 不负责重试、不负责最终评分、不负责最终入库
6. DAG 支持并行、跳过、重试、失败继续、依赖停止
7. 入库分为候选入库和最终入库
8. 人工数据不可被自动覆盖
9. B 类 AI 项目不作为第一批工具硬依赖
10. C 类项目不进入核心依赖
```

当前结论：

```text
BRV0.1.0 工具接入矩阵 + Pipeline DAG 节点清单可以作为后续工程落地的正式设计依据。
```

---

# 10. 下一步

下一步应进入：

```text
BRV0.1.0 第一阶段实施计划
```

也就是把第一阶段最小闭环拆成：

```text
中型任务
小任务
TDD 验收点
文件路径
测试样本
回滚方案
```

建议第一阶段目标：

```text
让 Website + EmailFinder + CrossLinked 三个节点，经过 BRV Runner/Adapter 标准化后，写入 leads.db staging 表，并在 Dashboard 或日志中可见。
```
