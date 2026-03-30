"""
================================================================
项目路由
对应前端 API.Project + API.Project.category + API.Project.task
================================================================
"""

import time, random
from datetime import datetime
from fastapi import APIRouter, Depends, Body
from sqlalchemy.orm import Session
from backend.database import get_db
from backend.models import Project, PJCategory, R, ProjectSchema, CategorySchema

router = APIRouter(prefix="/projects", tags=["项目中心"])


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
    return R(data=[_row(r) for r in db.query(PJCategory).all()])

@router.post("/categories")
def cat_create(body: CategorySchema, db: Session = Depends(get_db)):
    item = PJCategory(id=body.id or ("pjc_" + _uid()), name=body.name, icon=body.icon)
    db.add(item); db.commit(); db.refresh(item)
    return R(data=_row(item), message="创建成功")

@router.put("/categories/all")
def cat_set_all(data: list = Body(...), db: Session = Depends(get_db)):
    db.query(PJCategory).delete()
    for i in data:
        db.add(PJCategory(**{k: v for k, v in i.items() if k in PJCategory.__table__.columns.keys()}))
    db.commit()
    return R(message="保存成功")

@router.put("/categories/{cid}")
def cat_update(cid: str, body: CategorySchema, db: Session = Depends(get_db)):
    item = db.query(PJCategory).filter(PJCategory.id == cid).first()
    if not item: return R(code=404, success=False, message="未找到")
    if body.name: item.name = body.name
    if body.icon: item.icon = body.icon
    db.commit()
    return R(data=_row(item), message="更新成功")

@router.delete("/categories/{cid}")
def cat_remove(cid: str, db: Session = Depends(get_db)):
    db.query(PJCategory).filter(PJCategory.id == cid).delete(); db.commit()
    return R(message="删除成功")

# ==================== 项目 ====================
@router.get("/")
def get_all(db: Session = Depends(get_db)):
    return R(data=[_row(r) for r in db.query(Project).all()])

@router.get("/stats")
def get_stats(db: Session = Depends(get_db)):
    rows = db.query(Project).all()
    total_tasks = done_tasks = overdue = 0
    now = datetime.utcnow()
    for p in rows:
        for t in (p.tasks or []):
            total_tasks += 1
            if t.get("status") == "done": done_tasks += 1
            due = t.get("due")
            if due:
                try:
                    if datetime.fromisoformat(due) < now and t.get("status") != "done": overdue += 1
                except: pass
    return R(data={
        "total_projects": len(rows),
        "active": sum(1 for p in rows if p.status == "active"),
        "completed": sum(1 for p in rows if p.status == "completed"),
        "paused": sum(1 for p in rows if p.status == "paused"),
        "total_tasks": total_tasks, "done_tasks": done_tasks, "overdue": overdue
    })

@router.post("/")
def create(body: ProjectSchema, db: Session = Depends(get_db)):
    item = Project(
        id=body.id or ("proj_" + _uid()), name=body.name, icon=body.icon,
        category=body.category, status=body.status,
        start_date=body.start_date, end_date=body.end_date,
        description=body.description, tasks=body.tasks
    )
    db.add(item); db.commit(); db.refresh(item)
    return R(data=_row(item), message="创建成功")

@router.put("/all")
def set_all(data: list = Body(...), db: Session = Depends(get_db)):
    db.query(Project).delete()
    for i in data:
        db.add(Project(**{k: v for k, v in i.items() if k in Project.__table__.columns.keys()}))
    db.commit()
    return R(message="保存成功")

@router.get("/{pid}")
def get_by_id(pid: str, db: Session = Depends(get_db)):
    item = db.query(Project).filter(Project.id == pid).first()
    if not item: return R(code=404, success=False, message="未找到")
    return R(data=_row(item))

@router.put("/{pid}")
def update(pid: str, body: dict = Body(...), db: Session = Depends(get_db)):
    item = db.query(Project).filter(Project.id == pid).first()
    if not item: return R(code=404, success=False, message="未找到")
    for k, v in body.items():
        if hasattr(item, k): setattr(item, k, v)
    db.commit()
    return R(data=_row(item), message="更新成功")

@router.delete("/{pid}")
def remove(pid: str, db: Session = Depends(get_db)):
    db.query(Project).filter(Project.id == pid).delete(); db.commit()
    return R(message="删除成功")

@router.put("/{pid}/toggle_status")
def toggle_status(pid: str, db: Session = Depends(get_db)):
    item = db.query(Project).filter(Project.id == pid).first()
    if not item: return R(code=404, success=False, message="未找到")
    item.status = "paused" if item.status == "active" else "active"
    db.commit()
    return R(data=_row(item))

@router.put("/{pid}/archive")
def archive(pid: str, db: Session = Depends(get_db)):
    item = db.query(Project).filter(Project.id == pid).first()
    if not item: return R(code=404, success=False, message="未找到")
    item.status = "completed"
    db.commit()
    return R(data=_row(item), message="项目已归档")

@router.get("/{pid}/progress")
def get_progress(pid: str, db: Session = Depends(get_db)):
    item = db.query(Project).filter(Project.id == pid).first()
    if not item: return R(code=404, success=False, message="未找到")
    tasks = item.tasks or []
    done = sum(1 for t in tasks if t.get("status") == "done")
    progress = round((done / len(tasks)) * 100) if tasks else 0
    return R(data={"total": len(tasks), "done": done, "progress": progress})

# ==================== 任务 ====================
@router.get("/{pid}/tasks")
def task_get_all(pid: str, db: Session = Depends(get_db)):
    item = db.query(Project).filter(Project.id == pid).first()
    if not item: return R(code=404, success=False, message="项目不存在")
    return R(data=item.tasks or [])

@router.post("/{pid}/tasks")
def task_create(pid: str, body: dict = Body(...), db: Session = Depends(get_db)):
    item = db.query(Project).filter(Project.id == pid).first()
    if not item: return R(code=404, success=False, message="项目不存在")
    tasks = list(item.tasks or [])
    task = {"id": "t_" + _uid(), **body}
    tasks.append(task)
    item.tasks = tasks
    db.commit()
    return R(data=task, message="任务创建成功")

@router.put("/{pid}/tasks/{tid}")
def task_update(pid: str, tid: str, body: dict = Body(...), db: Session = Depends(get_db)):
    item = db.query(Project).filter(Project.id == pid).first()
    if not item: return R(code=404, success=False, message="项目不存在")
    tasks = list(item.tasks or [])
    for i, t in enumerate(tasks):
        if t.get("id") == tid:
            tasks[i] = {**t, **body}
            break
    item.tasks = tasks
    db.commit()
    return R(message="任务更新成功")

@router.delete("/{pid}/tasks/{tid}")
def task_remove(pid: str, tid: str, db: Session = Depends(get_db)):
    item = db.query(Project).filter(Project.id == pid).first()
    if not item: return R(code=404, success=False, message="项目不存在")
    item.tasks = [t for t in (item.tasks or []) if t.get("id") != tid]
    db.commit()
    return R(message="任务删除成功")

@router.put("/{pid}/tasks/{tid}/move")
def task_move(pid: str, tid: str, body: dict = Body(...), db: Session = Depends(get_db)):
    item = db.query(Project).filter(Project.id == pid).first()
    if not item: return R(code=404, success=False, message="项目不存在")
    tasks = list(item.tasks or [])
    for t in tasks:
        if t.get("id") == tid:
            t["status"] = body.get("new_status", t.get("status"))
            break
    item.tasks = tasks
    db.commit()
    return R(message="任务状态已更新")