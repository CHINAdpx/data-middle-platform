-- 数据分类平台数据库初始化脚本（MySQL 首次启动时自动执行）
SET NAMES utf8mb4;
USE data_platform;

-- 分类目录表
CREATE TABLE IF NOT EXISTS category (
    id            INT AUTO_INCREMENT PRIMARY KEY,
    category_id   VARCHAR(64)  NOT NULL UNIQUE COMMENT '分类唯一标识，如 library',
    category_name VARCHAR(128) NOT NULL COMMENT '分类名称，如 图书馆',
    description   TEXT         NULL COMMENT '分类说明',
    parent_id     VARCHAR(64)  NULL COMMENT '父分类标识，支持二级',
    created_at    DATETIME     DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at    DATETIME     DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='分类目录';

-- 数据条目表（含 JSON 内容字段）
CREATE TABLE IF NOT EXISTS data_item (
    id           INT AUTO_INCREMENT PRIMARY KEY,
    item_id      VARCHAR(64)  NOT NULL UNIQUE COMMENT '条目唯一标识',
    category_id  VARCHAR(64)  NOT NULL COMMENT '所属分类标识',
    item_type    VARCHAR(32)  NOT NULL DEFAULT 'structured' COMMENT 'structured/document/other',
    tags         VARCHAR(255) NULL COMMENT '标签，逗号分隔',
    content      JSON         NULL COMMENT '字段化内容（JSON）',
    content_ref  VARCHAR(255) NULL COMMENT '结构化表名或向量库文档ID（可选）',
    created_at   DATETIME     DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at   DATETIME     DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    INDEX idx_category (category_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='数据条目';

-- Agent 表
CREATE TABLE IF NOT EXISTS agent (
    id            INT AUTO_INCREMENT PRIMARY KEY,
    agent_id      VARCHAR(64)  NOT NULL UNIQUE COMMENT 'Agent 唯一标识',
    agent_name    VARCHAR(128) NOT NULL COMMENT 'Agent 名称',
    description   TEXT         NULL COMMENT 'Agent 说明',
    api_key_hash  VARCHAR(255) NULL COMMENT 'API Key 的 bcrypt 哈希，用于取数鉴权',
    created_at    DATETIME     DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at    DATETIME     DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='Agent 登记';

-- 授权关系表
CREATE TABLE IF NOT EXISTS access_grant (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    agent_id    VARCHAR(64) NOT NULL COMMENT 'Agent 标识',
    category_id VARCHAR(64) NOT NULL COMMENT '被授权访问的分类标识',
    grant_type  VARCHAR(16) NOT NULL DEFAULT 'own' COMMENT 'own(默认绑定)/cross(跨分类)',
    granted_at  DATETIME    DEFAULT CURRENT_TIMESTAMP COMMENT '授权时间',
    UNIQUE KEY uk_agent_category (agent_id, category_id),
    INDEX idx_agent (agent_id),
    INDEX idx_category (category_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='授权关系';

-- 用户表（含三级角色：user / admin / super_admin）
CREATE TABLE IF NOT EXISTS `user` (
    id            INT AUTO_INCREMENT PRIMARY KEY,
    username      VARCHAR(64)  NOT NULL UNIQUE COMMENT '用户名',
    password_hash VARCHAR(255) NOT NULL COMMENT '密码哈希(bcrypt)',
    role          VARCHAR(20)  NOT NULL DEFAULT 'user' COMMENT '角色: user/admin/super_admin',
    is_active     TINYINT(1)   NOT NULL DEFAULT 1 COMMENT '是否启用',
    created_at    DATETIME     DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at    DATETIME     DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='用户与角色';

-- 初始化超级管理员账号（用户名 admin / 密码 admin123456，登录后请尽快修改）
INSERT INTO `user` (username, password_hash, role, is_active) VALUES
    ('admin', '$2b$12$ysu81IsR9FN5tE0TAD/qyeROPEeoIKIEvO6xmoxCxMr.sQJR/pmX6', 'super_admin', 1)
ON DUPLICATE KEY UPDATE username = VALUES(username);

-- 初始化示例分类
INSERT INTO category (category_id, category_name, description) VALUES
    ('library', '图书馆', '图书、借阅、馆藏相关数据'),
    ('ecommerce', '电商', '商品、订单、用户相关数据')
ON DUPLICATE KEY UPDATE category_name = VALUES(category_name);

-- ============ 评测中台（独立表，与数据中台隔离） ============

-- 评测集表
CREATE TABLE IF NOT EXISTS eval_dataset (
    id             INT AUTO_INCREMENT PRIMARY KEY,
    dataset_id     VARCHAR(64)  NOT NULL UNIQUE COMMENT '评测集唯一标识',
    dataset_name   VARCHAR(128) NOT NULL COMMENT '评测集名称',
    description    TEXT         NULL COMMENT '评测集说明',
    source_category VARCHAR(64) NULL COMMENT '来源分类（从数据中台抽数时）',
    created_at     DATETIME     DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at     DATETIME     DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='评测集';

-- 评测项表（评测集里的每题）
CREATE TABLE IF NOT EXISTS eval_item (
    id            INT AUTO_INCREMENT PRIMARY KEY,
    dataset_id    VARCHAR(64)  NOT NULL COMMENT '所属评测集',
    item_id       VARCHAR(64)  NOT NULL UNIQUE COMMENT '评测项唯一标识',
    question      TEXT         NOT NULL COMMENT '问题/输入',
    reference     TEXT         NULL COMMENT '参考答案/标准',
    source_item_id VARCHAR(64) NULL COMMENT '来源数据条目ID',
    meta          JSON         NULL COMMENT '附加元数据',
    created_at    DATETIME     DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    INDEX idx_eval_item_dataset (dataset_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='评测项';

-- 评测任务表
CREATE TABLE IF NOT EXISTS eval_task (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    task_id     VARCHAR(64)  NOT NULL UNIQUE COMMENT '任务唯一标识',
    dataset_id  VARCHAR(64)  NOT NULL COMMENT '评测集',
    agent_id    VARCHAR(64)  NOT NULL COMMENT '被评测的 Agent 标识',
    status      VARCHAR(20)  NOT NULL DEFAULT 'pending' COMMENT 'pending/running/done/failed',
    total       INT          NOT NULL DEFAULT 0 COMMENT '评测项总数',
    done        INT          NOT NULL DEFAULT 0 COMMENT '已完成数',
    avg_score   FLOAT        NULL COMMENT '平均总分',
    created_at  DATETIME     DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at  DATETIME     DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    INDEX idx_eval_task_dataset (dataset_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='评测任务';

-- 评测结果表（独立存储，不写回数据中台）
CREATE TABLE IF NOT EXISTS eval_result (
    id            INT AUTO_INCREMENT PRIMARY KEY,
    task_id       VARCHAR(64) NOT NULL COMMENT '所属任务',
    item_id       VARCHAR(64) NOT NULL COMMENT '评测项',
    agent_answer  TEXT        NULL COMMENT 'Agent 的回答',
    dimensions    JSON        NULL COMMENT '各维度分数 {准确性:5,完整性:4}',
    total_score   FLOAT       NULL COMMENT '总分',
    comment       TEXT        NULL COMMENT '评语',
    created_at    DATETIME    DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    INDEX idx_eval_result_task (task_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='评测结果';

-- 可视化数据集表
CREATE TABLE IF NOT EXISTS viz_dataset (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    viz_id      VARCHAR(64)  NOT NULL UNIQUE COMMENT '可视化数据集唯一标识',
    viz_name    VARCHAR(128) NOT NULL COMMENT '数据集名称',
    `columns`   JSON         NULL COMMENT '列定义 [{key,label,type}]',
    `rows`      JSON         NULL COMMENT '数据行 [{...}]',
    created_at  DATETIME     DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='可视化数据集';
