"""向量检索：Qdrant 存储 + OpenAI 兼容 embedding 接口。

设计要点：
- 用 OpenAI 兼容接口（可切换到通义/智谱/本地 Ollama 等）把条目文本转成向量；
- 写入数据条目时同步 upsert 到 Qdrant，删除时同步删除；
- 检索时按分类过滤（authorized_categories），保证与取数授权隔离一致。
"""
import json
from typing import Optional

import httpx
from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    VectorParams,
    PointStruct,
    Filter,
    FieldCondition,
    MatchValue,
)

from app.core.config import settings

COLLECTION = "data_items"
VECTOR_SIZE = 2048  # 智谱 embedding-3 默认维度；换模型需同步调整


class EmbeddingError(Exception):
    """embedding 调用失败。"""


def _embed_texts(texts: list[str]) -> list[list[float]]:
    """调用 OpenAI 兼容 embedding 接口，返回向量列表。"""
    if not settings.embedding_api_key:
        raise EmbeddingError("未配置 embedding_api_key，请在 .env 中设置")
    url = settings.embedding_base_url.rstrip("/") + "/embeddings"
    resp = httpx.post(
        url,
        headers={"Authorization": f"Bearer {settings.embedding_api_key}"},
        json={"model": settings.embedding_model, "input": texts},
        timeout=30.0,
    )
    if resp.status_code != 200:
        raise EmbeddingError(f"embedding 接口返回 {resp.status_code}: {resp.text[:200]}")
    data = resp.json().get("data", [])
    data.sort(key=lambda d: d.get("index", 0))
    return [d["embedding"] for d in data]


def _client() -> QdrantClient:
    return QdrantClient(host=settings.qdrant_host, port=settings.qdrant_port)


def _ensure_collection(client: QdrantClient):
    """确保集合存在，否则创建。"""
    if not client.collection_exists(COLLECTION):
        client.create_collection(
            collection_name=COLLECTION,
            vectors_config=VectorParams(size=VECTOR_SIZE, distance=Distance.COSINE),
        )


def _item_text(item) -> str:
    """把条目拼成一段可向量化的文本。"""
    parts = [item.item_id or "", item.category_id or ""]
    if item.tags:
        parts.append(item.tags)
    if item.content:
        try:
            parts.append(json.dumps(item.content, ensure_ascii=False))
        except Exception:
            parts.append(str(item.content))
    if item.content_ref:
        parts.append(item.content_ref)
    return " ".join(p for p in parts if p)


def upsert_item(item) -> bool:
    """把一条数据条目写入向量库。失败返回 False（不阻塞主流程）。"""
    try:
        client = _client()
        _ensure_collection(client)
        vector = _embed_texts([_item_text(item)])[0]
        client.upsert(
            collection_name=COLLECTION,
            points=[
                PointStruct(
                    id=item.id,
                    vector=vector,
                    payload={
                        "item_id": item.item_id,
                        "category_id": item.category_id,
                        "item_type": item.item_type,
                    },
                )
            ],
        )
        return True
    except Exception as e:
        # 向量化失败不应阻塞数据写入，仅记录
        print(f"[vectorstore] upsert 失败 item_id={item.item_id}: {e}")
        return False


def delete_item(item_id: int) -> bool:
    """从向量库删除条目。"""
    try:
        client = _client()
        client.delete(collection_name=COLLECTION, points_selector=[item_id])
        return True
    except Exception as e:
        print(f"[vectorstore] delete 失败 id={item_id}: {e}")
        return False


def search(
    query: str,
    category_ids: Optional[list[str]] = None,
    limit: int = 10,
) -> list[dict]:
    """语义检索。category_ids 用于按分类过滤（None 表示不过滤）。"""
    try:
        client = _client()
        _ensure_collection(client)
        vector = _embed_texts([query])[0]
        query_filter = None
        if category_ids:
            # 多个分类是「任一命中即可」，须用 should(OR)，不能 must(AND)
            query_filter = Filter(
                should=[
                    FieldCondition(key="category_id", match=MatchValue(value=cid))
                    for cid in category_ids
                ]
            )
        hits = client.query_points(
            collection_name=COLLECTION,
            query=vector,
            query_filter=query_filter,
            limit=limit,
        ).points
        return [
            {
                "item_id": h.payload.get("item_id"),
                "category_id": h.payload.get("category_id"),
                "item_type": h.payload.get("item_type"),
                "score": h.score,
            }
            for h in hits
        ]
    except EmbeddingError as e:
        raise e
    except Exception as e:
        print(f"[vectorstore] search 失败: {e}")
        return []
