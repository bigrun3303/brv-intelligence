# BRV V3 正式实施行动方案

> **版本：** V3.0  
> **类型：** 正式实施计划  
> **状态：** 审批通过后按序执行  
> **路径：** `BRV/BRV-V3-正式实施行动方案.md`  
> **来源：** 整合扩充升级方案、外部工具与爬虫引擎分析总结、总体实施路线图、Phase 2 工具接入矩阵  
> **设计原则：** 每个任务 2-5 分钟可执行，每 2-3 个任务一个 checkpoint，每个 checkpoint 含自审清单

---

# 0. 前置条件

```text
已完成（不可跳过）：
  ✅ Phase 1：BRV 协议闭环（50/50 tests）
  ✅ Phase 2：外部工具评估（KEEP 3, DEFER 3）
  ✅ Phase 3-P1：PhoneInfoga + phonenumbers 融合（33/33 tests）

当前环境：
  ✅ Docker/WSL
  ✅ Python 3.13
  ✅ uv 已安装
  ✅ .venv 模式

决策基线：
  KEEP 工具：theHarvester / holehe / PhoneInfoga-phonenumbers
  DEFER 工具：CrossLinked / EmailFinder / google-maps-scraper（不再实施）
  爬虫引擎：(待评估) Scrapling 主力 + CloakBrowser 备选
  边界约束：不登录任何平台 / 不接付费 API / 不 stealth / 不批量
```

---

# 1. Phase 3 实施计划 — 总览

```text
Phase 3-A（验证层补完）    4 tasks | ~80min | 0 新依赖
Phase 3-B（发现层基础）    2 tasks | ~80min | 0 新依赖
Phase 3-C（爬虫引擎引入）  2 tasks | ~90min | Scrapling + CloakBrowser 评估
Phase 3-D（人员发现层）    4 tasks | ~130min | 依赖 3-C 结果
Phase 3-E（整合与交付）    3 tasks | ~45min | DAG + Dashboard
─────────────────────────────────────────────────
合计：                     15 tasks | ~425min | 0 外部 API / 0 登录
```

---

# 2. Phase 3-A：验证层补完（立即开始）

## 目标

```text
完成邮箱验证链：MX Check → holehe → Email Pattern
完成手机验证链：Phone Validator（已完成）+ toutatis（新增评估）
结果：BRV 拥有完整的邮箱和电话可信度评分
```

---

### Task 3-A1：MX Check 模块（新建）

**文件：**
- 创建：`BRV/phase-2/mx-check/src/mx_check.py`
- 创建：`BRV/phase-2/mx-check/tests/test_mx_check.py`

**小任务：**

- [ ] **A1-1：写 test_mx_check_exists() RED 测试**
```python
def test_mx_check_exists():
    result = mx_check("emsteel.com")
    assert result["mxExists"] is True
    assert len(result["mxRecords"]) >= 1
```
运行确认因模块缺失而失败。

- [ ] **A1-2：实现 mx_check() 最小 GREEN**
```python
import subprocess
def mx_check(domain):
    proc = subprocess.run(["dig","+short","MX",domain], capture_output=True, text=True, timeout=10)
    records = [l.strip() for l in proc.stdout.splitlines() if l.strip()]
    return {"mxExists": len(records) > 0, "mxRecords": records}
```

- [ ] **A1-3：降级策略 RED + GREEN**

测试：当 `dig` 命令不可用时返回降级结果而非崩溃。

- [ ] **A1-4：运行 MX Check 全部测试，预期 3-4 个 tests 通过**

- [ ] **CHECKPOINT A1**

自审清单：
```text
□ dig 命令在 Docker/WSL 中是否可用？
□ 超时是否正确处理？
□ 无效域名是否返回 mxExists=False 而非异常？
□ DNS 超时是否设置了合理值？
```

---

### Task 3-A2：holehe Adapter 标准化（改造已有）

**文件：**
- 创建：`BRV/phase-2/holehe-adapter/src/holehe_adapter.py`
- 创建：`BRV/phase-2/holehe-adapter/tests/test_holehe_adapter.py`

**小任务：**

- [ ] **A2-1：确认 holehe 可运行**

```bash
cd BRV/phase-2/external-tools/holehe
.venv/bin/holehe --no-color contactus@emsteel.com
```
验证输出中含 `[+] office365.com`。

