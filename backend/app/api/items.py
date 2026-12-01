"""数据条目管理接口：CRUD + CSV/JSON 导入导出。"""
import csv
import io
import json
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, require_roles
from app.core import vectorstore
from app.db.session import get_db
from app.models import Category, DataItem, User
from app.schemas.data_item import DataItemCreate, DataItemUpdate, DataItemOut

router = APIRouter(prefix="/items", tags=["数据条目"])


def _check_category(db: Session, category_id: str):
    """校验分类是否存在，不存在则报 400。"""
    if not db.query(Category).filter(Category.category_id == category_id).first():
        raise HTTPException(status_code=400, detail=f"分类「{category_id}」不存在")


@router.get("", response_model=list[DataItemOut])
def list_items(
    category_id: Optional[str] = Query(None, description="按分类过滤"),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """查询数据条目，可按分类过滤（登录即可读）。"""
    q = db.query(DataItem)
    if category_id:
        q = q.filter(DataItem.category_id == category_id)
    return q.order_by(DataItem.id).all()


@router.post("", response_model=DataItemOut, status_code=201)
def create_item(
    payload: DataItemCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("admin", "super_admin")),
):
    """新增单条数据（管理员/超管）。"""
    _check_category(db, payload.category_id)
    if db.query(DataItem).filter(DataItem.item_id == payload.item_id).first():
        raise HTTPException(status_code=400, detail="条目标识已存在")
    item = DataItem(**payload.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    vectorstore.upsert_item(item)
    return item


@router.put("/{item_id}", response_model=DataItemOut)
def update_item(
    item_id: str,
    payload: DataItemUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("admin", "super_admin")),
):
    """修改数据条目（管理员/超管）。"""
    item = db.query(DataItem).filter(DataItem.item_id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="条目不存在")
    data = payload.model_dump(exclude_unset=True)
    if "category_id" in data and data["category_id"]:
        _check_category(db, data["category_id"])
    for key, value in data.items():
        setattr(item, key, value)
    db.commit()
    db.refresh(item)
    vectorstore.upsert_item(item)
    return item


@router.delete("/{item_id}", status_code=204)
def delete_item(
    item_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("admin", "super_admin")),
):
    """删除数据条目（管理员/超管）。"""
    item = db.query(DataItem).filter(DataItem.item_id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="条目不存在")
    db.delete(item)
    db.commit()
    vectorstore.delete_item(item.id)


@router.post("/import")
def import_items(
    file: UploadFile = File(...),
    category_id: Optional[str] = Query(None, description="导入时统一指定分类（可选，覆盖文件内分类）"),
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("admin", "super_admin")),
):
    """从 CSV 或 JSON 文件批量导入数据条目（管理员/超管）。

    CSV 表头需包含：item_id, category_id, item_type, tags, content, content_ref
    JSON 为对象数组，字段与 CSV 一致（content 为 JSON 对象）。
    """
    filename = file.filename or ""
    content = file.file.read().decode("utf-8-sig")

    if filename.lower().endswith(".csv"):
        rows = _parse_csv(content)
    elif filename.lower().endswith(".json"):
        rows = _parse_json(content)
    else:
        raise HTTPException(status_code=400, detail="仅支持 CSV 或 JSON 文件")

    if not rows:
        raise HTTPException(status_code=400, detail="文件中没有可导入的数据")

    created, skipped = 0, []
    new_items = []
    for r in rows:
        item_id = (r.get("item_id") or "").strip()
        cat_id = (category_id or r.get("category_id") or "").strip()
        if not item_id or not cat_id:
            skipped.append({"row": r, "reason": "缺少 item_id 或 category_id"})
            continue
        if not db.query(Category).filter(Category.category_id == cat_id).first():
            skipped.append({"row": r, "reason": f"分类「{cat_id}」不存在"})
            continue
        if db.query(DataItem).filter(DataItem.item_id == item_id).first():
            skipped.append({"row": r, "reason": f"条目「{item_id}」已存在"})
            continue
        item = DataItem(
            item_id=item_id,
            category_id=cat_id,
            item_type=(r.get("item_type") or "structured").strip(),
            tags=(r.get("tags") or "").strip() or None,
            content=_parse_content(r.get("content")),
            content_ref=(r.get("content_ref") or "").strip() or None,
        )
        db.add(item)
        new_items.append(item)
        created += 1

    db.commit()
    # 逐条刷新 id 后写入向量库
    for item in new_items:
        db.refresh(item)
        vectorstore.upsert_item(item)
    return {"created": created, "skipped": len(skipped), "details": skipped}


def _parse_content(raw):
    """把 content 字段解析为 JSON dict，支持字符串或已解析的 dict。"""
    if raw in (None, ""):
        return None
    if isinstance(raw, dict):
        return raw
    try:
        return json.loads(raw)
    except (json.JSONDecodeError, TypeError):
        return {"value": str(raw)}


def _parse_csv(content: str) -> list[dict]:
    reader = csv.DictReader(io.StringIO(content))
    return [dict(row) for row in reader]


def _parse_json(content: str) -> list[dict]:
    data = json.loads(content)
    if isinstance(data, dict):
        data = data.get("items", data.get("data", []))
    if not isinstance(data, list):
        raise HTTPException(status_code=400, detail="JSON 需为对象数组或含 items/data 数组")
    return data


@router.get("/export")
def export_items(
    format: str = Query("csv", description="导出格式 csv 或 json"),
    category_id: Optional[str] = Query(None, description="按分类过滤导出"),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """导出数据条目为 CSV 或 JSON 文件（登录即可导出）。"""
    q = db.query(DataItem)
    if category_id:
        q = q.filter(DataItem.category_id == category_id)
    items = q.order_by(DataItem.id).all()

    fields = ["item_id", "category_id", "item_type", "tags", "content", "content_ref"]

    if format == "json":
        payload = []
        for it in items:
            row = {f: getattr(it, f) for f in fields if f != "content"}
            row["content"] = it.content if it.content else None
            payload.append(row)
        buf = json.dumps(payload, ensure_ascii=False, indent=2)
        media = "application/json"
        fname = "data_items.json"
    else:
        buf = io.StringIO()
        writer = csv.DictWriter(buf, fieldnames=fields)
        writer.writeheader()
        for it in items:
            writer.writerow({
                "item_id": it.item_id or "",
                "category_id": it.category_id or "",
                "item_type": it.item_type or "",
                "tags": it.tags or "",
                "content": json.dumps(it.content, ensure_ascii=False) if it.content else "",
                "content_ref": it.content_ref or "",
            })
        buf = buf.getvalue()
        # 加 BOM 便于 Excel 直接打开中文
        media = "text/csv; charset=utf-8"
        fname = "data_items.csv"
        buf = "\ufeff" + buf

    return StreamingResponse(
        iter([buf.encode("utf-8")]),
        media_type=media,
        headers={"Content-Disposition": f'attachment; filename="{fname}"'},
    )
