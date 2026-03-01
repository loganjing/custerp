# 项目沟通与进展日志

---

## 2026-02-28（Day 1）

### 沟通内容

1. 分析了工程的整体架构（Flask + Vue 3 + Vite + Zep + D3.js）
2. 深入了解 PDF 解析方式（PyMuPDF 逐页提取文本）
3. 了解了本体生成机制（LLM 驱动，system prompt 约束 10 个实体类型 + 6-10 个关系）
4. 讨论了 vibe coding 复杂工程的方法论
5. 确定了新项目方向：ERP 项目管理图谱系统

### 需求梳理

用户分多轮描述了需求，核心要点：

- 每个项目建立一个图谱，记录项目全生命周期
- 上传项目信息文件 → 解析本体 → 构建图谱
- 项目立项时需要：基本信息、参与人员（含人天单价）、利润率模型
- LLM 自动拆解项目任务（人工任务 + 自动化任务）
- 每天必须提交日报（不是任务完成后才提交）
- 日报是成本核算的核心驱动：提交日报 → 计算成本 → 重算利润率 → 更新图谱 → 更新风险
- 人工成本 = 工时 × 人天单价；自动化成本 = token数 / 百万 × 1元
- 每个项目绑定利润率计算模型，计算过程透明可查
- 项目看板：概览 + 任务进度 + 成本分析 + 风险 + 图谱可视化

### 技术决策

- 技术栈：Flask + Vue 3 + Vite + Zep + D3.js
- 本体固定（8 节点 + 11 关系），不需要 LLM 动态生成
- 数据持久化使用文件系统 JSON 模式

### 产出物

- `docs/requirements.md` — 完整需求文档
- `docs/design.md` — 技术设计方案
- `docs/changelog.md` — 本文件

### 下一步

- 等待用户确认需求和设计方案
- 开始 Phase 1：骨架搭建

---

## 2026-03-01（Day 2）

### 需求变动

用户提出两个重要的需求调整：

#### 1. 项目导入后自动构建图谱

**原设计问题：**
- 项目信息文件上传后，图谱是空的
- 需要额外的步骤才能构建图谱

**新需求：**
- 项目信息文件导入后，立即自动解析并构建初始图谱
- 图谱应包含：
  - Project 节点（项目基本信息）
  - Person 节点（项目经理 + 所有参与人员）
  - Customer 节点（客户信息）
  - Product 节点（使用的产品/模块）
  - ProfitModel 节点（绑定的利润率模型）
  - Risk 节点（初始识别的风险项）
  - 以及所有相关的关系（MANAGED_BY, HAS_MEMBER, BELONGS_TO, USES_PRODUCT, BOUND_MODEL, HAS_RISK）

**技术实现调整：**
- `/api/project/create` 接口需要同步完成：文件上传 → 解析 → LLM 提取 → 构建图谱 → 返回结果
- 或者改为异步：上传后立即返回 project_id，后台异步处理，前端轮询进度

#### 2. 日报改为文本解析模式

**原设计：**
- 日报通过表单化录入（日期、提交人、任务、进度、工作内容、风险、明日计划等字段）

**新需求：**
- 日报改为提交一大段自然语言文本
- 文本中包含所有关键信息（类似原来的表单字段）
- 通过 LLM 自动解析文本，提取结构化字段：
  - 日期
  - 提交人
  - 所属任务
  - 任务进度
  - 今日工作内容
  - 风险/阻塞项
  - 明日计划
  - 工时（人工任务）或 token 消耗（自动化任务）

**技术实现调整：**
- 前端：DailyReportForm.vue 改为大文本框（textarea）
- 后端：新增 `daily_report_parser.py` 服务，使用 LLM 解析日报文本
- API 流程：提交文本 → LLM 解析 → 提取字段 → 保存 → 触发联动处理链

### 影响范围

**需要更新的文档：**
- `docs/requirements.md` - 更新日报提交方式
- `docs/design.md` - 更新 API 设计和服务模块

