# ERP 项目管理图谱系统 — 技术设计方案


---

## 一、技术栈

| 层 | 技术 | 说明 |
|----|------|------|
| 后端框架 | Flask 3.0+ | 应用工厂模式，Blueprint 路由 |
| 后端语言 | Python 3.11+ | uv 包管理 |
| 前端框架 | Vue 3 + Vite | Composition API |
| 前端路由 | Vue Router 4 | HTML5 History 模式 |
| HTTP 客户端 | Axios | 统一拦截器 + 重试 |
| 图谱存储 | NetworkX + JSON | 本地文件存储，零外部依赖 |
| 图谱可视化 | D3.js | 力导向图 |
| LLM | OpenAI SDK 格式 | 支持任意兼容 API |
| 数据持久化 | 文件系统 JSON | 无数据库，按项目分目录 |
| 进程启动 | concurrently | 前后端同时启动 |

---

## 二、项目目录结构

```
custerp/
├── .env                          # 环境变量
├── .env.example                  # 环境变量模板
├── .gitignore
├── package.json                  # 根 package（concurrently）
├── docs/                         # 文档目录
│   ├── requirements.md           # 需求文档
│   ├── design.md                 # 技术设计（本文件）
│   └── changelog.md              # 沟通与进展日志
├── backend/
│   ├── run.py                    # Flask 启动入口
│   ├── pyproject.toml            # Python 依赖
│   ├── requirements.txt          # pip 兼容依赖
│   ├── app/
│   │   ├── __init__.py           # Flask 应用工厂
│   │   ├── config.py             # 配置类
│   │   ├── api/
│   │   │   ├── __init__.py       # Blueprint 注册
│   │   │   ├── project.py        # 项目立项 API
│   │   │   ├── task.py           # 任务管理 API
│   │   │   ├── daily_report.py   # 日报 API
│   │   │   ├── dashboard.py      # 看板 API
│   │   │   └── graph.py          # 图谱查询 API
│   │   ├── services/
│   │   │   ├── __init__.py
│   │   │   ├── networkx_graph.py      # NetworkX 图谱服务（主要使用）
│   │   │   ├── graph_builder.py       # Zep 图谱构建（保留作为参考）
│   │   │   ├── ontology_registry.py   # 固定本体定义（硬编码）
│   │   │   ├── project_analyzer.py    # LLM 解析项目信息 + 构建初始图谱
│   │   │   ├── task_decomposer.py     # LLM 任务拆解（限制5个任务）
│   │   │   ├── cost_calculator.py     # 成本计算引擎（支持外部人员提取）
│   │   │   ├── profit_calculator.py   # 利润率计算引擎（成本选择逻辑）
│   │   │   ├── risk_analyzer.py       # 风险识别与更新
│   │   │   ├── daily_report_parser.py      # 日报文本解析（新增）
│   │   │   ├── daily_report_processor.py   # 日报联动处理（自动风险解决）
│   │   │   ├── project_summarizer.py       # 项目总结服务（新增）
│   │   │   └── text_processor.py      # 文本分块
│   │   ├── models/
│   │   │   ├── __init__.py
│   │   │   ├── project.py        # Project 模型 + ProjectManager
│   │   │   ├── erp_task.py       # 任务模型
│   │   │   ├── daily_report.py   # 日报模型
│   │   │   ├── profit_model.py   # 利润率模型
│   │   │   ├── risk.py           # 风险模型
│   │   │   └── async_task.py     # 异步任务管理
│   │   └── utils/
│   │       ├── __init__.py
│   │       ├── llm_client.py     # LLM 客户端封装
│   │       ├── file_parser.py    # 文件解析（PDF/MD/TXT）
│   │       ├── zep_paging.py     # Zep 分页工具
│   │       ├── logger.py         # 日志
│   │       └── retry.py          # 重试机制
│   ├── uploads/                  # 上传文件
│   └── logs/                     # 日志文件
├── frontend/
│   ├── package.json
│   ├── vite.config.js            # Vite 配置（proxy /api → 5001）
│   ├── index.html
│   └── src/
│       ├── main.js
│       ├── App.vue
│       ├── router/index.js
│       ├── api/
│       │   ├── index.js          # axios 实例
│       │   ├── project.js
│       │   ├── task.js
│       │   ├── dailyReport.js
│       │   └── dashboard.js
│       ├── views/
│       │   ├── Home.vue              # 首页（项目列表）
│       │   ├── ProjectSetup.vue      # 项目立项向导
│       │   ├── ProjectDashboard.vue  # 项目看板
│       │   ├── TaskDetail.vue        # 任务详情
│       │   └── DailyReportForm.vue   # 日报提交
│       └── components/
│           ├── GraphPanel.vue        # D3.js 图谱可视化
│           ├── ProjectCard.vue       # 项目卡片
│           ├── TaskBoard.vue         # 任务看板
│           ├── CostChart.vue         # 成本分析图表
│           ├── ProfitGauge.vue       # 利润率仪表盘
│           ├── RiskList.vue          # 风险列表（红色视觉标识）
│           ├── MemberStats.vue       # 人员参与统计（新增）
│           ├── DailyReportList.vue   # 日报列表
│           └── ProgressTracker.vue   # 异步任务进度
└── data/                         # 数据存储目录
    └── projects/                 # 项目数据
        └── {project_id}/
            ├── project.json      # 项目元数据
            └── graph.json        # NetworkX 图谱数据
```