- [ ] **A2-2：写 test_holehe_to_verification_signal() RED**
```python
def test_holehe_to_verification_signal():
    stdout = "[+] office365.com\n[-] twitter.com\n"
    result = holehe_to_verification_signal(stdout)
    assert result["signalType"] == "EMAIL_ACTIVITY"
    assert result["platforms"] == ["office365.com"]
    assert result["platformCount"] == 1
```

- [ ] **A2-3：实现 holehe_to_verification_signal() GREEN**

- [ ] **A2-4：空结果测试**

测试当 holehe 输出无 `[+]` 行时的处理。

- [ ] **A2-5：运行 holehe adapter 全部测试**

- [ ] **CHECKPOINT A2**

自审清单：
```text
□ holehe 输出中有 [+] [-] [!] [x] 四种前缀是否全部被正确处理？
□ requests 依赖是否已确认？(setup.py 遗漏，需手动安装)
□ holehe 超时是否有处理？
□ 空结果是否返回 [] 而非 None？
```

---

### Task 3-A2b：toutatis 工具评估（新增）

- [ ] **A2b-1：Clone toutatis 到 `BRV/phase-2/external-tools/toutatis/`**
- [ ] **A2b-2：README + requirements 侦察**
- [ ] **A2b-3：venv + pip install**
- [ ] **A2b-4：单号码 dry run（+971501234567）**
- [ ] **A2b-5：Decision → KEEP/DEFER**

预期：toutatis 是 megadose 作品（holehe 同作者），大概率 KEEP。

---

### Task 3-A3：Email Pattern Learner（新建）

**文件：**
- 创建：`BRV/phase-2/mx-check/src/email_pattern.py`
- 创建：`BRV/phase-2/mx-check/tests/test_email_pattern.py`

**小任务：**

- [ ] **A3-1：写 test_learn_pattern() RED**
```python
def test_learn_pattern_first_dot_last():
    known = ["david.brown@emsteel.com", "sarah.ali@emsteel.com"]
    result = learn_pattern(known)
    assert result["pattern"] == "first.last"
    assert result["confidence"] == 1.0
```

- [ ] **A3-2：实现 learn_pattern() GREEN**

- [ ] **A3-3：pattern 推测 RED + GREEN**
```python
def test_generate_email_candidates():
    pattern = {"pattern": "first.last", "confidence": 1.0}
    result = generate_email("David Brown", "emsteel.com", pattern)
    assert "david.brown@emsteel.com" in result["candidates"]
```

- [ ] **A3-4：混合格式测试（多种 pattern 共存）**

测试当同一公司有 `first.last` 和 `flast` 两种格式时的处理。

- [ ] **A3-5：运行 Email Pattern 全部测试**

- [ ] **CHECKPOINT A3**

自审清单：
```text
□ 只有通用邮箱（info@/sales@）无个人邮箱时是否返回 "unknown" 而非猜测？
□ 多个 pattern 冲突时是否正确降级？
□ 中文姓名（如"张伟"→ zhangwei@ / wei.zhang@）是否有基本处理？
```

---

# 3. Phase 3-B：发现层基础能力

## 目标

```text
构建 Website Crawler 从公司官网提取基础信息。
学习公司邮箱格式。
theHarvester → Website Crawler 集成。
```

---

### Task 3-B1：Website Crawler 核心（新建）

**文件：**
- 创建：`BRV/phase-2/website-crawler/src/crawler.py`
- 创建：`BRV/phase-2/website-crawler/src/parser.py`
- 创建：`BRV/phase-2/website-crawler/tests/test_crawler.py`

**小任务：**

- [ ] **B1-1：HTTP GET 基础 RED + GREEN**
```python
def test_fetch_page():
    # 使用 httpbin 或示例 HTML fixture 测试
    result = fetch_page("https://example.com")
    assert result["statusCode"] == 200
    assert len(result["html"]) > 0
```

- [ ] **B1-2：邮箱提取 RED + GREEN**
```python
def test_extract_emails():
    html = "<p>Contact: sales@company.com or info@company.com</p>"
    emails = extract_emails(html, domain="company.com")
    assert "sales@company.com" in emails
    assert "info@company.com" in emails
```