**需要调整的代码模块：**
- `backend/app/api/project.py` - 项目创建接口改为同步构建图谱
- `backend/app/services/project_analyzer.py` - 增强解析能力，直接生成图谱数据
- `backend/app/services/daily_report_parser.py` - 新增日报文本解析服务
- `backend/app/api/daily_report.py` - 调整接口接收文本而非结构化数据
- `frontend/src/views/DailyReportForm.vue` - 改为文本输入模式

#### 3. 项目看板增加人员参与统计

**新需求：**
- 在项目看板中新增"人员参与情况"区域
- 展示每个实际参与项目的人员的详细信息：
  - 参与时间总量（累计工时/天数）
  - 成本总量（该人员在本项目的总花费）
  - 主要作用/职责（从日报和任务中分析得出）
  - 参与的任务列表
  - 提交的日报数量

**技术实现：**
- 后端：`/api/dashboard/{project_id}/members` 新增接口，聚合人员数据
- 数据来源：
  - 从所有日报中统计每个人的工时和成本
  - 从任务分配中获取职责信息
  - LLM 分析该人员的日报内容，总结主要贡献
- 前端：新增 `MemberStats.vue` 组件，展示人员卡片列表

### 下一步

- ✅ 更新需求文档和设计文档
- ✅ 完成所有后端和前端代码调整
- ✅ 创建日报测试模板
- 测试新功能并修复问题

### 测试资源

创建了 5 个日报模板用于快速测试（位于 `docs/daily_report_templates/`）：
- `daily_report_template_1.md` - 人工任务（开发类）
- `daily_report_template_2.md` - 人工任务（测试类）
- `daily_report_template_3.md` - 人工任务（有风险）
- `daily_report_template_4.md` - 自动化任务
- `daily_report_template_5.md` - 简化版日报

---

## 2026-03-01（Day 2 - 下午）

### 功能优化

用户提出三个优化需求：

#### 1. 增加删除项目功能

**实现：**
- 后端已有删除接口：`DELETE /api/project/{project_id}`
- 前端已有删除按钮和确认对话框（Home.vue）
- 功能已完整，无需修改

#### 2. 提交日报后自动返回主页

**实现：**
- 修改 `frontend/src/views/DailyReportForm.vue`
- 在 `submitTextReport()` 和 `submitFormReport()` 中添加自动跳转逻辑
- 提交成功后延迟 1.5 秒显示结果，然后自动跳转到主页

#### 3. 数据存储目录调整

**原设计：**
- 数据存储在 `backend/uploads/erp_projects/` 目录下
- 所有项目数据混在一起

**新设计：**
- 在项目根目录创建 `data/` 目录
- 项目数据存储在 `data/projects/{project_id}/` 下
- 每个项目一个独立目录，包含：
  - `project.json` - 项目元数据
  - 其他项目相关文件

**实现：**
- 修改 `backend/app/config.py`：新增 `DATA_DIR` 配置
- 修改 `backend/app/models/project.py`：`PROJECTS_DIR` 改为 `Config.DATA_DIR/projects`
- 创建 `data/projects/` 目录结构
- 添加 `data/.gitignore` 忽略项目数据
- 迁移现有数据到新目录

### 目录结构

```
custerp/
├── data/
│   ├── .gitignore
│   └── projects/
│       ├── .gitkeep
│       ├── erp_3a186813aba9/
│       │   └── project.json
│       └── erp_bb7637b6a95e/
│           └── project.json
```

---

## 2026-03-01（Day 2 - 下午2）

### 知识图谱本体优化

**问题：**
- Zep Cloud 限制实体类型和关系类型总数不能超过 10 个
- 原设计：8 个节点类型 + 11 个关系类型 = 19 个，超出限制
- 导致图谱构建失败：`Entity or edge types cannot contain more than 10 items`

**优化方案：**

1. **精简节点类型**（8 → 6）：
   - 保留：Project, Person, Task, DailyReport, Risk, Customer
   - 移除：Product, ProfitModel
   - 策略：将 Product 和 ProfitModel 作为 Project 节点的属性存储

2. **合并关系类型**（11 → 4）：
   - 保留：RELATES_TO（通用关联）, ASSIGNED_TO, SUBMITTED_BY, DEPENDS_ON
   - 移除：MANAGED_BY, HAS_MEMBER, BELONGS_TO, USES_PRODUCT, BOUND_MODEL, HAS_RISK, REPORT_FOR
   - 策略：将多个 Project 相关的关系合并为通用 RELATES_TO 关系，用关系属性区分具体类型

