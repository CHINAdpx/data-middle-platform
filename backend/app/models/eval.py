"""评测中台的数据模型（独立表，与数据中台隔离）。"""
from sqlalchemy import Column, Integer, String, Text, DateTime, JSON, Float
from sqlalchemy.sql import func

from app.db.session import Base


class EvalDataset(Base):
    """评测集：一组评测题，可从数据中台抽数或手动添加。"""

    __tablename__ = "eval_dataset"

    id = Column(Integer, primary_key=True, autoincrement=True)
    dataset_id = Column(String(64), unique=True, nullable=False, comment="评测集唯一标识")
    dataset_name = Column(String(128), nullable=False, comment="评测集名称")
    description = Column(Text, nullable=True, comment="评测集说明")
    source_category = Column(String(64), nullable=True, comment="来源分类（从数据中台抽数时）")
    created_at = Column(DateTime, server_default=func.now(), comment="创建时间")
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now(), comment="更新时间")


class EvalItem(Base):
    """评测项：评测集里的一道题/一条输入。"""

    __tablename__ = "eval_item"

    id = Column(Integer, primary_key=True, autoincrement=True)
    dataset_id = Column(String(64), nullable=False, index=True, comment="所属评测集")
    item_id = Column(String(64), unique=True, nullable=False, comment="评测项唯一标识")
    question = Column(Text, nullable=False, comment="问题/输入（喂给 Agent 的）")
    reference = Column(Text, nullable=True, comment="参考答案/标准（用于打分对照）")
    source_item_id = Column(String(64), nullable=True, comment="来源数据条目ID（从数据中台抽数时）")
    meta = Column(JSON, nullable=True, comment="附加元数据")
    created_at = Column(DateTime, server_default=func.now(), comment="创建时间")


class EvalTask(Base):
    """评测任务：对某 Agent 在某评测集上跑一轮评测。"""

    __tablename__ = "eval_task"

    id = Column(Integer, primary_key=True, autoincrement=True)
    task_id = Column(String(64), unique=True, nullable=False, comment="任务唯一标识")
    dataset_id = Column(String(64), nullable=False, index=True, comment="评测集")
    agent_id = Column(String(64), nullable=False, comment="被评测的 Agent 标识")
    status = Column(String(20), nullable=False, default="pending", comment="pending/running/done/failed")
    total = Column(Integer, nullable=False, default=0, comment="评测项总数")
    done = Column(Integer, nullable=False, default=0, comment="已完成数")
    avg_score = Column(Float, nullable=True, comment="平均总分")
    created_at = Column(DateTime, server_default=func.now(), comment="创建时间")
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now(), comment="更新时间")


class EvalResult(Base):
    """评测结果：某任务下某评测项的多维度打分。独立存储，不写回数据中台。"""

    __tablename__ = "eval_result"

    id = Column(Integer, primary_key=True, autoincrement=True)
    task_id = Column(String(64), nullable=False, index=True, comment="所属任务")
    item_id = Column(String(64), nullable=False, comment="评测项")
    agent_answer = Column(Text, nullable=True, comment="Agent 的回答")
    dimensions = Column(JSON, nullable=True, comment="各维度分数，如 {准确性:5,完整性:4}")
    total_score = Column(Float, nullable=True, comment="总分（加权平均）")
    comment = Column(Text, nullable=True, comment="评语")
    created_at = Column(DateTime, server_default=func.now(), comment="创建时间")


class VizDataset(Base):
    """可视化数据集：用户上传/粘贴数据，用于自动生成图表。"""

    __tablename__ = "viz_dataset"

    id = Column(Integer, primary_key=True, autoincrement=True)
    viz_id = Column(String(64), unique=True, nullable=False, comment="可视化数据集唯一标识")
    viz_name = Column(String(128), nullable=False, comment="数据集名称")
    columns = Column(JSON, nullable=True, comment="列定义 [{key,label,type}]")
    rows = Column(JSON, nullable=True, comment="数据行 [{...}]")
    created_at = Column(DateTime, server_default=func.now(), comment="创建时间")
