# BRV 数据库设计计划

> **版本：** 2.0  
> **路径：** `BRV/data_base/brv.db`  
> **WSL 路径：** `/home/agent/.hermes/BIGRUN/codelife/hermes/BRV/data_base/brv.db`  
> **Windows 映射：** `D:\BIGRUN\codelife\hermes\hermes-web-ui-docker\hermes_data\BIGRUN\codelife\hermes\BRV\data_base\brv.db`  
> **引擎：** SQLite  

---

## 0. 设计原则

```text
1. 单文件数据库（brv.db），零配置
2. 每张表独立清晰，不与 URL Manager 混用
3. 每条记录可追溯来源（source_run_id）
4. schema_version 表支持平滑升级
5. 所有时间使用 ISO 8601 UTC
```

---

## 1. 表结构

### 1.1 schema_version（升级预设）

```sql
CREATE TABLE IF NOT EXISTS schema_version (
    version INTEGER PRIMARY KEY,
    applied_at TEXT NOT NULL,
    description TEXT
);
```

**升级方式：** 每次 schema 变更追加一条新版本号，初始化脚本检测版本号决定执行哪些迁移。

---

### 1.2 brv_companies（公司主表）

```sql
CREATE TABLE IF NOT EXISTS brv_companies (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    domain TEXT NOT NULL UNIQUE,
    name TEXT,
    website TEXT,
    country TEXT,
    description TEXT,
    employee_count INTEGER,
    industry_tags TEXT,             -- JSON array
    theharvester_hosts TEXT,        -- JSON array
    theharvester_ips TEXT,
    theharvester_urls TEXT,
    status TEXT DEFAULT 'pending',  -- pending/researched/verified/noise
    first_seen TEXT NOT NULL,
    last_updated TEXT NOT NULL
);
```

---

### 1.3 brv_contacts（联系方式）

```sql
CREATE TABLE IF NOT EXISTS brv_contacts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    company_id INTEGER NOT NULL,
    type TEXT NOT NULL,             -- email/phone/social
    value TEXT NOT NULL,
    subtype TEXT,                   -- generic/personal/mobile/landline/linkedin/facebook
    source TEXT NOT NULL,           -- website_crawler/theharvester/linkedin_import
    source_url TEXT,
    confidence REAL DEFAULT 1.0,
    created_at TEXT NOT NULL,
    FOREIGN KEY (company_id) REFERENCES brv_companies(id) ON DELETE CASCADE
);
```

---

### 1.4 brv_people（人员）

```sql
CREATE TABLE IF NOT EXISTS brv_people (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    company_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    title TEXT,
    linkedin_url TEXT UNIQUE,
    source TEXT NOT NULL,
    source_url TEXT,
    confidence REAL DEFAULT 0.5,
    email_candidate TEXT,
    email_confidence REAL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (company_id) REFERENCES brv_companies(id) ON DELETE CASCADE
);
```

---

### 1.5 brv_evidence（证据链）

```sql
CREATE TABLE IF NOT EXISTS brv_evidence (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    company_id INTEGER,
    person_id INTEGER,
    contact_id INTEGER,
    tool_name TEXT NOT NULL,
    evidence_type TEXT NOT NULL,
    url TEXT,
    snippet TEXT,
    created_at TEXT NOT NULL,
    FOREIGN KEY (company_id) REFERENCES brv_companies(id) ON DELETE SET NULL,
    FOREIGN KEY (person_id) REFERENCES brv_people(id) ON DELETE SET NULL,
    FOREIGN KEY (contact_id) REFERENCES brv_contacts(id) ON DELETE SET NULL
);
```

---

### 1.6 brv_source_runs（工具运行记录）

```sql
CREATE TABLE IF NOT EXISTS brv_source_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    company_id INTEGER NOT NULL,
    tool_name TEXT NOT NULL,
    status TEXT NOT NULL,
    started_at TEXT,
    finished_at TEXT,
    error_message TEXT,
    summary TEXT,                   -- JSON
    FOREIGN KEY (company_id) REFERENCES brv_companies(id) ON DELETE CASCADE
);
```

---

### 1.7 brv_scores（评分）

