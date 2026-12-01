"""评测中台 API：评测集管理、自动评测、结果导出、可视化数据。"""
import csv
import io
import json
import secrets
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, require_roles
from app.core import evaluator
from app.db.session import get_db
from app.models import User, DataItem, Agent
from app.models.eval import EvalDataset, EvalItem, EvalTask, EvalResult, VizDataset
from app.schemas.eval import (
    EvalDatasetCreate, EvalDatasetOut,
    EvalItemCreate, EvalItemOut,
    EvalTaskCreate, EvalTaskOut,
    EvalResultOut,
    VizDatasetCreate, VizDatasetOut,
)

router = APIRouter(prefix="/eval", tags=["评测中台"])


# ============ 评测集 ============

@router.get("/datasets", response_model=list[EvalDatasetOut])
def list_datasets(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return db.query(EvalDataset).order_by(EvalDataset.id.desc()).all()


@router.post("/datasets", response_model=EvalDatasetOut, status_code=201)
def create_dataset(
    payload: EvalDatasetCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("admin", "super_admin")),
):
    if db.query(EvalDataset).filter(EvalDataset.dataset_id == payload.dataset_id).first():
        raise HTTPException(status_code=400, detail="评测集标识已存在")
    ds = EvalDataset(**payload.model_dump())
    db.add(ds)
    db.commit()
    db.refresh(ds)
    return ds


@router.delete("/datasets/{dataset_id}")
def delete_dataset(
    dataset_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("admin", "super_admin")),
):
    ds = db.query(EvalDataset).filter(EvalDataset.dataset_id == dataset_id).first()
    if not ds:
        raise HTTPException(status_code=404, detail="评测集不存在")
    db.query(EvalItem).filter(EvalItem.dataset_id == dataset_id).delete()
    db.delete(ds)
    db.commit()
    return {"ok": True}


# ============ 评测项 ============

@router.get("/datasets/{dataset_id}/items", response_model=list[EvalItemOut])
def list_items(
    dataset_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return db.query(EvalItem).filter(EvalItem.dataset_id == dataset_id).order_by(EvalItem.id).all()


@router.post("/datasets/{dataset_id}/items", response_model=EvalItemOut, status_code=201)
def add_item(
    dataset_id: str,
    payload: EvalItemCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("admin", "super_admin")),
):
    if not db.query(EvalDataset).filter(EvalDataset.dataset_id == dataset_id).first():
        raise HTTPException(status_code=404, detail="评测集不存在")
    if db.query(EvalItem).filter(EvalItem.item_id == payload.item_id).first():
        raise HTTPException(status_code=400, detail="评测项标识已存在")
    item = EvalItem(dataset_id=dataset_id, **payload.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.delete("/items/{item_id}")
def delete_item(
    item_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("admin", "super_admin")),
):
    item = db.query(EvalItem).filter(EvalItem.item_id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="评测项不存在")
    db.delete(item)
    db.commit()
    return {"ok": True}


# ============ 从数据中台抽数 ============

@router.post("/datasets/{dataset_id}/pull")
def pull_from_data_platform(
    dataset_id: str,
    category_id: str = Query(..., description="数据中台的分类标识"),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("admin", "super_admin")),
):
    """从数据中台某分类抽 N 条数据，作为评测项（question 取数据内容，reference 留空）。"""
    if not db.query(EvalDataset).filter(EvalDataset.dataset_id == dataset_id).first():
        raise HTTPException(status_code=404, detail="评测集不存在")
    items = (
        db.query(DataItem)
        .filter(DataItem.category_id == category_id)
        .order_by(DataItem.id)
        .limit(limit)
        .all()
    )
    created = 0
    for it in items:
        qid = f"{dataset_id}_{it.item_id}"
        if db.query(EvalItem).filter(EvalItem.item_id == qid).first():
            continue
        content = it.content
        if isinstance(content, (dict, list)):
            question = json.dumps(content, ensure_ascii=False)
        else:
            question = str(content or it.item_id)
        db.add(EvalItem(
            dataset_id=dataset_id,
            item_id=qid,
            question=f"请根据以下数据作答：{question}",
            source_item_id=it.item_id,
            meta={"category_id": category_id, "tags": it.tags},
        ))
        created += 1
    db.commit()
    return {"pulled": created, "total_available": len(items)}


# ============ 评测任务（自动评测） ============

