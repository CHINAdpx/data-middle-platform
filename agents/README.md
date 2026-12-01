# Agent 示例

本目录提供通过数据中台**取数 API** 消费数据的 Agent 示例，演示「不同 Agent 各取所需」的隔离机制。

## 鉴权模型

取数 API 使用 **X-Agent-Id + X-Agent-Key** 双重鉴权：

| 头 | 含义 | 来源 |
| --- | --- | --- |
| `X-Agent-Id` | Agent 标识 | 平台上登记 Agent 时填写的 agent_id |
| `X-Agent-Key` | API 密钥 | 创建 Agent 时**仅返回一次**的明文 api_key（`dmp_` 前缀） |

密钥只存 bcrypt 哈希，明文只在创建/重置时可见一次。忘记密钥可在「Agent 管理」里调用「重新生成 Key」（旧 key 立即失效）。

## 文件说明

| 文件 | 说明 |
| --- | --- |
| `example_agent.py` | 单轮工具调用版：拉取授权数据 + 语义检索 + 问答（最简入门） |
| `react_agent.py` | LangGraph ReAct 版：多轮工具循环，推荐范式 |

## 使用步骤

1. 确保后端已启动（默认 `http://127.0.0.1:8000`）。

2. 在平台「Agent 管理」登记一个 Agent（如 `library_agent`），记录返回的 `api_key`；
   在「授权管理」给它勾选可访问的分类。

3. 安装依赖：

   ```bash
   pip install langchain langchain-openai langgraph httpx
   ```

4. 设置环境变量（Windows PowerShell）：

   ```powershell
   $env:ZHIPU_API_KEY  = "你的智谱key"      # LLM 密钥（与 embedding 同 key）
   $env:DMP_AGENT_ID   = "library_agent"   # Agent 标识
   $env:DMP_AGENT_KEY  = "dmp_..."          # 创建时返回的 api_key
   ```

   LLM 默认用智谱 `glm-4-flash`（免费、快）。想换模型可加 `$env:DMP_LLM_MODEL = "glm-4-air"`。

5. 运行：

   ```bash
   python react_agent.py
   ```

## 取数 API 一览

| 接口 | 方法 | 说明 |
| --- | --- | --- |
| `/api/fetch/items` | GET | 拉取授权分类下全部条目 |
| `/api/fetch/search?q=...&limit=5` | GET | 授权范围内的语义检索（需先配置 embedding） |

## 扩展建议

- 把 `fetch_authorized_items` / `semantic_search` 换成你自己的业务工具；
- 接入 LangGraph 的 checkpoint 做多轮对话记忆；
- 多个 Agent 各自用不同的 `DMP_AGENT_ID` + `DMP_AGENT_KEY`，天然数据隔离。
