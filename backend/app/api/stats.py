"""统计接口：供仪表盘使用。"""
from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.session import get_db
from app.models import Category, DataItem, Agent, User

router = APIRouter(prefix="/stats", tags=["统计"])


@router.get("/overview")
def overview(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """仪表盘总览统计（登录即可读）。"""
    category_count = db.query(func.count(Category.id)).scalar() or 0
    item_count = db.query(func.count(DataItem.id)).scalar() or 0
    agent_count = db.query(func.count(Agent.id)).scalar() or 0

    # 各分类数据量
    by_category = (
        db.query(DataItem.category_id, func.count(DataItem.id))
        .group_by(DataItem.category_id)
        .all()
    )
    cat_names = {c.category_id: c.category_name for c in db.query(Category).all()}
    category_stats = [
        {"category_id": cid, "category_name": cat_names.get(cid, cid), "count": cnt}
        for cid, cnt in by_category
    ]

    return {
        "category_count": category_count,
        "item_count": item_count,
        "agent_count": agent_count,
        "category_stats": category_stats,
    }
