# 🔍 BRV Intelligence Engine

**B2B OSINT Pipeline — 从公司域名一键获取联系人信息**

[![Tests](https://img.shields.io/badge/tests-49%2F49-brightgreen)](https://github.com/bigrun3303/brv-intelligence/actions)
[![Docker](https://img.shields.io/badge/docker-ready-blue)](https://github.com/bigrun3303/brv-intelligence)
[![License](https://img.shields.io/badge/license-MIT-green)](LICENSE)

---

## 简介

BRV（Business Reconnaissance & Verification）是一个可 Docker 一键部署的 OSINT 情报采集引擎，输入公司域名即可自动运行 4 阶段 Pipeline：

```
crawler → harvester → mx_check → email_pattern
```

目标用户：B2B 外贸从业者（钢材/金属产品），目标市场中东/非洲/东南亚/南美。

---

## 快速开始（Docker）

```bash
# 1. 克隆
git clone https://github.com/bigrun3303/brv-intelligence.git
cd brv-intelligence

# 2. 配置（可选，使用默认值可跳过）
cp .env.example .env

# 3. 启动
docker compose up -d

# 4. 访问
# Dashboard: http://localhost:8502
# API:       http://localhost:8503/api/health

# 5. 可选：加载演示数据
docker compose exec brv python /app/scripts/seed_demo_data.py
```

---

## 架构

```
┌─────────────────────────────────────────────┐
│              Docker Container                │
│                                               │
│  ┌──────────────┐  ┌──────────────────────┐  │
│  │ Streamlit    │  │ FastAPI (port 8503)  │  │
│  │ (port 8502)  │  │   ┌────────────────┐ │  │
│  │              │──│   │ /api/health     │ │  │
│  │  1_研究.py   │  │   │ /api/research   │ │  │
│  │  2_数据库.py │  │   │ /api/companies  │ │  │
│  │  3_工作流.py │  │   │ /api/runs       │ │  │
│  │  4_调查工作台│  │   └────────────────┘ │  │
│  └──────────────┘  └──────────┬───────────┘  │
│                                │              │
│                    ┌───────────▼───────────┐  │
│                    │    cli_research.py     │  │
│                    │  ┌──────────────────┐ │  │
│                    │  │ crawler          │ │  │
│                    │  │ theHarvester     │ │  │
│                    │  │ mx_check         │ │  │
│                    │  │ email_pattern    │ │  │
│                    │  └──────────────────┘ │  │
│                    └───────────┬───────────┘  │
│                                │              │
│                    ┌───────────▼───────────┐  │
│                    │   SQLite (brv.db)     │  │
│                    │   12 tables, v2 schema │  │
│                    └───────────────────────┘  │
└─────────────────────────────────────────────┘
```

## API 端点

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/health` | 健康检查 + schema 验证 |
| POST | `/api/research` | 触发研究 Pipeline |
| GET | `/api/runs` | 查看运行历史 |
| GET | `/api/companies` | 公司列表 |
| GET | `/api/companies/{id}` | 公司详情 |
| PUT | `/api/companies/{id}` | 更新公司 |
| DELETE | `/api/companies/{id}` | 删除公司 |
| GET | `/api/companies/{id}/contacts` | 联系方式列表 |
| GET | `/api/companies/{id}/people` | 人员列表 |
| POST | `/api/cases` | 创建调查案件 |
| GET | `/api/cases/{id}/workbench` | 案件工作台 |
| GET | `/api/export/companies` | 导出 CSV |

## 工具矩阵

| 工具 | 状态 | 阶段 | 安装方式 |
|------|------|------|---------|
| Website Crawler | ✅ KEEP | crawler | venv 内 |
| theHarvester | ✅ KEEP | harvester | pip install |
| MX Check | ✅ KEEP | mx_check | venv 内 |
| Email Pattern | ✅ KEEP | email_pattern | venv 内 |
| holehe | ✅ KEEP | email 验证 | pip install |
| PhoneInfoga | ✅ KEEP | 电话验证 | 预编译二进制 |
| CrossLinked | ⏸ DEFER | LinkedIn | — |
| EmailFinder | ⏸ DEFER | 邮箱搜索 | — |
| Scrapling | ⏸ DEFER | 浏览器爬虫 | — |

## 故障排除

| 症状 | 解决 |
|------|------|
| Dashboard 打不开 | `docker compose ps` 确认容器 Running |
| 研究失败 | `docker compose logs brv` 查看错误 |
| DB 为空 | `docker compose exec brv python /app/scripts/seed_demo_data.py` |
| MX check 超时 | 目标域名无 MX 记录（正常现象） |
| harvester 失败 | 检查网络连接，部分源需外网访问 |

## 开发

```bash
# 本地开发（不通过 Docker）
cd phase-2/dashboard
../website-crawler/.venv/bin/python cli_research.py bonn-group.com

# 运行测试
cd data_base
../phase-2/mx-check/.venv/bin/python -m pytest test_brv_db.py test_db_isolation.py -q
cd ../backend
../phase-2/website-crawler/.venv/bin/python -m pytest tests/ -q
```

## 安全提示

- CORS 配置为 `allow_origins=["*"]`（适用于本地 Docker 部署）
- 如部署到公网，请修改 `backend/api.py:30`
- 不要将 `.env` 提交到 Git（已在 .gitignore 中）
- 本工具仅供**个人学习使用**，不用于商业用途

## License

MIT — 详见 [LICENSE](LICENSE)
