# BRV Intelligence Dashboard — 设计方案

> **版本：1.0**  
> **状态：仅供设计审查，不进行代码实施**  
> **目标：一个 Streamlit 单文件 Dashboard，输入公司域名/名称，自动研究公司画像、发现关键决策人、展示联系方式与证据链**

---

## 一、理想 vs 现实

```text
理想状态：
  输入公司域名 → 一键完成所有分析 → 3 秒内展示完整报告
  有完整的决策人姓名、职位、邮箱、电话、LinkedIn
  每条信息 100% 可信，有证据来源
  Dashboard 动画流畅、交互自然、视觉专业

现实状态：
  需要分步执行（theHarvester → Crawler → MX → LinkedIn → 评分）
  每步耗时 3-8 秒，全程约 30-60 秒
  决策人信息依赖 LinkedIn 公开页面（可能被 authwall 拦截）
  邮箱推测 ≠ 真实邮箱（需人工验证）
  Dashboard 可做到：操作简单、信息清晰、来源可追溯
```

---

## 二、视觉布局

```
┌──────────────────────────────────────────────────────────────┐
│  🔍 BRV Intelligence                  [⚙️设置] [📊报告] [🗄️]│
├────────────┬─────────────────────────────────────────────────┤
│ RESEARCH   │                                                 │
│            │   ┌─────────────────────────────────────────┐  │
│ 域名:      │   │ 🏢 Bonn Metal Construction Industries   │  │
│ [________] │   │    bonn-group.com  │  UAE                │  │
│            │   │    Leading Cable Management Solutions    │  │
│ [🔍 研究]  │   │                                          │  │
│            │   │  📊 目标匹配度：72/100 ●●●●●●○○○○        │  │
│ ─────────  │   │  📞 +971 4 880 1979    📧 info@bonn...   │  │
│            │   │  🔗 LinkedIn 19员工 / Facebook / Instagram│  │
│ 📋 历史记录 │   │  📍 Dubai, UAE                          │  │
│            │   │  └─────────────────────────────────────┘  │
│ EMSTEEL    │   │                                           │
│ Pentamena  │   │  ┌─────────────────────────────────────┐  │
│ Bonn Metal │   │  │ 🔑 关键决策人 (3)          ⭐ 优先    │  │
│            │   │  │                                      │  │
│            │   │  │ ┌──────────────────────────────────┐ │  │
│            │   │  │ │ ⭐ David Brown                   │ │  │
│            │   │  │ │    Procurement Manager           │ │  │
│            │   │  │ │    🟢 高匹配 (92%)  置信度: 78%  │ │  │
│            │   │  │ │    📧 david.brown@bonn-group.com │ │  │
│            │   │  │ │       推测中 · MX✅ · holehe⏳    │ │  │
│            │   │  │ │    🔗 linkedin.com/in/david-brown│ │  │
│            │   │  │ │    [复制信息] [标记无效]          │ │  │
│            │   │  │ └──────────────────────────────────┘ │  │
│            │   │  │                                      │  │
│            │   │  │ ┌──────────────────────────────────┐ │  │
│            │   │  │ │    Sarah Ali                     │ │  │
│            │   │  │ │    Supply Chain Manager          │ │  │
│            │   │  │ │    🟡 中匹配 (75%)  置信度: 61%  │ │  │
│            │   │  │ │    📧 sarah.ali@bonn-group.com   │ │  │
│            │   │  │ └──────────────────────────────────┘ │  │
│            │   │  └─────────────────────────────────────┘  │
│            │  │                                            │
│            │  │  ┌─────────────────────────────────────┐  │
│            │  │  │ 📋 证据链                             │  │
│            │  │  │  theHarvester  → 2 hosts, 7 URLs     │  │
│            │  │  │  Crawler       → 1 email, 2 phones   │  │
│            │  │  │  DDG Search    → 4 LinkedIn profiles │  │
│            │  │  │  LinkedIn Imp  → 2 people extracted  │  │
│            │  │  │  MX Check      → ✅ bonn-group.com   │  │
│            │  │  │  Email Pattern → first.last (推测)   │  │
│            │  │  └─────────────────────────────────────┘  │
│            │  │                                            │
└────────────┴─────────────────────────────────────────────────┘
```

---

## 三、交互流程

```text
① 用户在左侧栏输入 "bonn-group.com"
② 点击 "🔍 研究" 按钮
③ Dashboard 进入运行状态：
   ┌────────────────────────────────┐
   │  🔄 正在研究 bonn-group.com... │
   │  ████████░░░░░░░░░░ 40%        │
   │  ✅ theHarvester    完成 (2s)   │
   │  🔄 Crawler         进行中...   │
   │  ⏳ MX Check        等待中      │
   │  ⏳ DDG Search       等待中      │
   │  ⏳ LinkedIn Import  等待中      │
   │  ⏳ Scoring          等待中      │
   └────────────────────────────────┘
④ 30-60 秒后，结果显示在右侧
⑤ 每条关键人信息可展开/折叠
⑥ 点击 "📋 证据链" 可展开看每条来源
⑦ 每条信息旁有操作按钮：[复制][标记无效][导出]
```