@router.post("/tasks", response_model=EvalTaskOut, status_code=201)
def create_task(
    payload: EvalTaskCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("admin", "super_admin")),
):
    if not db.query(EvalDataset).filter(EvalDataset.dataset_id == payload.dataset_id).first():
        raise HTTPException(status_code=404, detail="评测集不存在")
    if not db.query(Agent).filter(Agent.agent_id == payload.agent_id).first():
        raise HTTPException(status_code=404, detail="Agent 不存在，请先在数据中台登记")
    items = db.query(EvalItem).filter(EvalItem.dataset_id == payload.dataset_id).all()
    if not items:
        raise HTTPException(status_code=400, detail="评测集为空，无法评测")
    task = EvalTask(
        task_id="evt_" + secrets.token_urlsafe(8),
        dataset_id=payload.dataset_id,
        agent_id=payload.agent_id,
        status="running",
        total=len(items),
        done=0,
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    # 同步执行评测（个人场景数据量不大，直接跑完）
    _run_task(task.task_id, db)
    db.refresh(task)
    return task


@router.get("/tasks", response_model=list[EvalTaskOut])
def list_tasks(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return db.query(EvalTask).order_by(EvalTask.id.desc()).all()


@router.get("/tasks/{task_id}/results", response_model=list[EvalResultOut])
def task_results(
    task_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return db.query(EvalResult).filter(EvalResult.task_id == task_id).order_by(EvalResult.id).all()


@router.delete("/tasks/{task_id}")
def delete_task(
    task_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("admin", "super_admin")),
):
    task = db.query(EvalTask).filter(EvalTask.task_id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    db.query(EvalResult).filter(EvalResult.task_id == task_id).delete()
    db.delete(task)
    db.commit()
    return {"ok": True}


def _run_task(task_id: str, db: Session):
    """执行评测任务：对每条评测项，调 Agent 取数 → 生成回答 → LLM 打分。"""
    task = db.query(EvalTask).filter(EvalTask.task_id == task_id).first()
    items = db.query(EvalItem).filter(EvalItem.dataset_id == task.dataset_id).all()
    total_score_sum = 0.0
    scored = 0
    try:
        for item in items:
            # 模拟 Agent 回答：这里用一个规则/占位回答（真实场景应调用 Agent 服务）
            # 由于没有真实的 Agent 服务端点，这里用「检索数据中台相关内容」作为 Agent 回答的近似
            answer = _mock_agent_answer(item.question, db)
            result = evaluator.score_answer(item.question, item.reference, answer)
            db.add(EvalResult(
                task_id=task_id,
                item_id=item.item_id,
                agent_answer=answer,
                dimensions=result["dimensions"],
                total_score=result["total_score"],
                comment=result["comment"],
            ))
            if result["total_score"] is not None:
                total_score_sum += result["total_score"]
                scored += 1
            task.done += 1
            db.commit()
        task.avg_score = round(total_score_sum / scored, 2) if scored else None
        task.status = "done"
        db.commit()
    except Exception as e:
        task.status = "failed"
        db.commit()
        print(f"[eval] 任务 {task_id} 失败: {e}")


def _mock_agent_answer(question: str, db: Session) -> str:
    """生成一个 Agent 回答（占位实现）。

    真实场景应调用被评测 Agent 的接口。这里用「从数据中台语义检索最相关内容」
    作为回答的近似，让评测链路能端到端跑通。
    """
    try:
        from app.core import vectorstore
        hits = vectorstore.search(question, limit=1)
        if hits:
            item = db.query(DataItem).filter(DataItem.item_id == hits[0]["item_id"]).first()
            if item and item.content:
                return json.dumps(item.content, ensure_ascii=False)
    except Exception:
        pass
    return f"（占位回答）针对问题「{question[:30]}」的回答"


# ============ 结果导出 ============

@router.get("/tasks/{task_id}/export")
def export_results(
    task_id: str,
    format: str = Query("csv", pattern="^(csv|json)$"),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """导出评测结果为 CSV 或 JSON。"""
    results = db.query(EvalResult).filter(EvalResult.task_id == task_id).order_by(EvalResult.id).all()
    if format == "json":
        data = [
            {
                "item_id": r.item_id,
                "agent_answer": r.agent_answer,
                "dimensions": r.dimensions,
                "total_score": r.total_score,
                "comment": r.comment,
            }
            for r in results
        ]
        content = json.dumps(data, ensure_ascii=False, indent=2)
        return StreamingResponse(
            io.BytesIO(content.encode("utf-8")),
            media_type="application/json",
            headers={"Content-Disposition": f"attachment; filename=eval_{task_id}.json"},
        )
    # CSV
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["评测项", "总分", "各维度分数", "Agent 回答", "评语"])
    for r in results:
        dims = json.dumps(r.dimensions, ensure_ascii=False) if r.dimensions else ""
        writer.writerow([r.item_id, r.total_score or "", dims, r.agent_answer or "", r.comment or ""])
    buf.write("\ufeff")  # BOM 供 Excel 识别中文
    return StreamingResponse(
        io.BytesIO(buf.getvalue().encode("utf-8")),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=eval_{task_id}.csv"},
    )


# ============ 可视化数据集 ============

@router.get("/viz", response_model=list[VizDatasetOut])
def list_viz(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return db.query(VizDataset).order_by(VizDataset.id.desc()).all()


@router.post("/viz", response_model=VizDatasetOut, status_code=201)
def create_viz(
    payload: VizDatasetCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("admin", "super_admin")),
):
    if db.query(VizDataset).filter(VizDataset.viz_id == payload.viz_id).first():
        raise HTTPException(status_code=400, detail="可视化数据集标识已存在")
    v = VizDataset(**payload.model_dump())
    db.add(v)
    db.commit()
    db.refresh(v)
    return v


@router.delete("/viz/{viz_id}")
def delete_viz(
    viz_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("admin", "super_admin")),
):
    v = db.query(VizDataset).filter(VizDataset.viz_id == viz_id).first()
    if not v:
        raise HTTPException(status_code=404, detail="数据集不存在")
    db.delete(v)
    db.commit()
    return {"ok": True}


@router.get("/viz/{viz_id}/chart")
def viz_chart(
    viz_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """根据数据集自动推荐合适的图表类型，并返回图表配置。"""
    v = db.query(VizDataset).filter(VizDataset.viz_id == viz_id).first()
    if not v:
        raise HTTPException(status_code=404, detail="数据集不存在")
    columns = v.columns or []
    rows = v.rows or []
    chart = _recommend_chart(columns, rows)
    return {"viz_id": viz_id, "viz_name": v.viz_name, **chart}


def _recommend_chart(columns: list, rows: list) -> dict:
    """根据列类型自动推荐图表。"""
    if not columns or not rows:
        return {"chart_type": "empty", "reason": "数据集为空", "config": {}}

    # 找数值列和分类列
    num_cols = [c for c in columns if c.get("type") in ("number", "float", "int")]
    cat_cols = [c for c in columns if c.get("type") not in ("number", "float", "int")]

    # 有数值列才能画图
    if not num_cols:
        # 纯分类：统计频次画柱状图
        first_cat = cat_cols[0]["key"] if cat_cols else columns[0]["key"]
        counts = {}
        for r in rows:
            k = str(r.get(first_cat, ""))
            counts[k] = counts.get(k, 0) + 1
        return {
            "chart_type": "bar",
            "reason": f"按「{first_cat}」分类统计数量",
            "config": {
                "x": list(counts.keys()),
                "series": [{"name": "数量", "data": list(counts.values())}],
            },
        }

    first_num = num_cols[0]["key"]
    first_cat = cat_cols[0]["key"] if cat_cols else None

    # 单数值 + 有分类：柱状图（每分类的数值汇总）或折线
    if first_cat:
        agg = {}
        for r in rows:
            k = str(r.get(first_cat, ""))
            try:
                v = float(r.get(first_num, 0) or 0)
            except (ValueError, TypeError):
                v = 0
            agg[k] = agg.get(k, 0) + v
        return {
            "chart_type": "bar",
            "reason": f"各「{first_cat}」的「{first_num}」汇总",
            "config": {
                "x": list(agg.keys()),
                "series": [{"name": first_num, "data": list(agg.values())}],
            },
        }

    # 多数值列：折线/多系列对比
    return {
        "chart_type": "bar",
        "reason": f"「{first_num}」数值分布",
        "config": {
            "x": [f"第{i+1}条" for i in range(len(rows))],
            "series": [{"name": first_num, "data": [_safe_num(r.get(first_num)) for r in rows]}],
        },
    }


def _safe_num(v) -> float:
    try:
        return float(v or 0)
    except (ValueError, TypeError):
        return 0.0