3. **最终本体**：6 节点 + 4 关系 = 10 个类型（符合限制）

**实现：**
- 修改 `backend/app/services/ontology_registry.py`：重新定义本体结构
- 修改 `backend/app/api/project.py`：更新 `_build_complete_graph_text()` 函数，使用新的关系类型
- RELATES_TO 关系的类型通过描述文本区分：
  - `belongs_to`：项目属于客户
  - `managed_by`：项目由某人管理
  - `has_member`：项目包含成员
  - `has_task`：项目包含任务
  - `has_risk`：项目存在风险

**影响：**
- 图谱结构更简洁，符合 Zep 限制
- 项目创建时可以正常构建知识图谱
- 保留了所有核心信息，只是存储方式有所调整

---

## 2026-03-01（Day 2 - 下午3）

### 图谱存储方案切换：Zep → NetworkX

**背景：**
- Zep Cloud 有 10 个类型限制，虽然已优化本体，但仍受限于云服务
- 项目设计理念是"无数据库、文件系统存储"，Zep 是唯一的外部依赖
- 为了保持架构一致性和完全本地化，决定切换到 NetworkX + JSON

**新方案：NetworkX + JSON**

1. **技术选型**：
   - 使用 NetworkX（Python 图库）构建和操作图谱
   - 图谱数据存储为 JSON 文件：`data/projects/{project_id}/graph.json`
   - 完全本地化，零外部依赖

2. **优势**：
   - 无类型数量限制
   - 完全本地化，符合项目架构理念
   - 轻量级，易于调试和维护
   - 数据格式兼容 D3.js 可视化
   - 可以直接查看和编辑图谱文件

3. **实现**：
   - 创建 `backend/app/services/networkx_graph.py`：NetworkX 图谱服务
   - 核心功能：
     - `NetworkXGraphService`：图谱 CRUD 操作
     - `build_project_graph()`：构建项目初始图谱
     - `update_graph_with_report()`：日报更新图谱
   - 修改 `backend/app/api/project.py`：项目创建使用 NetworkX
   - 修改 `backend/app/services/daily_report_processor.py`：日报处理使用 NetworkX
   - 修改 `backend/app/api/dashboard.py`：图谱数据和搜索使用 NetworkX

4. **数据结构**：
   - 节点：`{id, type, name, attributes, created_at}`
   - 边：`{source, target, type, attributes, created_at}`
   - 存储格式：NetworkX 的 `node_link_data` 格式（JSON）

5. **API 兼容性**：
   - 保持原有 API 接口不变
   - `/api/dashboard/{project_id}/graph-data` 返回 D3.js 格式
   - `/api/dashboard/{project_id}/graph-search` 支持文本搜索

**移除内容**：
- 移除 Zep Cloud 依赖（保留代码但不再使用）
- 移除 `ZEP_API_KEY` 配置要求
- 移除 `backend/app/services/graph_builder.py` 的使用（保留文件作为参考）

**影响：**
- 图谱构建速度更快（无需等待云端处理）
- 数据完全本地化，便于备份和迁移
- 开发和调试更方便
- 无外部服务依赖，降低运维成本

### 恢复完整本体定义

**变更：**
- 既然已切换到 NetworkX，不再受 Zep 的 10 个类型限制
- 恢复完整的本体定义：8 个节点类型 + 11 个关系类型

**完整本体结构：**

节点类型（8个）：
1. Project - 项目
2. Person - 人员
3. Product - 产品/模块
4. Task - 任务
5. DailyReport - 日报
6. Risk - 风险
7. Customer - 客户
8. ProfitModel - 利润率模型

关系类型（11个）：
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

**实现：**
- 更新 `backend/app/services/ontology_registry.py`：恢复完整本体
- 更新 `backend/app/services/networkx_graph.py`：使用完整的节点和关系类型构建图谱

---

## 2026-03-01（Day 2 - 下午4）

### 功能优化与修复

用户测试后提出三个问题：

#### 1. 利润率计算逻辑优化

