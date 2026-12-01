"""评测打分器：用 LLM 对 Agent 回答做多维度自动打分。

复用智谱 GLM 的 LLM（与 Agent 示例一致），通过 OpenAI 兼容接口调用。
维度默认：准确性、完整性、相关性、语言质量，各 1~5 分。
"""
import json
import re

import httpx

from app.core.config import settings

# 默认打分维度
DIMENSIONS = ["准确性", "完整性", "相关性", "语言质量"]


def _llm_chat(messages: list[dict]) -> str:
    """调用 OpenAI 兼容的 chat 接口（智谱 GLM），返回文本。"""
    if not settings.embedding_api_key:
        raise RuntimeError("未配置 embedding_api_key（LLM 与 embedding 复用同一 key）")
    url = settings.embedding_base_url.rstrip("/") + "/chat/completions"
    resp = httpx.post(
        url,
        headers={"Authorization": f"Bearer {settings.embedding_api_key}"},
        json={
            "model": "glm-4-flash",
            "messages": messages,
            "temperature": 0.2,
        },
        timeout=60.0,
    )
    if resp.status_code != 200:
        raise RuntimeError(f"LLM 调用失败 {resp.status_code}: {resp.text[:200]}")
    return resp.json()["choices"][0]["message"]["content"]


def score_answer(question: str, reference: str | None, answer: str) -> dict:
    """对 Agent 的回答做多维度打分，返回 {dimensions, total_score, comment}。"""
    ref_part = f"参考答案：{reference}\n" if reference else ""
    prompt = f"""你是一名严谨的评测员。请对下面 Agent 的回答进行多维度打分。

问题：
{question}

{ref_part}Agent 的回答：
{answer}

请从以下四个维度打分，每项 1~5 分（整数）：
- 准确性：回答是否正确、有无事实错误
- 完整性：是否覆盖了问题的关键信息
- 相关性：是否紧扣问题，有无跑题
- 语言质量：表达是否清晰、流畅、简洁

请只输出一个 JSON 对象，格式如下（不要输出其他内容）：
{{"准确性": 5, "完整性": 4, "相关性": 5, "语言质量": 4, "评语": "一句话点评"}}"""

    try:
        raw = _llm_chat([
            {"role": "system", "content": "你是评测员，只输出要求的 JSON，不要输出多余内容。"},
            {"role": "user", "content": prompt},
        ])
        # 提取 JSON（容错：可能被包裹在代码块里）
        m = re.search(r"\{.*\}", raw, re.DOTALL)
        data = json.loads(m.group(0)) if m else {}
        dims = {k: int(data[k]) for k in DIMENSIONS if k in data}
        total = round(sum(dims.values()) / len(dims), 2) if dims else None
        return {
            "dimensions": dims,
            "total_score": total,
            "comment": data.get("评语", ""),
        }
    except Exception as e:
        # 打分失败时降级：维度留空，评语记录错误
        return {
            "dimensions": {},
            "total_score": None,
            "comment": f"（打分失败：{e}）",
        }
