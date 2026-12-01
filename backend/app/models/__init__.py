"""数据模型定义。"""
from datetime import datetime

from sqlalchemy import Column, Integer, String, Text, DateTime, JSON, Boolean
from sqlalchemy.sql import func

from app.db.session import Base


class User(Base):
    """用户与角色：user(只读) / admin(读写) / super_admin(读写+管账号)。"""

    __tablename__ = "user"

    id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String(64), unique=True, nullable=False, comment="用户名")
    password_hash = Column(String(255), nullable=False, comment="密码哈希(bcrypt)")
    role = Column(String(20), nullable=False, default="user", comment="角色: user/admin/super_admin")
    is_active = Column(Boolean, nullable=False, default=True, comment="是否启用")
    created_at = Column(DateTime, server_default=func.now(), comment="创建时间")
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now(), comment="更新时间")


class Category(Base):
    """分类目录：平台顶层组织单位，一个分类对应一个业务领域。"""

    __tablename__ = "category"

    id = Column(Integer, primary_key=True, autoincrement=True)
    category_id = Column(String(64), unique=True, nullable=False, comment="分类唯一标识，如 library")
    category_name = Column(String(128), nullable=False, comment="分类名称，如 图书馆")
    description = Column(Text, nullable=True, comment="分类说明")
    parent_id = Column(String(64), nullable=True, comment="父分类标识，支持二级")
    created_at = Column(DateTime, server_default=func.now(), comment="创建时间")
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now(), comment="更新时间")


class DataItem(Base):
    """数据条目：分类下的具体数据，绑定所属分类实现隔离。"""

    __tablename__ = "data_item"

    id = Column(Integer, primary_key=True, autoincrement=True)
    item_id = Column(String(64), unique=True, nullable=False, comment="条目唯一标识")
    category_id = Column(String(64), nullable=False, index=True, comment="所属分类标识")
    item_type = Column(String(32), nullable=False, default="structured", comment="structured/document/other")
    tags = Column(String(255), nullable=True, comment="标签，逗号分隔")
    content = Column(JSON, nullable=True, comment="字段化内容（JSON）")
    content_ref = Column(String(255), nullable=True, comment="结构化表名或向量库文档ID")
    created_at = Column(DateTime, server_default=func.now(), comment="创建时间")
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now(), comment="更新时间")


class Agent(Base):
    """Agent 登记：独立 Agent 服务，凭 agent_id + api_key 取数。"""

    __tablename__ = "agent"

    id = Column(Integer, primary_key=True, autoincrement=True)
    agent_id = Column(String(64), unique=True, nullable=False, comment="Agent 唯一标识")
    agent_name = Column(String(128), nullable=False, comment="Agent 名称")
    description = Column(Text, nullable=True, comment="Agent 说明")
    api_key_hash = Column(String(255), nullable=True, comment="API Key 的 bcrypt 哈希，用于取数鉴权")
    created_at = Column(DateTime, server_default=func.now(), comment="创建时间")
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now(), comment="更新时间")


class AccessGrant(Base):
    """授权关系：控制 Agent 能访问哪些分类。"""

    __tablename__ = "access_grant"

    id = Column(Integer, primary_key=True, autoincrement=True)
    agent_id = Column(String(64), nullable=False, index=True, comment="Agent 标识")
    category_id = Column(String(64), nullable=False, index=True, comment="被授权访问的分类标识")
    grant_type = Column(String(16), nullable=False, default="own", comment="own(默认绑定)/cross(跨分类)")
    granted_at = Column(DateTime, server_default=func.now(), comment="授权时间")