**问题：**
- 原逻辑：实际成本 > 0 就用实际成本，否则用预估成本
- 导致利润率显示 99%，不真实

**新逻辑：**
- 预估成本始终显示在看板顶部
- 如果实际成本 <= 预估成本，使用预估成本计算利润率
- 如果实际成本 > 预估成本，使用实际成本计算利润率（成本超支）
- 实际成本超预估时，显示红色警告

**实现：**
- 修改 `backend/app/services/profit_calculator.py`：新增成本选择逻辑
- 修改 `frontend/src/views/ProjectDashboard.vue`：
  - 概览卡片从 4 个改为 5 个（合同金额、预估成本、实际成本、利润率、任务完成）
  - 实际成本超预估时显示红色并提示超支金额
  - 新增 `costClass()` 函数判断成本状态

#### 2. 图谱可视化修复

**问题：**
- 图谱没有以节点和关系的形式显示出来
- NetworkX 返回的数据结构与 D3.js 期望的格式不完全匹配

**修复：**
- 修改 `frontend/src/components/GraphPanel.vue`：
  - 统一使用 `node.type` 而非 `node.labels` 获取节点类型
  - 边的类型从 `edge.type` 或 `edge.fact_type` 获取
  - 修复节点颜色映射逻辑
  - 修复节点大小判断逻辑
  - 优化边标签显示（显示关系类型）
  - 优化 tooltip 显示节点属性

#### 3. 人员参与统计显示

**问题：**
- 人员成本统计功能已实现（后端 API 已有），但前端看板中没有显示

**实现：**
- 创建 `frontend/src/components/MemberStats.vue`：人员统计卡片组件
  - 显示每个人员的参与时长、成本总计、日报数量、参与任务数
  - 显示主要贡献描述
  - 按成本降序排列
- 修改 `frontend/src/views/ProjectDashboard.vue`：
  - 导入 MemberStats 组件
  - 在任务看板下方新增"人员参与统计"面板
  - 面板占据整行宽度

### 影响范围

**后端：**
- `backend/app/services/profit_calculator.py` - 利润率计算逻辑

**前端：**
- `frontend/src/views/ProjectDashboard.vue` - 看板布局和数据展示
- `frontend/src/components/GraphPanel.vue` - 图谱可视化
- `frontend/src/components/MemberStats.vue` - 新增人员统计组件

### 下一步

- 用户测试新功能
- 根据反馈继续优化

---

## 2026-03-01（Day 2 - 晚上）

### 新增功能

#### 1. 任务分解优化
- 修复任务分解时的错误：将 `ERPTaskType.人工任务` 改为 `ERPTaskType.MANUAL`
- 任务分解时自动将状态为 `open` 的风险项转换为任务，分配给项目经理
- 风险任务命名格式：`风险处理: {风险描述}`