---

## 四、组件结构

```text
dashboard.py
├── 左侧栏 (st.sidebar)
│   ├── 研究功能区
│   │   ├── text_input("公司域名/官网")
│   │   ├── text_input("公司名称（可选）")
│   │   ├── selectbox("国家", ["自动检测", "UAE", "Saudi Arabia", ...])
│   │   └── button("🔍 开始研究")
│   │
│   ├── LinkedIn 导入区
│   │   ├── text_area("粘贴 LinkedIn URL")
│   │   └── button("📥 导入人物")
│   │
│   ├── 分隔线
│   │
│   └── 历史记录区
│       └── selectbox("最近研究", [...])
│
├── 主内容区 (st.columns)
│   ├── 顶部横幅
│   │   ├── st.header("公司名")
│   │   ├── st.caption("域名 · 国家")
│   │   ├── st.progress(score/100) "目标匹配度"
│   │   └── st.metric × 4（邮箱数、电话数、人员数、MX状态）
│   │
│   ├── 关键决策人卡片区
│   │   ├── st.expander("👤 人员名 - 职位")  × N
│   │   │   ├── 职位匹配度徽章
│   │   │   ├── 置信度进度条
│   │   │   ├── 邮箱行（类型 + 状态 + 操作按钮）
│   │   │   └── LinkedIn 链接
│   │   │
│   │   └── 空状态引导（当无人员时）
│   │
│   └── 证据链区
│       ├── st.expander("📋 证据链")
│       │   └── st.dataframe（工具名、状态、结果摘要、时间）
```

---

## 五、技术架构

```text
┌──────────────────────────────────────────────────┐
│              dashboard.py (Streamlit)             │
│                                                   │
│  ┌─────────┐  ┌──────────┐  ┌───────────────┐   │
│  │ 研究引擎 │  │ LinkedIn │  │ 数据库操作     │   │
│  │          │  │ 导入器   │  │               │   │
│  │ crawler  │  │ ddg      │  │ sqlite3       │   │
│  │ mx_check │  │ cloakbr. │  │ brv.db 读写   │   │
│  │ harvester│  │ importer │  │               │   │
│  └─────────┘  └──────────┘  └───────────────┘   │
│                                                   │
│  所有后端模块通过 sys.path.insert import 调用      │
│  无 API 层，无 HTTP，纯 Python 导入                │
└──────────────────────────────────────────────────┘
```

---

## 六、分 Slice 交付计划

### Slice 1：最小可用 — "输入域名，看见结果"

```text
目标：
  输入域名 → Crawler 抓取 → 显示邮箱/电话/社媒/标题 → 写入 brv.db

交互：
  域名输入框 → 按钮 → 结果卡片

不做的：
  theHarvester、MX、LinkedIn、人员、评分、证据链

验收标准：
  输入 bonn-group.com → 看到 1 邮箱 + 2 电话 + 3 社媒
  输入 pentamena.com → 看到 2 邮箱 + 1 电话 + 3 社媒
```

### Slice 2：加入 theHarvester + MX + Email Pattern

```text
目标：
  扩展为基础情报：hosts/IPs/MX 状态/邮箱格式

交互：
  研究进度条（分步显示）
  新增"MX 状态"徽章
  新增"域名信息"卡片

验收标准：
  bonn-group.com → hosts:2, MX:✅, pattern:unknown
  emsteel.com → hosts:4+, MX:✅, pattern:first.last
```

### Slice 3：加入 LinkedIn 搜索 + 导入

```text
目标：
  DDG 搜索 → 展示 LinkedIn profile URL → 用户手动粘贴 → 提取 → 显示人物

交互：
  "搜索 LinkedIn" 按钮
  搜索结果表（可选中）
  粘贴 URL → 提取人物 → 人物卡片

验收标准：
  pentamena → 搜索到 10 条 LinkedIn → 可选中导入
  bonn-group → 搜索到 4 条 → 导入后显示姓名+职位
```

### Slice 4：评分 + 证据链

```text
目标：
  四维评分可视化
  每条信息可追溯来源工具/URL/时间

交互：
  评分圆环/进度条
  证据链可折叠表格
  每条联系人可标记状态
```

---

## 七、运行命令

```bash
# 安装 Streamlit（一次性）
pip install streamlit

# 启动 Dashboard
cd /home/agent/.hermes/BIGRUN/codelife/hermes/BRV/phase-2/dashboard
streamlit run dashboard.py --server.port 8502

# 浏览器打开
http://localhost:8502
```

---

## 八、设计决策

| 决策 | 原因 |
|---|---|
| Streamlit 而非 Gradio | 支持复杂布局、expander、progress bar、 sidebar |
| 单文件 dashboard.py | 初期不拆多文件，保持简单 |
| 直接 import 后端模块 | 不加 API 层，减少调用链 |
| sys.path.insert 而非 pip install | 后端模块不打包，直接引用 |
| 使用 website-crawler 的 venv | 包含 requests/bs4 等所有依赖 |
| brv.db 直连 | 免配免 API，Dashboard 独占读写 |
| 分 4 个 Slice | 每 Slice 可独立验收，逐步叠加功能 |
