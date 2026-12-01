"""示例：基于 LangGraph 的 ReAct Agent（多轮工具调用循环）。

相比 example_agent.py 的「单轮工具调用」，这里用 langgraph 构建
标准 ReAct 循环：模型可以反复决定「调工具 → 观察结果 → 再调工具」，
直到得到最终答案。这是多 Agent 数据中台消费端的推荐范式。

运行前准备：
- 后端已启动（默认 http://127.0.0.1:8000）
- 在平台上登记 Agent，拿到 agent_id + api_key，并授权分类
- 设置环境变量 ZHIPU_API_KEY（智谱 key，LLM 用），以及 DMP_AGENT_ID / DMP_AGENT_KEY

依赖：pip install langchain langchain-openai langgraph httpx
"""
import os

import httpx
from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI
from langgraph.graph import END, StateGraph, MessagesState
from langgraph.prebuilt import ToolNode

PLATFORM_BASE = os.getenv("DMP_BASE_URL", "http://127.0.0.1:8000")
AGENT_ID = os.getenv("DMP_AGENT_ID", "library_agent")
AGENT_KEY = os.getenv("DMP_AGENT_KEY", "")

ZHIPU_API_KEY = os.getenv("ZHIPU_API_KEY", "")
ZHIPU_BASE_URL = "https://open.bigmodel.cn/api/paas/v4"
LLM_MODEL = os.getenv("DMP_LLM_MODEL", "glm-4-flash")


def _headers() -> dict:
    return {"X-Agent-Id": AGENT_ID, "X-Agent-Key": AGENT_KEY}


@tool
def fetch_authorized_items() -> str:
    """拉取当前 Agent 被授权分类下的全部数据条目。"""
    resp = httpx.get(f"{PLATFORM_BASE}/api/fetch/items", headers=_headers(), timeout=30.0)
    resp.raise_for_status()
    data = resp.json()
    if not data.get("items"):
        return "当前没有可访问的数据条目"
    lines = [f"可访问分类：{', '.join(data['categories'])}", f"共 {len(data['items'])} 条："]
    for it in data["items"]:
        lines.append(f"- [{it['category_id']}] {it['item_id']}: {it['content']}")
    return "\n".join(lines)


@tool
def semantic_search(query: str) -> str:
    """在授权分类范围内做语义检索，输入自然语言查询，返回最相关条目。"""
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


def build_graph():
    """构建 ReAct 循环图：model ⇄ tools。"""
    llm = ChatOpenAI(
        model=LLM_MODEL,
        api_key=ZHIPU_API_KEY,
        base_url=ZHIPU_BASE_URL,
        temperature=0,
    )
    tools = [fetch_authorized_items, semantic_search]
    llm_with_tools = llm.bind_tools(tools)

    system = SystemMessage(
        content=(
            "你是数据查询助手，只能访问数据中台授权给你的数据。"
            "用工具获取或检索数据后再回答，数据不足时如实说明。"
        )
    )

    def call_model(state: MessagesState):
        msgs = [system] + state["messages"]
        return {"messages": [llm_with_tools.invoke(msgs)]}

    def route(state: MessagesState):
        last = state["messages"][-1]
        if getattr(last, "tool_calls", None):
            return "tools"
        return END

    graph = StateGraph(MessagesState)
    graph.add_node("agent", call_model)
    graph.add_node("tools", ToolNode(tools))
    graph.set_entry_point("agent")
    graph.add_conditional_edges("agent", route, {"tools": "tools", END: END})
    graph.add_edge("tools", "agent")
    return graph.compile()


def ask(question: str) -> str:
    graph = build_graph()
    result = graph.invoke({"messages": [HumanMessage(content=question)]})
    # 返回最后一条 AI 消息
    for m in reversed(result["messages"]):
        if getattr(m, "content", None) and not isinstance(m, ToolMessage):
            return m.content
    return "（无回答）"


if __name__ == "__main__":
    if not ZHIPU_API_KEY:
        print("请先设置 ZHIPU_API_KEY 环境变量（智谱 key，LLM 用）")
        raise SystemExit(1)
    if not AGENT_KEY:
        print("请先设置 DMP_AGENT_KEY 环境变量（创建 Agent 时返回的 api_key）")
        raise SystemExit(1)
    print(ask("我有哪些数据？挑一条最重要的介绍一下"))
