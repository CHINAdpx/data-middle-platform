"""Agent 请求/响应模型。"""
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict


class AgentBase(BaseModel):
    agent_id: str
    agent_name: str
    description: Optional[str] = None


class AgentCreate(AgentBase):
    pass


class AgentUpdate(BaseModel):
    agent_name: Optional[str] = None
    description: Optional[str] = None


class AgentOut(AgentBase):
    id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class AgentGrantOut(BaseModel):
    """Agent 及其授权分类列表。"""

    agent_id: str
    agent_name: str
    categories: list[dict]
