"""
================================================================
工作流路由
对应前端 API.Workflow + API.Workflow.category
================================================================
"""

import time, random
from datetime import datetime
from fastapi import APIRouter, Depends, Body
from sqlalchemy.orm import Session
from backend.database import get_db
from backend.models import Workflow, WFCategory, R, WorkflowSchema, CategorySchema

router = APIRouter(prefix="/workflows", tags=["工作流"])


def _uid():
    return hex(int(time.time() * 1000))[2:] + hex(random.randint(0, 0xFFFFFF))[2:]


def _row(r):
    d = {c.name: getattr(r, c.name) for c in r.__table__.columns}
    for k in d:
        if isinstance(d[k], datetime): d[k] = d[k].isoformat()
    return d


# ==================== 分类 ====================
@router.get("/categories")
def cat_get_all(db: Session = Depends(get_db)):
    return R(data=[_row(r) for r in db.query(WFCategory).all()])

@router.post("/categories")
def cat_create(body: CategorySchema, db: Session = Depends(get_db)):
    item = WFCategory(id=body.id or ("wfc_" + _uid()), name=body.name, icon=body.icon)
    db.add(item); db.commit(); db.refresh(item)
    return R(data=_row(item), message="创建成功")

@router.put("/categories/all")
def cat_set_all(data: list = Body(...), db: Session = Depends(get_db)):
    db.query(WFCategory).delete()
    for i in data:
        db.add(WFCategory(**{k: v for k, v in i.items() if k in WFCategory.__table__.columns.keys()}))
    db.commit()
    return R(message="保存成功")

@router.put("/categories/{cid}")
def cat_update(cid: str, body: CategorySchema, db: Session = Depends(get_db)):
    item = db.query(WFCategory).filter(WFCategory.id == cid).first()
    if not item: return R(code=404, success=False, message="未找到")
    if body.name: item.name = body.name
    if body.icon: item.icon = body.icon
    db.commit()
    return R(data=_row(item), message="更新成功")

@router.delete("/categories/{cid}")
def cat_remove(cid: str, db: Session = Depends(get_db)):
    db.query(WFCategory).filter(WFCategory.id == cid).delete(); db.commit()
    return R(message="删除成功")

# ==================== 工作流 ====================
@router.get("/")
def get_all(db: Session = Depends(get_db)):
    return R(data=[_row(r) for r in db.query(Workflow).all()])

@router.get("/stats")
def get_stats(db: Session = Depends(get_db)):
    rows = db.query(Workflow).all()
    return R(data={
        "total": len(rows),
        "running": sum(1 for w in rows if w.status == "running"),
        "stopped": sum(1 for w in rows if w.status == "stopped"),
        "total_nodes": sum(len(w.nodes or []) for w in rows),
        "total_connections": sum(len(w.connections or []) for w in rows)
    })

@router.post("/")
def create(body: WorkflowSchema, db: Session = Depends(get_db)):
    item = Workflow(
        id=body.id or ("wf_" + _uid()), name=body.name, description=body.description,
        category=body.category, status=body.status,
        nodes=body.nodes, connections=body.connections, variables=body.variables
    )
    db.add(item); db.commit(); db.refresh(item)
    return R(data=_row(item), message="创建成功")

@router.put("/all")
def set_all(data: list = Body(...), db: Session = Depends(get_db)):
    db.query(Workflow).delete()
    for i in data:
        db.add(Workflow(**{k: v for k, v in i.items() if k in Workflow.__table__.columns.keys()}))
    db.commit()
    return R(message="保存成功")

@router.get("/{wid}")
def get_by_id(wid: str, db: Session = Depends(get_db)):
    item = db.query(Workflow).filter(Workflow.id == wid).first()
    if not item: return R(code=404, success=False, message="未找到")
    return R(data=_row(item))

@router.put("/{wid}")
def update(wid: str, body: dict = Body(...), db: Session = Depends(get_db)):
    item = db.query(Workflow).filter(Workflow.id == wid).first()
    if not item: return R(code=404, success=False, message="未找到")
    for k, v in body.items():
        if hasattr(item, k): setattr(item, k, v)
    db.commit()
    return R(data=_row(item), message="更新成功")

@router.delete("/{wid}")
def remove(wid: str, db: Session = Depends(get_db)):
    db.query(Workflow).filter(Workflow.id == wid).delete(); db.commit()
    return R(message="删除成功")

@router.put("/{wid}/toggle_status")
def toggle_status(wid: str, db: Session = Depends(get_db)):
    item = db.query(Workflow).filter(Workflow.id == wid).first()
    if not item: return R(code=404, success=False, message="未找到")
    item.status = "stopped" if item.status == "running" else "running"
    db.commit()
    return R(data=_row(item))

@router.put("/{wid}/canvas")
def save_canvas(wid: str, body: dict = Body(...), db: Session = Depends(get_db)):
    item = db.query(Workflow).filter(Workflow.id == wid).first()
    if not item: return R(code=404, success=False, message="未找到")
    item.nodes = body.get("nodes", [])
    item.connections = body.get("connections", [])
    db.commit()
    return R(data=_row(item), message="画布已保存")

@router.post("/{wid}/nodes")
def add_node(wid: str, body: dict = Body(...), db: Session = Depends(get_db)):
    item = db.query(Workflow).filter(Workflow.id == wid).first()
    if not item: return R(code=404, success=False, message="未找到")
    nodes = list(item.nodes or [])
    node = {"id": _uid(), **body}
    nodes.append(node)
    item.nodes = nodes
    db.commit()
    return R(data=node, message="节点已添加")

@router.delete("/{wid}/nodes/{nid}")
def remove_node(wid: str, nid: str, db: Session = Depends(get_db)):
    item = db.query(Workflow).filter(Workflow.id == wid).first()
    if not item: return R(code=404, success=False, message="未找到")
    item.nodes = [n for n in (item.nodes or []) if n.get("id") != nid]
    item.connections = [c for c in (item.connections or []) if c.get("from") != nid and c.get("to") != nid]
    db.commit()
    return R(message="节点已删除")

@router.post("/{wid}/connections")
def add_connection(wid: str, body: dict = Body(...), db: Session = Depends(get_db)):
    item = db.query(Workflow).filter(Workflow.id == wid).first()
    if not item: return R(code=404, success=False, message="未找到")
    conns = list(item.connections or [])
    conns.append({"from": body.get("from_id"), "to": body.get("to_id"), "active": False})
    item.connections = conns
    db.commit()
    return R(message="连接已创建")

@router.post("/{wid}/execute")
def execute(wid: str, db: Session = Depends(get_db)):
    item = db.query(Workflow).filter(Workflow.id == wid).first()
    if not item: return R(code=404, success=False, message="未找到")
    item.status = "running"
    item.last_run = datetime.utcnow()
    db.commit()
    return R(data={"workflow_id": wid, "status": "started"}, message="工作流已启动")