#### 2. 风险管理增强
- **自动风险解决检测（内容驱动）**：日报提交后，如果工作内容或备注中同时出现风险描述和解决关键词（解决、完成、处理完、已解决、已处理、消除、修复），自动标记风险为已解决
- **自动风险解决检测（进度驱动）**：风险处理任务进度达到 100% 时，自动标记对应风险为已解决
- 风险列表增加红色视觉标识：红色徽章、3px 红色左边框、浅红色背景 (#fff5f5)

#### 3. 成本计算优化
- **工时单位调整**：从小时改为天，`report_data["hours"]` 字段单位为天
- **人天单价优先级**：
  1. 优先从日报数据中获取 `daily_rate`
  2. 其次从项目成员列表中查找
  3. 默认值：10000 元/天
- **外部人员成本计算**：风险处理任务中，使用 LLM 从日报内容提取外部人员信息（姓名、人天单价、工作天数），自动计算外部人员成本并累加到总成本
- 成本计算公式：
  - 人工任务：`投入天数 × 人天单价`
  - 自动化任务：`token数 / 1,000,000 × ¥1`
  - 风险处理任务：`内部人员成本 + 外部人员成本`

#### 4. 利润率计算修正
- 修正利润率计算逻辑：
  - 实际成本 ≤ 预估成本：使用预估成本计算（利润率保持稳定）
  - 实际成本 > 预估成本：使用实际成本计算（反映超支情况，需记录超支原因）

#### 5. 项目总结功能
- **总结生成**：所有任务完成后，显示"项目总结"按钮（绿色），点击后异步生成项目总结
- **总结内容**：
  - 整体总结（200字以内）
  - 做得好的点（标题、描述、分类）
  - 需要改进的点及改进方式（问题、建议、分类）
  - 可沉淀的资产（名称、类型、描述、复用场景）
- **看板展示**：总结内容显示在项目看板最后，使用不同颜色区分：
  - 优点：绿色边框
  - 改进点：橙色边框
  - 资产：蓝色边框
- **知识图谱集成**：总结内容自动入库到知识图谱
  - 新增节点类型：Strength（优点）、Improvement（改进点）、Asset（资产）
  - 新增关系类型：HAS_STRENGTH、NEEDS_IMPROVEMENT、PRODUCES_ASSET

### 技术改进

#### 后端
- `backend/app/api/task.py`: 修复任务分解错误，添加风险转任务逻辑
- `backend/app/services/daily_report_processor.py`:
  - 添加自动风险解决检测（内容驱动和进度驱动）
  - 优化人天单价获取逻辑
  - 传递任务名称给成本计算器
- `backend/app/services/cost_calculator.py`:
  - 新增 `extract_external_personnel()` 方法，使用 LLM 提取外部人员信息
  - 修改 `calculate_daily_cost()` 方法，支持外部人员成本计算
  - 优化人天单价获取优先级
- `backend/app/services/profit_calculator.py`: 修正利润率计算逻辑
- `backend/app/services/project_summarizer.py`: 新增项目总结服务，使用 LLM 生成三维度总结
- `backend/app/api/project.py`:
  - 新增 `/api/project/<project_id>/summary` 接口
  - 实现异步项目总结生成
  - 修复知识图谱节点添加参数错误

#### 前端
- `frontend/src/views/ProjectDashboard.vue`:
  - 添加"项目总结"按钮，所有任务完成时显示
  - 添加项目总结面板，展示总结内容
  - 优化按钮布局和样式
- `frontend/src/components/RiskList.vue`: 增强风险项视觉标识
- `frontend/src/api/project.js`: 新增 `generateSummary()` 方法

### Bug 修复
- 修复任务分解时 `ERPTaskType` 枚举使用错误
- 修复风险状态检查：从 `'待处理'` 改为 `'open'`
- 修复知识图谱节点添加时参数重复传递导致的错误
- 修复利润率计算逻辑，确保成本超支时正确反映

### 数据模型变更
- 项目模型新增 `summary` 字段（可选）
- 知识图谱新增 3 种节点类型：Strength、Improvement、Asset
- 知识图谱新增 3 种关系类型：HAS_STRENGTH、NEEDS_IMPROVEMENT、PRODUCES_ASSET

### 配置变更
- 默认人天单价从 1000 元调整为 10000 元
- 工时单位从小时改为天

---

## 2026-03-01（Day 2 - 晚上2）

### 新增功能

#### 项目状态管理
- **自动状态更新**：项目总结完成后，自动将项目状态更新为"已完成"（`completed`）
- **状态显示**：
  - 项目看板顶部显示项目状态徽章
  - 项目列表卡片显示项目状态
  - 状态类型：已创建、构建图谱中、进行中、已完成、失败
  - 不同状态使用不同颜色标识

### 技术改进

#### 后端
- `backend/app/api/project.py`:
  - 项目总结完成后自动更新项目状态为 `ERPProjectStatus.COMPLETED`
  - 更新项目的 `updated_at` 时间戳

#### 前端
- `frontend/src/views/ProjectDashboard.vue`:
  - 添加项目状态显示（徽章样式）
  - 新增 `statusText()` 函数转换状态文本
  - 添加状态样式（5种状态颜色）
- `frontend/src/views/Home.vue`:
  - 已有状态显示功能（无需修改）

### 数据模型
- 项目状态枚举 `ERPProjectStatus`：
  - `CREATED` - 已创建
  - `GRAPH_BUILDING` - 构建图谱中
  - `ACTIVE` - 进行中
  - `COMPLETED` - 已完成
  - `FAILED` - 失败
