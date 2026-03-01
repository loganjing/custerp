# CustERP - 基于知识图谱的项目管理系统

基于知识图谱的定制化 ERP 项目管理系统，记录项目全生命周期：从立项、任务拆解、执行跟踪到成本核算和利润分析。

## 核心特性

### 📊 项目全生命周期管理
- **项目立项**：上传项目信息文件，LLM 自动解析并构建知识图谱
- **任务分解**：LLM 智能拆解项目任务（限制5个高层次任务）
- **日报驱动**：每日提交日报，自动触发成本核算、利润率计算、风险评估
- **项目总结**：任务完成后自动生成三维度总结（优点、改进点、可沉淀资产）

### 💰 智能成本核算
- **人工任务**：投入天数 × 人天单价（优先级：日报 > 成员列表 > 默认10000元/天）
- **自动化任务**：token数 / 1,000,000 × ¥1
- **风险处理任务**：内部人员成本 + LLM 提取的外部人员成本

### 📈 实时利润率计算
- 实际成本 ≤ 预估成本：使用预估成本计算（利润率保持稳定）
- 实际成本 > 预估成本：使用实际成本计算（反映超支情况）
- 每次日报提交后自动重算

### 🚨 智能风险管理
- **自动风险检测**：项目立项时识别初始风险
- **风险转任务**：任务分解时自动将风险转换为任务，分配给项目经理
- **自动解决检测**：
  - 内容驱动：日报中同时出现风险描述和解决关键词
  - 进度驱动：风险处理任务进度达到 100%
- **视觉标识**：红色徽章、红色左边框、浅红色背景

### 🧠 知识图谱
- **存储方案**：NetworkX + JSON（本地文件，零外部依赖）
- **节点类型**：Project、Person、Task、DailyReport、Risk、Customer、Product、ProfitModel、Strength、Improvement、Asset
- **关系类型**：14种关系类型（MANAGED_BY、HAS_TASK、ASSIGNED_TO 等）
- **可视化**：D3.js 力导向图

### 📝 项目总结与知识沉淀
- **三维度分析**：
  - 做得好的点（标题、描述、分类）
  - 需要改进的点及改进方式（问题、建议、分类）
  - 可沉淀的资产（名称、类型、描述、复用场景）
- **自动入库**：总结内容自动写入知识图谱
- **看板展示**：不同颜色区分（优点绿色、改进点橙色、资产蓝色）

## 技术栈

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

## 快速开始

### 环境要求
- Python 3.11+
- Node.js 16+
- uv（Python 包管理器）或 pip

### 1. 克隆项目
```bash
git clone https://github.com/yourusername/custerp.git
cd custerp
```

### 2. 配置环境变量
```bash
cp .env.example .env
# 编辑 .env 文件，配置 LLM API 密钥
```

### 3. 安装依赖

**后端：**
```bash
cd backend
uv sync  # 或者: pip install -r requirements.txt
```

**前端：**
```bash
cd frontend
npm install
```

### 4. 启动服务

**从项目根目录启动（推荐）：**
```bash
npm start  # 同时启动前后端
```

**或分别启动：**
```bash
# 后端（终端1）
cd backend
python run.py

# 前端（终端2）
cd frontend
npm run dev
```

### 5. 访问应用
- 前端：http://localhost:5173
- 后端：http://localhost:5001

## 项目结构

```
custerp/
├── backend/                  # Flask 后端
│   ├── app/
│   │   ├── api/             # API 路由
│   │   ├── services/        # 业务逻辑
│   │   ├── models/          # 数据模型
│   │   └── utils/           # 工具函数
│   ├── run.py               # 启动入口
│   └── requirements.txt     # Python 依赖
├── frontend/                 # Vue 3 前端
│   ├── src/
│   │   ├── views/           # 页面组件
│   │   ├── components/      # 通用组件
│   │   ├── api/             # API 封装
│   │   └── router/          # 路由配置
│   └── package.json         # Node 依赖
├── data/                     # 数据存储目录
│   └── projects/            # 项目数据（按 project_id 分目录）
├── docs/                     # 文档
│   ├── requirements.md      # 需求文档
│   ├── design.md            # 设计文档
│   └── changelog.md         # 变更日志
└── package.json             # 根 package（concurrently）
```

## 核心功能流程

### 1. 项目创建
```
上传项目信息文件 → LLM 解析 → 构建知识图谱 → 创建项目
```
项目信息文件可参考docs/project_template.md，也可以直接使用这个文件体验。

### 2. 任务分解
```
项目目标 + 现有条件 → LLM 拆解（≤5个任务）→ 风险转任务 → 更新图谱
```

### 3. 日报提交
```
提交日报文本 → LLM 解析字段 → 计算成本 → 更新任务进度
→ 重算利润率 → 风险解决检测 → 更新图谱
```
项目日报文件可参考docs/dailyreport_template.md，可以直接使用这个文件体验

### 4. 项目总结
```
所有任务完成 → LLM 生成总结 → 入库图谱 → 项目状态改为已完成
```

## 项目演示目的
初步演示陈天桥的四个预测：
- 架构即智能：输入/事件-解析-入图-触发模型计算，前端事件触发自动入图。
- 执行即训练：自动的拆解项目日报，转换为结构化的数据入图，自动关联，将项目从“人盯人的任务清单”转化为“自驱动的智能体”。
- 记忆即演化：确保项目知识转换为可复用的，可查询的资产。
- 增长即复利：做的不足的地方，总结，转为下一个阶段的输入。


## 项目截图

### 1. 项目列表
![项目列表](images/ph1.jpg)

### 2. 项目立项
![项目立项](images/ph2.jpg)

### 3. 项目看板 - 概览与任务
![项目看板](images/ph3.jpg)

### 4. 知识图谱可视化
![知识图谱](images/ph4.jpg)

### 5. 日报提交
![日报提交](images/ph5.jpg)

### 6. 项目总结
![项目总结](images/ph6.jpg)

## 文档

- [需求文档](docs/requirements.md)
- [设计文档](docs/design.md)
- [变更日志](docs/changelog.md)
- [项目信息模板](docs/project_template.md)
- [日报模板](docs/dailyreport_template.md)

## 开发指南

### 代码规范
- 后端：遵循 PEP 8
- 前端：使用 Vue 3 Composition API
- 提交信息：使用语义化提交

### 测试
```bash
# 后端测试
cd backend
pytest

# 前端测试
cd frontend
npm run test
```

## 许可证

MIT License

## 贡献

欢迎提交 Issue 和 Pull Request！

## 联系方式

如有问题，请提交 Issue 或联系项目维护者。
