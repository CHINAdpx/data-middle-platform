"""Agent 管理接口：CRUD + 授权配置。"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, require_roles
from app.core.security import generate_api_key, hash_password
from app.db.session import get_db
from app.models import Agent, AccessGrant, Category, User
from app.schemas.agent import AgentCreate, AgentUpdate, AgentOut, AgentGrantOut
from app.schemas.grant import GrantSet

router = APIRouter(prefix="/agents", tags=["Agent 管理"])


@router.get("", response_model=list[AgentOut])
def list_agents(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """查询全部 Agent（登录即可读）。"""
    return db.query(Agent).order_by(Agent.id).all()


@router.post("", status_code=201)
def create_agent(
    payload: AgentCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("admin", "super_admin")),
):
    """登记新 Agent（管理员/超管）。返回体额外携带明文 api_key（仅此一次）。"""
    if db.query(Agent).filter(Agent.agent_id == payload.agent_id).first():
        raise HTTPException(status_code=400, detail="Agent 标识已存在")
    api_key = generate_api_key()
    agent = Agent(**payload.model_dump(), api_key_hash=hash_password(api_key))
    db.add(agent)
    db.commit()
    db.refresh(agent)
    return {
        "id": agent.id,
        "agent_id": agent.agent_id,
        "agent_name": agent.agent_name,
        "description": agent.description,
        "api_key": api_key,
        "created_at": agent.created_at,
        "updated_at": agent.updated_at,
    }


@router.put("/{agent_id}", response_model=AgentOut)
def update_agent(
    agent_id: str,
    payload: AgentUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("admin", "super_admin")),
):
    """修改 Agent 信息（管理员/超管）。"""
    agent = db.query(Agent).filter(Agent.agent_id == agent_id).first()
    if not agent:
        raise HTTPException(status_code=404, detail="Agent 不存在")
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(agent, key, value)
    db.commit()
    db.refresh(agent)
    return agent


@router.post("/{agent_id}/rotate-key")
def rotate_api_key(
    agent_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("admin", "super_admin")),
):
    """重新生成 Agent 的 API Key（管理员/超管）。返回新明文 key，旧 key 立即失效。"""
    agent = db.query(Agent).filter(Agent.agent_id == agent_id).first()
    if not agent:
        raise HTTPException(status_code=404, detail="Agent 不存在")
    new_key = generate_api_key()
    agent.api_key_hash = hash_password(new_key)
    db.commit()
    return {"agent_id": agent_id, "api_key": new_key, "message": "新 API Key 已生成，请妥善保存，仅此一次可见"}


@router.delete("/{agent_id}", status_code=204)
def delete_agent(
    agent_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("admin", "super_admin")),
):
    """删除 Agent，并级联删除其授权关系（管理员/超管）。"""
    agent = db.query(Agent).filter(Agent.agent_id == agent_id).first()
    if not agent:
        raise HTTPException(status_code=404, detail="Agent 不存在")
    db.query(AccessGrant).filter(AccessGrant.agent_id == agent_id).delete()
    db.delete(agent)
    db.commit()


@router.get("/{agent_id}/grants", response_model=AgentGrantOut)
def get_agent_grants(
    agent_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """查询某 Agent 已授权的分类列表（登录即可读）。"""
    agent = db.query(Agent).filter(Agent.agent_id == agent_id).first()
    if not agent:
        raise HTTPException(status_code=404, detail="Agent 不存在")
    grants = db.query(AccessGrant).filter(AccessGrant.agent_id == agent_id).all()
    categories = [
        {"category_id": g.category_id, "grant_type": g.grant_type}
        for g in grants
    ]
    return AgentGrantOut(
        agent_id=agent.agent_id,
        agent_name=agent.agent_name,
        categories=categories,
    )


@router.put("/{agent_id}/grants")
def set_agent_grants(
    agent_id: str,
    payload: GrantSet,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("admin", "super_admin")),
):
    """批量设置某 Agent 的分类授权（覆盖式，管理员/超管）。

    传入 categories 列表即为该 Agent 最终可访问的分类。
    """
    agent = db.query(Agent).filter(Agent.agent_id == agent_id).first()
    if not agent:
        raise HTTPException(status_code=404, detail="Agent 不存在")

    # 校验分类都存在
    for cat_id in payload.categories:
        if not db.query(Category).filter(Category.category_id == cat_id).first():
            raise HTTPException(status_code=400, detail=f"分类「{cat_id}」不存在")

    # 覆盖式：先删后建
    db.query(AccessGrant).filter(AccessGrant.agent_id == agent_id).delete()
    for cat_id in payload.categories:
        db.add(AccessGrant(agent_id=agent_id, category_id=cat_id, grant_type="own"))
    db.commit()
    return {"agent_id": agent_id, "categories": payload.categories}