---

## 三、API 接口设计

统一返回格式：`{success: bool, data?: any, error?: string, message?: string}`

### 3.1 项目模块 `/api/project`

| Method | Path | 说明 |
|--------|------|------|
| POST | `/create` | 上传项目信息文件，自动解析并构建图谱（同步或异步） |
| GET | `/{project_id}` | 获取项目详情 |
| GET | `/list` | 项目列表 |
| DELETE | `/{project_id}` | 删除项目 |
| POST | `/{project_id}/bind-profit-model` | 绑定利润率模型 |
| GET | `/{project_id}/profit-history` | 利润率变化历史 |
| POST | `/{project_id}/summary` | 生成项目总结（所有任务完成后） |

### 3.2 任务模块 `/api/task`

| Method | Path | 说明 |
|--------|------|------|
| POST | `/{project_id}/decompose` | LLM 自动拆解任务（异步） |
| GET | `/{project_id}/list` | 项目任务列表 |
| GET | `/detail/{task_id}` | 任务详情 |
| PUT | `/{task_id}` | 更新任务 |
| DELETE | `/{task_id}` | 删除任务 |
| POST | `/{task_id}/assign` | 分配任务 |

### 3.3 日报模块 `/api/daily-report`

| Method | Path | 说明 |
|--------|------|------|
| POST | `/submit` | 提交日报文本，LLM 解析后触发联动 |
| GET | `/{project_id}/list` | 日报列表 |
| GET | `/{report_id}` | 日报详情 |

### 3.4 看板模块 `/api/dashboard`

| Method | Path | 说明 |
|--------|------|------|
| GET | `/{project_id}/overview` | 项目概览 |
| GET | `/{project_id}/cost-analysis` | 成本分析 |
| GET | `/{project_id}/members` | 人员参与统计 |
| GET | `/{project_id}/graph` | 图谱数据 |
| GET | `/{project_id}/graph/search` | 图谱语义搜索 |
| GET | `/{project_id}/risks` | 风险列表 |

### 3.5 异步任务 `/api/async-task`

| Method | Path | 说明 |
|--------|------|------|
| GET | `/{task_id}` | 查询异步任务进度 |

---

## 四、核心服务设计

### 4.1 本体注册（ontology_registry.py）

固定 11 个节点类型 + 14 个关系类型，硬编码为 Pydantic 模型。

**节点类型：**
1. Project - 项目
2. Person - 人员
3. Product - 产品/模块
4. Task - 任务
5. DailyReport - 日报
6. Risk - 风险
7. Customer - 客户
8. ProfitModel - 利润率模型
9. Strength - 项目优点
10. Improvement - 项目改进点
11. Asset - 可沉淀资产

