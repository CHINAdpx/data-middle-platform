"""授权关系请求模型。"""
from pydantic import BaseModel


class GrantSet(BaseModel):
    """批量设置某 Agent 的分类授权。"""

    agent_id: str
    categories: list[str] = []  # 被授权的分类标识列表


class GrantCheck(BaseModel):
    """Agent 取数时的鉴权参数。"""

    agent_id: str
