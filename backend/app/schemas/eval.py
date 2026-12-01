"""评测中台的请求/响应模型。"""
from datetime import datetime
from typing import Optional, Any

from pydantic import BaseModel, ConfigDict


# ---- 评测集 ----
class EvalDatasetCreate(BaseModel):
    dataset_id: str
    dataset_name: str
    description: Optional[str] = None
    source_category: Optional[str] = None


class EvalDatasetOut(BaseModel):
    id: int
    dataset_id: str
    dataset_name: str
    description: Optional[str] = None
    source_category: Optional[str] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ---- 评测项 ----
class EvalItemCreate(BaseModel):
    item_id: str
    question: str
    reference: Optional[str] = None
    source_item_id: Optional[str] = None
    meta: Optional[dict[str, Any]] = None


class EvalItemOut(BaseModel):
    id: int
    dataset_id: str
    item_id: str
    question: str
    reference: Optional[str] = None
    source_item_id: Optional[str] = None
    meta: Optional[dict[str, Any]] = None

    model_config = ConfigDict(from_attributes=True)


# ---- 从数据中台抽数 ----
class EvalPullRequest(BaseModel):
    """从数据中台某分类抽 N 条数据作为评测项。"""
    category_id: str
    limit: int = 20


# ---- 评测任务 ----
class EvalTaskCreate(BaseModel):
    dataset_id: str
    agent_id: str


class EvalTaskOut(BaseModel):
    id: int
    task_id: str
    dataset_id: str
    agent_id: str
    status: str
    total: int
    done: int
    avg_score: Optional[float] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ---- 评测结果 ----
class EvalResultOut(BaseModel):
    id: int
    task_id: str
    item_id: str
    agent_answer: Optional[str] = None
    dimensions: Optional[dict[str, Any]] = None
    total_score: Optional[float] = None
    comment: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


# ---- 可视化数据集 ----
class VizDatasetCreate(BaseModel):
    viz_id: str
    viz_name: str
    columns: list[dict[str, Any]]
    rows: list[dict[str, Any]]


class VizDatasetOut(BaseModel):
    id: int
    viz_id: str
    viz_name: str
    columns: Optional[list[dict[str, Any]]] = None
    rows: Optional[list[dict[str, Any]]] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