注意：只提取同域名的邮箱，避免提取外部邮箱。

- [ ] **B1-3：电话提取 RED + GREEN**
```python
def test_extract_phones():
    html = "<p>Call +971 50 123 4567</p>"
    phones = extract_phones(html)
    assert any("+971" in p for p in phones)
```

- [ ] **B1-4：社媒链接提取 RED + GREEN**
```python
def test_extract_social_links():
    html = '<a href="https://linkedin.com/company/xyz">LinkedIn</a>'
    socials = extract_social_links(html)
    assert any("linkedin.com" in s["url"] for s in socials)
```

- [ ] **B1-5：页面标题/描述提取 RED + GREEN**

提取 `<title>`, `<meta name="description">`, `<h1>` 用于公司名和业务描述。

- [ ] **B1-6：速率限制**

每个 domain 之间 3-5s 间隔，同 domain 10s+ 间隔。

- [ ] **B1-7：运行 Website Crawler 全部测试**

- [ ] **CHECKPOINT B1**

自审清单：
```text
□ 是否只提取同域名的邮箱？（过滤 gmail.com/yahoo.com 等外部邮箱）
□ 是否尊重 robots.txt？
□ 是否有速率限制？
□ 是否有 User-Agent 声明？
□ 是否有超时保护（单个页面 > 15s 放弃）？
□ 提取的电话是否去重？
□ 不存 HTML 原文？只用结构化数据？
```

---

### Task 3-B2：theHarvester + Website Crawler 集成

**文件：**

- 创建：`BRV/phase-2/website-crawler/src/harvester_integration.py`
- 创建：`BRV/phase-2/website-crawler/tests/test_integration.py`

**小任务：**

- [ ] **B2-1：theHarvester 输出 → URL 列表转换 RED + GREEN**

从 theHarvester 的 stdout 中提取 hosts/URLs。

- [ ] **B2-2：批量 website scan RED + GREEN**

输入 hosts 列表，对每个 host 做 HTTP GET，汇总结果。

- [ ] **B2-3：运行集成测试**

---

# 4. Phase 3-C：爬虫引擎评估

## 目标

```text
评估 Scrapling 和 CloakBrowser 在 Docker/WSL 环境中的可用性。
确认哪个作为主力爬虫、哪个作为高反爬备选。
```

---

## 重要说明：爬虫引擎与 Website Crawler 的关系

```text
Phase 3-B1（Website Crawler）使用 requests+BeautifulSoup。
如果 Phase 3-C Scrapling=KEEP：
  → Phase 3-B1 的 crawler.py 可增加一个 Scrapling fetcher 选项
  → 不重写 B1，只在 B1 基础上加一个可选的 Scrapling adapter
如果 Phase 3-C Scrapling=DEFER：
  → B1 继续使用 requests+BeautifulSoup
  → Phase 3-D（人员发现层）使用 CloakBrowser（如果 KEEP）或手工导入模式
```

---

### Task 3-C1：Scrapling 5-step 评估

按 Phase 2 标准评估流程：

- [ ] **C1-1：Clone + README + requirements 侦察**
- [ ] **C1-2：pip install scrapling[fetchers] 隔离 venv**
- [ ] **C1-3：单页面 dry run（emsteel.com）**

测试 JS 渲染、反爬、提取能力。

- [ ] **C1-4：DuckDuckGo 搜索 dry run（"EMSTEEL site:linkedin.com/in"）**

测试搜索引擎结果页的提取能力。

- [ ] **C1-5：Decision → KEEP/DEFER/REJECT**

**评估标准：**
```text
KEEP = 能正常渲染 JS + 能绕过 Cloudflare + DDG 搜索能提取结果
DEFER = 部分可用但存在环境兼容问题
REJECT = pip install 失败 / import 失败 / headless 崩溃
```

- [ ] **CHECKPOINT C1**

自审清单：
```text
□ Scrapling 在 WSL/Docker 中是否能正常运行？
□ 是否需要额外的浏览器依赖（如 Playwright）？
□ 提取能力是否优于 requests+BeautifulSoup？
□ 速率是否可控？
□ 是否有内存泄漏？
```

---

### Task 3-C2：CloakBrowser 评估（轻型）

