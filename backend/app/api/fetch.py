"""取数 API：Agent 凭 agent_id + api_key 取数，自动按授权分类过滤。

这是平台的核心消费接口，实现「不同 Agent 各取所需」的隔离机制。
"""
from typing import Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.security import verify_password
from app.core import vectorstore
from app.db.session import get_db
from app.models import Agent, AccessGrant, DataItem

router = APIRouter(prefix="/fetch", tags=["取数 API"])


def _authenticate_agent(db: Session, agent_id: str, api_key: str) -> Agent:
    """校验 Agent 身份：agent_id 存在 + api_key 匹配。"""
    agent = db.query(Agent).filter(Agent.agent_id == agent_id).first()
    if not agent:
        raise HTTPException(status_code=401, detail="未知的 Agent 标识")
    if not agent.api_key_hash or not verify_password(api_key, agent.api_key_hash):
        raise HTTPException(status_code=401, detail="无效的 API Key")
    return agent


def _authorized_categories(db: Session, agent_id: str) -> set[str]:
    """返回某 Agent 被授权访问的分类标识集合。"""
    grants = db.query(AccessGrant).filter(AccessGrant.agent_id == agent_id).all()
    return {g.category_id for g in grants}


@router.get("/items")
def fetch_items(
    agent_id: str = Header(..., alias="X-Agent-Id", description="Agent 标识"),
    api_key: str = Header(..., alias="X-Agent-Key", description="Agent API Key"),
    db: Session = Depends(get_db),
):
    """Agent 取数：返回该 Agent 被授权分类下的全部数据条目。

    鉴权方式：请求头 X-Agent-Id + X-Agent-Key 双重校验。
    """
    _authenticate_agent(db, agent_id, api_key)
    allowed = _authorized_categories(db, agent_id)
    if not allowed:
        return {"agent_id": agent_id, "categories": [], "items": []}
    items = db.query(DataItem).filter(DataItem.category_id.in_(allowed)).order_by(DataItem.id).all()
    return {
        "agent_id": agent_id,
        "categories": sorted(allowed),
        "items": [
            {
                "item_id": it.item_id,
                "category_id": it.category_id,
                "item_type": it.item_type,
                "tags": it.tags,
                "content": it.content,
                "content_ref": it.content_ref,
            }
            for it in items
        ],
    }


@router.get("/search")
def semantic_search(
    q: str = Query(..., description="检索关键词/语义查询"),
    limit: int = Query(10, ge=1, le=50, description="返回条数"),
    agent_id: str = Header(..., alias="X-Agent-Id", description="Agent 标识"),
    api_key: str = Header(..., alias="X-Agent-Key", description="Agent API Key"),
    db: Session = Depends(get_db),
):
    """Agent 语义检索：在授权分类范围内做向量相似度搜索。

    鉴权方式与 /fetch/items 一致（X-Agent-Id + X-Agent-Key）。
    返回命中的条目标识 + 相似度分数 + 完整内容。
    """
    _authenticate_agent(db, agent_id, api_key)
    allowed = sorted(_authorized_categories(db, agent_id))
    if not allowed:
        return {"agent_id": agent_id, "categories": [], "hits": []}

    hits = vectorstore.search(q, category_ids=allowed, limit=limit)

    # 回填完整内容
    results = []
    item_map = {it.item_id: it for it in db.query(DataItem).filter(DataItem.category_id.in_(allowed)).all()}
    for h in hits:
        item = item_map.get(h["item_id"])
        results.append({
            "item_id": h["item_id"],
            "category_id": h["category_id"],
            "score": round(h["score"], 4),
            "content": item.content if item else None,
            "tags": item.tags if item else None,
        })
    return {"agent_id": agent_id, "categories": allowed, "query": q, "hits": results}
