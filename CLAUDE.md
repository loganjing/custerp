# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

ERP 项目管理图谱系统 — a knowledge-graph-based project management tool that tracks project lifecycles: creation, task decomposition, daily reporting, cost accounting, and profit analysis. Each project gets its own graph in Zep.

Documentation is in Chinese. Code should be in English.

## Tech Stack

- Backend: Flask 3.0+ (Python 3.11+), application factory pattern, Blueprints
- Frontend: Vue 3 + Vite, Composition API, Vue Router 4, Axios
- Graph storage: Zep Cloud (Standalone Graph mode)
- Graph visualization: D3.js (force-directed)
- LLM: OpenAI SDK-compatible API
- Data persistence: File-system JSON, no database, per-project directories
- Package management: uv (Python), npm (frontend), concurrently (root)

## Build & Run

```bash
# Backend dependencies
cd backend && uv sync  # or: pip install -r requirements.txt

# Frontend dependencies
cd frontend && npm install

# Start both servers from root
npm start  # concurrently: Flask on :5001, Vite dev server

# Start individually
cd backend && python run.py
cd frontend && npm run dev
```

## Architecture

### API Design

All endpoints return `{success: bool, data?: any, error?: string, message?: string}`.

5 API modules under `/api/`:
- `/api/project` — project CRUD, LLM analysis (async), profit model binding
- `/api/task` — LLM task decomposition (async), task CRUD, assignment
- `/api/daily-report` — submit (triggers chain reaction), list, detail
- `/api/dashboard` — overview, cost analysis, graph data, graph search, risks
- `/api/async-task` — poll async task progress

### Core Business Logic: Daily Report Chain

Daily report submission triggers a full processing chain — this is the central mechanism:

```
submit report → save → calculate daily cost → accumulate to task/project cost
  → recalculate project profit margin → update Zep graph (incremental)
  → LLM risk reassessment → return results
```

### Cost Rules

- Manual tasks: hours (days) × daily rate per person
- Automated tasks: tokens / 1,000,000 × ¥1

### Profit Model

Each project binds a profit calculation model at creation. Two types:
- `formula`: user-defined expression, e.g. `(revenue - cost) / revenue`
- `rule`: rule-based calculation

Calculation process must be fully transparent and recorded.

### Fixed Ontology

8 node types: Project, Person, Product, Task, DailyReport, Risk, Customer, ProfitModel
11 relationship types: MANAGED_BY, HAS_MEMBER, USES_PRODUCT, HAS_TASK, HAS_RISK, BELONGS_TO, BOUND_MODEL, ASSIGNED_TO, SUBMITTED_BY, REPORT_FOR, DEPENDS_ON

Hardcoded in `ontology_registry.py` — not LLM-generated.

### Frontend Routes

```
/                              → Home (project list)
/project/setup                 → ProjectSetup (creation wizard)
/project/:projectId            → ProjectDashboard
/project/:projectId/task/:id   → TaskDetail
/project/:projectId/report     → DailyReportForm
```

## Reference Project

 reuse patterns for Flask factory, LLM client, file parser, Zep paging, D3.js graph, axios config, and async task management. See `docs/design.md` §八 for the full mapping table.

## Implementation Phases

1. Skeleton scaffolding (directory structure, Flask factory, Vue+Vite, concurrently, health check)
2. Project creation (file upload/parse, LLM extraction, Zep graph, CRUD, frontend)
3. Task management (LLM decomposition, CRUD, task board)
4. Daily reports & cost (submit + chain processing, cost engine, profit engine, frontend)
5. Dashboard & graph visualization (aggregation API, D3.js, risk list, full dashboard)