- [ ] **C2-1：pip install cloakbrowser**
- [ ] **C2-2：验证 Chromium 二进制是否正常下载**
- [ ] **C2-3：单页面 dry run（打开 linkedin.com 公开页面，不登录）**
- [ ] **C2-4：Decision → KEEP/DEFER/REJECT**

**评估重点：** 能否在 Docker/WSL headless 中运行 + 能否打开 LinkedIn 公开页面而不触发反爬。

- [ ] **CHECKPOINT C2**

自审清单：
```text
□ CloakBrowser 是否在无 GUI 的 Docker/WSL 中可用？
□ 是否需要 --no-sandbox 参数？
□ 二进制大小是否可接受（~300MB）？
□ 首次下载是否稳定？
```

---

# 5. Phase 3-D：人员发现层

## 前置条件

```text
如果 Scrapling=KEEP → D1 使用 Scrapling fetcher
如果 Scrapling=DEFER 且 CloakBrowser=KEEP → D1 使用 CloakBrowser
如果两者都 DEFER → D1 跳过，直接使用 D4 手工导入模式
```

## 核心策略修正（基于官网分析结论）

```text
官网不公开关键人联系方式 → D3（News Parser）是辅助路径
主力人员发现 = D1（LinkedIn 公开搜索）+ D4（手工导入）
```

---

### Task 3-D1：DuckDuckGo LinkedIn Search（新建）

**文件：**
- 创建：`BRV/phase-2/linkedin-search/src/search.py`
- 创建：`BRV/phase-2/linkedin-search/tests/test_search.py`

**小任务：**

- [ ] **D1-1：搜索 URL 构造 RED + GREEN**

构造 DuckDuckGo 搜索 URL：`"EMSTEEL" site:linkedin.com/in`

- [ ] **D1-2：搜索结果解析 RED + GREEN**

从搜索结果 HTML 中提取 linkedin.com/in 的 URL。

- [ ] **D1-3：Profile 信息提取 RED + GREEN**

对每个 LinkedIn URL 打开页面，提取 `<title>` 中的 name/title。

- [ ] **D1-4：多搜索词扩展**

按职位关键词生成多组搜索词：procurement/supply chain/sourcing/purchasing。

- [ ] **D1-5：限速与数量上限**

每公司最多 5 个搜索词，每搜索结果 3-5 条 profile，最多返回 10 个 PERSON_CANDIDATE。

- [ ] **D1-6：运行全部测试**

- [ ] **CHECKPOINT D1**

自审清单：
```text
□ 是否限制每公司最大搜索数？
□ 搜索结果是否 dedup？
□ profile URL 去重？
□ 如果 DDG 被限流是否有降级策略？
□ 提取的 name/title 是否正确去除了 HTML 标签？
```

---

### Task 3-D2：Email Pattern Resolver（集成）

**文件：**
- 修改：`BRV/phase-2/mx-check/src/email_pattern.py`

**小任务：**

- [ ] **D2-1：已知 format + 新人名 → 推测邮箱 RED + GREEN**

- [ ] **D2-2：MX + holehe 验证链 RED + GREEN**

- [ ] **D2-3：置信度计算 RED + GREEN**

```text
domain_match +20
pattern_match +30
mx_exists +20
holehe_registered +20
noise_penalty -10 (if info@/sales@ etc.)
```

- [ ] **D2-4：运行全部测试**

---

### Task 3-D3：官网 News 页面人名提取（辅助）

**文件：**
- 创建：`BRV/phase-2/website-crawler/src/news_parser.py`
- 创建：`BRV/phase-2/website-crawler/tests/test_news.py`

**小任务：**

- [ ] **D3-1：News 页面发现**

从 theHarvester hosts 中筛选 `/news` `/media` `/press` 路径。

- [ ] **D3-2：人名 + 职位正则提取**

常见模式：`"David Brown, Procurement Manager"` / `"appoints David Brown as"`

- [ ] **D3-3：运行测试**

---

### Task 3-D4：Human-Assisted LinkedIn Importer（Dashboard 侧）

**小任务：**

- [ ] **D4-1：Dashboard 新增 LinkedIn URL 输入框**
- [ ] **D4-2：后端 API 接收 LinkedIn URL → 提取 name/title/company**
- [ ] **D4-3：自动触发邮箱推测 + MX + holehe 验证链**
- [ ] **D4-4：结果展示在 Dashboard**

