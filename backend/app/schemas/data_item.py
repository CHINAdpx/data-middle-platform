"""数据条目请求/响应模型。"""
from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict


class DataItemBase(BaseModel):
    item_id: str
    category_id: str
    item_type: str = "structured"
    tags: Optional[str] = None
    content: Optional[dict[str, Any]] = None
    content_ref: Optional[str] = None


class DataItemCreate(DataItemBase):
    pass


class DataItemUpdate(BaseModel):
    category_id: Optional[str] = None
    item_type: Optional[str] = None
    tags: Optional[str] = None
    content: Optional[dict[str, Any]] = None
    content_ref: Optional[str] = None


class DataItemOut(DataItemBase):
    id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