**关系类型：**
1. MANAGED_BY - 项目由某人管理
2. HAS_MEMBER - 项目包含成员
3. USES_PRODUCT - 项目使用产品
4. HAS_TASK - 项目包含任务
5. HAS_RISK - 项目存在风险
6. BELONGS_TO - 项目属于客户
7. BOUND_MODEL - 项目绑定利润率模型
8. ASSIGNED_TO - 任务分配给人员
9. SUBMITTED_BY - 日报由人员提交
10. REPORT_FOR - 日报关联任务
11. DEPENDS_ON - 任务依赖任务
12. HAS_STRENGTH - 项目优点
13. NEEDS_IMPROVEMENT - 项目改进点
14. PRODUCES_ASSET - 项目产出资产

### 4.2 项目解析（project_analyzer.py）

**变更：** 项目创建时立即构建完整图谱，使用 NetworkX + JSON 存储

LLM 解析上传的项目信息文件，提取结构化 JSON 数据，并直接生成图谱节点和关系数据：
- 提取项目基本信息（名称、编号、金额、时间等）
- 提取并创建 Person 节点（项目经理 + 参与人员）
- 提取并创建 Customer 节点
- 提取并创建 Product 节点
- 提取并创建 ProfitModel 节点
- 识别并创建初始 Risk 节点（不添加到图谱，在任务分解时转换为任务）
- 建立所有关系（MANAGED_BY, HAS_MEMBER, BELONGS_TO, USES_PRODUCT, BOUND_MODEL）
- 将完整图谱数据写入 NetworkX，保存为 JSON 文件

### 4.3 任务拆解（task_decomposer.py）

LLM 根据项目目标、现有条件和团队成员，自动拆解为可执行任务列表，包含类型（人工/自动化）、预估工时、依赖关系、建议负责人。

**任务拆解规则：**
- 任务数量限制为最多 5 个
- 任务应该是高层次的关键任务，不要过于细化
- 自动将状态为 `open` 的风险项转换为任务，分配给项目经理
- 风险任务命名格式：`风险处理: {风险描述}`
- 分解后的任务自动更新到知识图谱

### 4.4 日报文本解析（daily_report_parser.py）

**新增服务：** 解析日报文本

LLM 解析用户提交的自然语言日报文本，提取结构化字段：
- 日期
- 提交人
- 所属任务
- 任务进度（百分比）
- 今日工作内容
- 风险/阻塞项
- 明日计划
- 工时（人工任务，单位：天）或 token 消耗（自动化任务）

### 4.5 日报联动处理（daily_report_processor.py）

日报提交后的完整处理链路：

```
提交日报文本
  → LLM 解析提取字段（daily_report_parser）
  → 保存日报记录
  → 计算当日成本（人工: 工时×单价 / 自动化: token×费率）
    - 人天单价优先级：日报 > 成员列表 > 默认 10000
    - 风险处理任务：提取外部人员成本（LLM）
  → 累加到任务成本和项目成本
  → 重算项目实际利润率（成本选择逻辑）
  → 将日报内容添加到 NetworkX 图谱（增量更新）
  → 自动风险解决检测：
    - 内容驱动：日报中同时出现风险描述和解决关键词
    - 进度驱动：风险处理任务进度达到 100%
  → 返回联动结果
```

### 4.6 利润率计算（profit_calculator.py）

每个项目绑定一个计算模型，支持：
- formula 类型：用户自定义公式，如 `(revenue - cost) / revenue`
- rule 类型：基于规则的计算

**成本选择逻辑：**
- 实际成本 ≤ 预估成本：使用预估成本计算（利润率保持稳定）
- 实际成本 > 预估成本：使用实际成本计算（反映超支情况，需记录超支原因）

计算过程完整记录，包含公式、参数值、步骤和结果。

### 4.7 成本计算（cost_calculator.py）

**人工任务成本：**
- 投入天数 × 人天单价
- 人天单价优先级：日报 `daily_rate` > 成员列表 > 默认 10000 元/天

**自动化任务成本：**
- token数 / 1,000,000 × ¥1

**风险处理任务成本：**
- 内部人员成本 + 外部人员成本
- 使用 LLM 从日报内容中提取外部人员信息（姓名、人天单价、工作天数）
- 自动计算外部人员成本并累加

### 4.8 项目总结（project_summarizer.py）

**新增服务：** 项目完成后生成总结