---

# 6. Phase 3-E：整合与交付

---

### Task 3-E1：RealRunner DAG 升级

**文件：**
- 修改：`BRV/phase-1/pipeline/phase1-dag.yaml` → 新建 `realrunner-dag.yaml`

**小任务：**

- [ ] **E1-1：新建 realrunner-dag.yaml**
- [ ] **E1-2：注册新工具 node**
- [ ] **E1-3：DAG 无环 + stage 顺序检查**

---

### Task 3-E2：全量回归测试

**小任务：**

- [ ] **E2-1：Phase 1 全量测试回归（50 tests）**
- [ ] **E2-2：Phase 3-P1 全量测试回归（33 tests）**
- [ ] **E2-3：新增模块全量测试（预计 40+ tests）**
- [ ] **E2-4：总计 test count 确认，0 failure**

---

### Task 3-E3：最终交付文档

- [ ] **E3-1：更新 README.md 总和**
- [ ] **E3-2：写 RUNBOOK.md（快速启动指南）**
- [ ] **E3-3：写 BUG_PREVENTION.md（常见坑和自检清单）**

---

# 7. 实施纪律

## 7.1 TDD 要求

```text
每个函数 → 先写 RED 测试 → 运行确认失败 → 最小 GREEN → 运行确认通过
不得：先写实现再补测试
不得：跳过 RED 阶段
```

## 7.2 Checkpoint 要求

```text
每个 CHECKPOINT 后暂停 → 汇报「多了什么 / 修改了什么 / 已验证 / 下一步」
不跳过任何一个 CHECKPOINT
```

## 7.3 Bug 自审清单（每个任务完成后必查）

```text
□ 是否有未处理的 None/空字符串/空列表？
□ 是否有硬编码路径（如 /home/agent/...）而非相对路径？
□ 是否有 Python 3.13 不兼容的语法？
□ 是否有 subprocess 未设置 timeout？
□ 是否有外部命令（如 dig）不存在时的降级？
□ 是否有速率限制遗漏？
□ 是否有 robots.txt 未检查？
□ 是否有 HTML 原文存储？（不应存）
□ 是否有外部邮箱（gmail/yahoo）被误提取？
□ 是否有输出中包含密码/token？
```

## 7.4 回滚规则

```text
每个 Phase 独立工作目录 → 出问题可独立回滚
不修改 URL Manager 主项目
不写 leads.db（Phase 3-E 之前）
所有新依赖在隔离 venv 中
```

---

# 8. 任务跟踪表

| ID | 任务 | 预计时间 | 测试数 | 前置依赖 |
|---|---|---|---|---|
| 3-A1 | MX Check | 15min | 4 | — |
| 3-A2 | holehe Adapter | 15min | 4 | — |
| 3-A2b | toutatis 评估 | 20min | — | — |
| 3-A3 | Email Pattern Learner | 30min | 6 | — |
| 3-B1 | Website Crawler | 60min | 10 | — |
| 3-B2 | harvester+Crawler 集成 | 20min | 4 | 3-B1 |
| 3-C1 | Scrapling 评估 | 60min | — | — |
| 3-C2 | CloakBrowser 评估 | 30min | — | — |
| 3-D1 | DDG LinkedIn Search | 60min | 8 | 3-C1=KEEP 或 3-C2=KEEP |
| 3-D2 | Email Pattern Resolver | 20min | 4 | 3-A3+3-D1 |
| 3-D3 | News Parser | 20min | 3 | 3-B1 |
| 3-D4 | LinkedIn Importer | 30min | — | — |
| 3-E1 | DAG 升级 | 15min | 6 | 全部 |
| 3-E2 | 全量回归 | 15min | — | 全部 |
| 3-E3 | 文档 | 15min | — | 全部 |

---

# 9. 文档版本记录

| 版本 | 日期 | 变更 |
|---|---|---|
| V1 | — | 初始整合 |
| V2 | — | 逻辑修正（自审发现） |
| V3 | 2026-06-05 | 正式发布版，整合以下分析文档：扩充升级方案、外部工具与爬虫引擎分析总结、总体实施路线图、CloakBrowser/Scrapling 定位分析、LinkedIn 工具融合分析、官网真实价值分析 |
