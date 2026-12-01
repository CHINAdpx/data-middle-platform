"""取数 API：Agent 凭 agent_id 取数，自动按授权分类过滤。

这是平台的核心消费接口，实现「不同 Agent 各取所需」的隔离机制。
"""
from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models import Agent, AccessGrant, DataItem

router = APIRouter(prefix="/fetch", tags=["取数 API"])


def _authorized_categories(db: Session, agent_id: str) -> set[str]:
    """返回某 Agent 被授权访问的分类标识集合。"""
    agent = db.query(Agent).filter(Agent.agent_id == agent_id).first()
    if not agent:
        raise HTTPException(status_code=401, detail="未知的 Agent 标识")
    grants = db.query(AccessGrant).filter(AccessGrant.agent_id == agent_id).all()
    return {g.category_id for g in grants}


@router.get("/items")
def fetch_items(
    agent_id: str = Header(..., alias="X-Agent-Id", description="Agent 标识"),
    db: Session = Depends(get_db),
):
    """Agent 取数：返回该 Agent 被授权分类下的全部数据条目。

    鉴权方式：请求头 X-Agent-Id 传入 agent_id。
    """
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