所有任务完成后，使用 LLM 生成项目总结，包含三个维度：
1. 做得好的点（标题、描述、分类）
2. 需要改进的点及改进方式（问题、建议、分类）
3. 可沉淀的资产（名称、类型、描述、复用场景）

总结内容自动入库到知识图谱：
- 创建 Strength、Improvement、Asset 节点
- 建立 HAS_STRENGTH、NEEDS_IMPROVEMENT、PRODUCES_ASSET 关系

---

## 五、前端路由

```
/                              → Home.vue              首页（项目列表）
/project/setup                 → ProjectSetup.vue      项目立项向导
/project/:projectId            → ProjectDashboard.vue  项目看板
/project/:projectId/task/:id   → TaskDetail.vue        任务详情
/project/:projectId/report     → DailyReportForm.vue   日报提交
```

---

## 六、看板布局

```
┌─────────────────────────────────────────────────────┐
│                   项目概览区                          │
│  项目名称 | 客户 | 项目经理 | 金额 | 周期            │
│  预估利润率: 35% [查看计算过程]                       │
│  实际利润率: 28% [查看计算过程]                       │
├──────────────────────┬──────────────────────────────┤
│     任务进度区        │        成本分析区             │
│  ┌─────────────────┐ │  预估成本: ¥325,000          │
│  │ 待开始  进行中  │ │  实际成本: ¥360,000          │
│  │ 已完成          │ │  ┌──────────────────┐        │
│  │ 任务列表...     │ │  │  成本趋势图表     │        │
│  │                 │ │  │  人工 vs 自动化   │        │
│  └─────────────────┘ │  └──────────────────┘        │
├──────────────────────┴──────────────────────────────┤
│     风险区            │        图谱可视化区           │
│  - 风险1 [高]        │  ┌──────────────────┐        │
│  - 风险2 [中]        │  │  D3.js 力导向图   │        │
│  - 风险3 [低]        │  │  节点 + 关系      │        │
│                      │  └──────────────────┘        │
└──────────────────────┴──────────────────────────────┘
```

---

## 七、实现优先级

### Phase 1: 骨架搭建
- 项目目录结构
- Flask 应用工厂 + 配置
- Vue 3 + Vite + 路由
- concurrently 启动脚本
- 健康检查接口

### Phase 2: 项目立项
- 文件上传 + 解析（file_parser）
- LLM 项目信息提取 + 自动构建初始图谱（project_analyzer）
- Zep 图谱创建 + 本体注册（ontology_registry + graph_builder）
- 项目 CRUD API
- 前端：首页 + 立项向导

### Phase 3: 任务管理
- LLM 任务拆解（task_decomposer）
- 任务 CRUD API
- 前端：任务看板

### Phase 4: 日报与成本
- 日报文本解析（daily_report_parser，新增）
- 日报提交 API + 联动处理
- 成本计算引擎
- 利润率计算引擎
- 前端：日报文本输入 + 成本图表 + 利润率仪表盘

### Phase 5: 看板与图谱
- 看板聚合 API（包括人员统计）
- D3.js 图谱可视化
- 风险列表
- 人员参与统计（MemberStats 组件）
- 前端：完整看板页面

---

## 八、参考代码

| 模块 |  参考文件 | 复用方式 |
|------|-------------------|---------|
| Flask 工厂 | `backend/app/__init__.py` | 直接参考模式 |
| 配置管理 | `backend/app/config.py` | 直接参考模式 |
| LLM 客户端 | `backend/app/utils/llm_client.py` | 复用代码 |
| 文件解析 | `backend/app/utils/file_parser.py` | 复用代码 |
| Zep 分页 | `backend/app/utils/zep_paging.py` | 复用代码 |
| 图谱构建 | `backend/app/services/graph_builder.py` | 参考模式，简化 |
| 本体注册 | `backend/app/services/ontology_generator.py` | 参考动态类创建方式 |
| 图谱可视化 | `frontend/src/components/GraphPanel.vue` | 参考 D3.js 实现 |
| API 封装 | `frontend/src/api/index.js` | 复用 axios 配置 |
| 异步任务 | `backend/app/models/task.py` | 复用 TaskManager |
| 启动脚本 | `package.json` | 复用 concurrently 配置 |
