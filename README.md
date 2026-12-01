# data-middle-platform

个人多 Agent 分类数据平台：把不同领域数据分类存放，供多个自建 Agent 按需取数。

## 项目定位

本仓库记录「AI 数据中台」主题的学习总结，并据此设计一个**个人使用的多 Agent 分类数据底座**——把图书馆、电商等不同领域的数据分类隔离存放，每个 Agent 只取自己对应分类的数据。

## 文档目录

- [AI 数据中台学习总结与架构设计](docs/AI数据中台学习总结与架构设计.md)
- [AGENTS.md](AGENTS.md) — 给 AI Agent 读的项目交接说明（如何启动、如何取数、如何评测）

### 设计文档（正向流程）

按「项目结构 → 页面原型 → 技术选型 → 代码编写」顺序推进：

- [01 · 项目结构设计](docs/design/01-项目结构设计.md) ✅ 已完成
- [02 · 页面原型设计](docs/design/02-页面原型设计.md) ✅ 已完成
- [03 · 技术选型](docs/design/03-技术选型.md) ✅ 已完成
- [04 · 代码实现](docs/design/04-代码实现.md) ✅ 已完成
- [05 · 用户认证与角色权限设计](docs/design/05-用户认证与角色权限设计.md) ✅ 已完成

## 学习进度

| 日期 | 内容 | 状态 |
| --- | --- | --- |
| 2026-11-30 | 学习抖音第 24 集《AI 数据中台是什么？》，完成知识总结与架构设计初稿 | ✅ 完成 |
| 2026-11-30 | 明确个人场景：多 Agent 分类数据平台，技术栈定为 Docker + MySQL + 向量库 | ✅ 完成 |
| 2026-11-30 | 确定技术栈（FastAPI + Vue3/ElementPlus + Qdrant + LangChain/LangGraph），搭建前后端骨架与分类 CRUD | ✅ 完成 |
| 2026-12-01 | 解决镜像源网络问题，成功拉取 MySQL + Qdrant 镜像并启动容器，修复中文编码，环境全链路跑通 | ✅ 完成 |
| 2026-12-01 | 新增数据条目管理：CRUD + CSV/JSON 导入导出，前端改为标签页布局 | ✅ 完成 |
| 2026-12-01 | 新增用户认证与三级角色权限：登录/注册/登出、用户只读、管理员可写、超管管账号 | ✅ 完成 |
| 2026-12-01 | 前端登录/注册提示修复、普通用户写操作按钮按角色隐藏 | ✅ 完成 |
| 2026-12-01 | 取数 API 加 Agent 密钥鉴权（X-Agent-Key）、接入 Qdrant 向量检索、编写 LangChain/LangGraph Agent 示例 | ✅ 完成 |
| 2026-12-01 | 修复取数检索多分类 OR 过滤、前端 Agent 页补 API Key 展示/重置、接入智谱 embedding-3 打通语义检索 | ✅ 完成 |

## 技术栈

- **后端**：FastAPI（Python）+ SQLAlchemy
- **前端**：Vue 3 + Element Plus + Vite
- **数据库**：MySQL 8.0（结构化数据）
- **向量库**：Qdrant（语义检索，已接入智谱 embedding-3）
- **Agent 框架**：LangChain + LangGraph（示例已提供）
- **容器**：Docker Compose

## 目录结构

```
data-middle-platform/
├── docker-compose.yml   # MySQL + Qdrant
├── db/init.sql          # 数据库初始化
├── backend/             # FastAPI 后端
├── frontend/            # Vue3 + ElementPlus 前端
└── agents/              # LangChain/LangGraph Agent 示例
```

## 快速启动

```bash
docker compose up -d                    # 启动数据库与向量库
cd backend && pip install -r requirements.txt && uvicorn app.main:app --reload --port 8000
cd frontend && npm install && npm run dev
```

- 前端：http://localhost:5173
- 后端 API 文档：http://localhost:8000/docs

## 核心结论速览

- **学习来源**：抖音第 24 集《AI 数据中台是什么？》，核心价值链路「说过 → 找到 → 看到 → 用起来」。
- **场景定位**：个人使用，分类存放数据，不同 Agent 按分类取对应数据。
- **关键设计**：分类隔离存储 + 统一数据访问 API + 默认隔离可授权。
- **技术栈**：Docker + MySQL（结构化数据）+ 向量库（文档语义检索）。
