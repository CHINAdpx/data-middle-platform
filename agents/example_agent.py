"""示例：一个通过数据中台取数 API 拉取授权数据的 LangChain Agent。

这个 Agent 演示「不同 Agent 各取所需」的完整链路：
1. 用 X-Agent-Id + X-Agent-Key 鉴权调用取数 API；
2. 在授权分类范围内拉取数据（结构化取数或语义检索）；
3. 用 LangChain 的工具 + LLM 回答问题。

运行前准备：
- 后端已启动（默认 http://127.0.0.1:8000）
- 在平台上登记一个 Agent，拿到 agent_id 和 api_key，并给它授权分类
- 设置环境变量 ZHIPU_API_KEY（智谱 key，LLM 用），以及 DMP_AGENT_ID / DMP_AGENT_KEY

依赖：pip install langchain langchain-openai httpx
"""
import os

import httpx
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI

# ---- 平台连接配置（按需修改，或用环境变量）----
PLATFORM_BASE = os.getenv("DMP_BASE_URL", "http://127.0.0.1:8000")
AGENT_ID = os.getenv("DMP_AGENT_ID", "library_agent")       # 平台上登记的 Agent 标识
AGENT_KEY = os.getenv("DMP_AGENT_KEY", "")                  # 创建 Agent 时返回的明文 api_key

# ---- 智谱 GLM（OpenAI 兼容，LLM 用）----
ZHIPU_API_KEY = os.getenv("ZHIPU_API_KEY", "")
ZHIPU_BASE_URL = "https://open.bigmodel.cn/api/paas/v4"
LLM_MODEL = os.getenv("DMP_LLM_MODEL", "glm-4-flash")


def _headers() -> dict:
    return {"X-Agent-Id": AGENT_ID, "X-Agent-Key": AGENT_KEY}


@tool
def fetch_authorized_items() -> str:
    """拉取当前 Agent 被授权分类下的全部数据条目（结构化取数）。"""
    resp = httpx.get(f"{PLATFORM_BASE}/api/fetch/items", headers=_headers(), timeout=30.0)
    resp.raise_for_status()
    data = resp.json()
    if not data.get("items"):
        return "当前没有可访问的数据条目"
    # 转成可读文本供 LLM 理解
    lines = [f"可访问分类：{', '.join(data['categories'])}", f"共 {len(data['items'])} 条："]
    for it in data["items"]:
        lines.append(f"- [{it['category_id']}] {it['item_id']}: {it['content']}")
    return "\n".join(lines)


@tool
def semantic_search(query: str) -> str:
    """在授权分类范围内做语义检索，输入自然语言查询，返回最相关的条目。"""
    resp = httpx.get(
        f"{PLATFORM_BASE}/api/fetch/search",
        headers=_headers(),
        params={"q": query, "limit": 5},
        timeout=30.0,
    )
    resp.raise_for_status()
    data = resp.json()
    if not data.get("hits"):
        return "没有检索到相关内容"
    lines = [f"关于「{query}」的检索结果："]
    for h in data["hits"]:
        lines.append(f"- {h['item_id']}（相关度 {h['score']}）: {h['content']}")
    return "\n".join(lines)


def build_agent():
    """构建一个带工具的 LangChain Agent。"""
    llm = ChatOpenAI(
        model=LLM_MODEL,
        api_key=ZHIPU_API_KEY,
        base_url=ZHIPU_BASE_URL,
        temperature=0,
    )
    tools = [fetch_authorized_items, semantic_search]
    return llm.bind_tools(tools), tools


def ask(question: str) -> str:
    """同步问答：先让 LLM 决定调哪个工具，再拿到工具结果后生成最终答案。

    为简洁起见这里演示「单轮工具调用 + 汇总」的最小链路；
    复杂场景请用 langgraph 的 ReAct/StateGraph 做多轮循环。
    """
    llm, tools = build_agent()
    system = SystemMessage(
        content=(
            "你是一个数据查询助手，只能访问数据中台授权给你的数据。"
            "回答用户问题前，先用工具获取或检索数据，再基于数据作答。"
        )
    )
    msgs = [system, HumanMessage(content=question)]

    # 第一轮：让模型决定调用哪个工具
    ai_msg = llm.invoke(msgs)
    tool_calls = getattr(ai_msg, "tool_calls", None) or []

    if not tool_calls:
        return ai_msg.content

    # 执行工具
    msgs.append(ai_msg)
    tool_map = {t.name: t for t in tools}
    for tc in tool_calls:
        fn = tool_map.get(tc["name"])
        if fn is None:
            continue
        args = tc.get("args", {})
        result = fn.invoke(args)
        msgs.append({"role": "tool", "tool_call_id": tc["id"], "content": result})

    # 第二轮：基于工具结果生成最终回答
    final = llm.invoke(msgs)
    return final.content


if __name__ == "__main__":
    if not ZHIPU_API_KEY:
        print("请先设置 ZHIPU_API_KEY 环境变量（智谱 key，LLM 用）")
        raise SystemExit(1)
    if not AGENT_KEY:
        print("请先设置 DMP_AGENT_KEY 环境变量（创建 Agent 时返回的 api_key）")
        raise SystemExit(1)
    print("=== 结构化取数示例 ===")
    print(fetch_authorized_items.invoke({}))
    print("\n=== 问答示例 ===")
    answer = ask("我有哪些数据？挑一条最重要的介绍一下")
    print(answer)