```sql
CREATE TABLE IF NOT EXISTS brv_scores (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    company_id INTEGER NOT NULL UNIQUE,
    infrastructure_score REAL DEFAULT 0,
    contact_score REAL DEFAULT 0,
    people_score REAL DEFAULT 0,
    evidence_score REAL DEFAULT 0,
    total_score REAL DEFAULT 0,
    recommendation TEXT,
    created_at TEXT NOT NULL,
    FOREIGN KEY (company_id) REFERENCES brv_companies(id) ON DELETE CASCADE
);
```

---

## 2. 路径配置

```text
WSL/Docker 环境：/home/agent/.hermes/BIGRUN/codelife/hermes/BRV/data_base/brv.db
Windows 实际位置：D:\BIGRUN\codelife\hermes\hermes-web-ui-docker\hermes_data\BIGRUN\codelife\hermes\BRV\data_base\brv.db

在 WSL/Docker 中操作时使用 Linux 路径。
在 Windows 中通过 Streamlit Dashboard 访问时，也使用 Docker 内的 Linux 路径。
```

---

## 3. 升级预设

```text
当前 schema_version = 2

未来升级方式：
1. 在 init_db.py 中追加迁移函数 migrate_v1_to_v2()
2. 检测 schema_version 表当前版本
3. 执行所有未应用的迁移
4. 写入新版本号

迁移示例：
  v1→v2: ALTER TABLE brv_people ADD COLUMN phone TEXT;
  v2→v3: CREATE TABLE brv_email_validations (...);
```

---

## 4. 初始化流程

```bash
cd BRV/data_base
python3 init_db.py
```

init_db.py 自动：
1. 创建 data_base 目录
2. 创建所有表
3. 写入 schema_version = 1
4. 执行所有待应用迁移
5. 验证表结构完整性
```

---

## 5. 与 URL Manager 的关系

```text
原 URL Manager 使用：leads.db（不动它）
BRV 新数据库使用：  brv.db（全新独立）

两个数据库互不干扰。
brv.db 设计为 Streamlit Dashboard 的后端数据库。
```

---

## 6. v2 升级 (applied via init_db.py migrate_v1_to_v2)

> **Schema version: 2**

### 6.1 brv_email_patterns (新增表)

```sql
CREATE TABLE brv_email_patterns (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    company_id INTEGER NOT NULL UNIQUE,
    pattern TEXT NOT NULL,          -- 'first.last' | 'flast' | 'first' | 'unknown'
    confidence REAL DEFAULT 0.0,
    examples TEXT,                  -- JSON array of known emails
    last_learned TEXT NOT NULL,
    FOREIGN KEY (company_id) REFERENCES brv_companies(id) ON DELETE CASCADE
);
```

### 6.2 现有表新增列

| 表 | 新增列 | 类型 | 用途 |
|----|--------|------|------|
| brv_contacts | verification_status | TEXT DEFAULT 'raw' | raw/candidate/mx_verified/holehe_verified/verified/invalid |
| brv_contacts | last_verified_at | TEXT | ISO 8601 |
| brv_people | department | TEXT | procurement/sales/engineering/executive/... |
| brv_people | seniority | TEXT | c_level/director/manager/senior/staff/intern |
| brv_companies | address, city | TEXT | 公司地址 |
| brv_companies | maps_url | TEXT | Google Maps URL |
| brv_companies | linkedin_company_url | TEXT | LinkedIn 公司页面 |
| brv_companies | linkedin_employee_count | INTEGER | LinkedIn 员工数 |
| brv_companies | linkedin_industry | TEXT | LinkedIn 行业分类 |
| brv_source_runs | run_group_id | TEXT | 运行分组 ID |

### 6.3 新增去重索引

```sql
CREATE UNIQUE INDEX idx_contacts_dedup ON brv_contacts(company_id, type, value);
CREATE UNIQUE INDEX idx_evidence_dedup ON brv_evidence(company_id, COALESCE(person_id,0), tool_name, evidence_type);
CREATE UNIQUE INDEX idx_people_linkedin ON brv_people(linkedin_url) WHERE linkedin_url IS NOT NULL;
```
