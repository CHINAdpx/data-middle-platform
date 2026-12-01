# AGENTS.md — 项目交接说明（给 AI Agent 读）

> 本文件是给任何在此项目里工作的 AI Agent 看的操作手册。开始前先读完本文件，再动手。

## 项目是什么

一个**个人多 Agent 数据中台**（含评测中台），用自然语言交互的 Agent 可以：
1. **取数据**：凭 Agent 身份 + 密钥，从中台取自己授权分类下的数据。
2. **评测 Agent**：自动给某个 Agent 的多维打分，结果可导出、可可视化。

技术栈：FastAPI（后端）+ Vue3/Element Plus（前端）+ MySQL + Qdrant + 智谱 GLM（LLM/embedding）。

---

## 目录结构

```
data-middle-platform/
├── docker-compose.yml      # MySQL + Qdrant 容器
├── db/init.sql             # 建表脚本（含数据中台 + 评测中台全部表）
├── backend/                # FastAPI 后端
│   ├── app/main.py         # 应用入口，注册所有路由
│   ├── app/api/            # 路由：categories/items/agents/fetch/stats/auth/eval
│   ├── app/models/         # 数据模型（数据中台在 __init__.py，评测在 eval.py）
│   ├── app/core/           # security/evaluator/vectorstore/config/deps
│   └── .env                # 环境变量（含智谱 key，已被 gitignore）
├── frontend/               # Vue3 前端（含中台切换 + 评测中台三页面）
├── agents/                 # LangChain/LangGraph Agent 示例
├── docs/                   # 设计文档 + 取数说明 + 评测说明
├── start.ps1               # 一键启动脚本
└── platform.ico            # 桌面快捷方式图标
```

---

## 如何启动（重要：环境坑）

### 后端（最容易踩坑）

**必须用这个 Python 环境**，不能用 shell 默认的 `python`：

```bash
# 正确做法：
cd backend
"C:/Users/29579/.workbuddy/binaries/python/envs/default/Scripts/python.exe" -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

> ⚠️ 坑 1：shell 默认 `python` 指向 `versions/3.13.12`（裸环境，无 uvicorn），真正的依赖装在 `envs/default/Scripts/python.exe`。
> ⚠️ 坑 2：若报 `No module named qdrant_client` 等，用 `"<上述python>" -m pip install <包名> -i https://pypi.org/simple` 补装到 envs/default。

### 前端

```bash
cd frontend && npm run dev   # 端口 5173
```

### 数据库/向量库

```bash
docker compose up -d   # MySQL(3306) + Qdrant(6333)
```

### 一键启动（已封装）

双击桌面「数据分类平台」快捷方式，或运行 `start.ps1`，会自动完成依赖检查→容器启动→后端→前端→开浏览器。

---

## 核心接口速查

### 鉴权体系（两类，别混淆）

| 类型 | 凭证 | 用途 |
|------|------|------|
| **人类用户** | JWT（`Authorization: Bearer <token>`） | 登录后台、管理数据、管账号 |
| **Agent** | `X-Agent-Id` + `X-Agent-Key` 两个请求头 | 取数、语义检索 |

- 管理员账号：`admin` / `admin123456`
- 登录拿 token：`POST /api/auth/login`，body `{"username","password"}`，返回 `access_token`
- Agent 的 api_key 在「Agent 管理」创建时返回（仅一次），`dmp_` 前缀

### Agent 取数（Agent 要拿数据的核心接口）

| 接口 | 方法 | 说明 |
|------|------|------|
| `/api/fetch/items` | GET | 拉取该 Agent 授权分类下的全部数据 |
| `/api/fetch/search?q=...&limit=10` | GET | 授权范围内的语义搜索（向量检索） |

请求头必须带：`X-Agent-Id: <agent_id>` 和 `X-Agent-Key: <api_key>`。

### 角色权限（三级）

- `user`：只读（可登录、查看、导出）
- `admin`：读写
- `super_admin`：读写 + 管账号（admin 即超管）

---

## 数据流与关键设计

1. **分类隔离**：数据条目绑定 `category_id`，Agent 通过 `access_grant` 表授权访问哪些分类。
2. **取数鉴权**：`X-Agent-Id` + `X-Agent-Key` 双重校验，key 存的是 bcrypt 哈希（`api_key_hash`）。
3. **向量检索**：数据写入时自动 embedding（智谱 `embedding-3`，2048 维）存 Qdrant；检索用 `query_points()`（注意：qdrant-client 1.20 已移除 `search()` 方法）。
4. **评测中台数据流**：评测中台 → 读数据中台（抽数成"快照"评测项）；评测结果写评测中台自己的表（`eval_result`），**不回写数据中台**。
5. **评测打分**：复用智谱 key 调 LLM（glm-4-flash），从准确性/完整性/相关性/语言质量 4 维打分（各 1~5 分，总分=均值）。

---

## 已知边界与待办

- **评测的"Agent 回答"目前是占位实现**：`backend/app/api/eval.py` 里的 `_mock_agent_answer()` 用语义检索近似。真正接用户 Agent 时，要把它换成调用真实 Agent 端点（用户已确认"后续需要再实现"）。
- MySQL 表结构在 `db/init.sql`，但该脚本只在容器**首次初始化**时执行；改表结构后需手动对运行中的容器执行 `ALTER TABLE` 或重建。
- `.env` 里存智谱 key（`embedding_api_key`），已被 `.gitignore` 忽略，**不要提交到仓库**。
- 前端暗色主题 token 在 `frontend/src/styles/design.css`，设计规范见 `docs/design/06` 和 `07`。

---

## 常见任务怎么做（速查）

| 想做的事 | 去哪里 |
|---------|--------|
| Agent 要拿数据 | 读 `docs/取数说明.md`，用取数 API |
| 用评测中台 | 读 `docs/评测中台使用说明.md` |
| 了解整体架构 | 读 `docs/design/01-项目结构设计.md` |
| 看 Agent 示例代码 | `agents/example_agent.py`、`agents/react_agent.py` |
| 改前端样式 | 遵循 `docs/design/06-前端设计规范.md` + `07-unslop方法论.md` |
