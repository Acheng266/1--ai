"""
================================================================
权限路由
对应前端 API.Permission (角色/用户/日志) + API.Auth (登录)
================================================================
"""

import time, random
from datetime import datetime
from fastapi import APIRouter, Depends, Body, Query
from sqlalchemy.orm import Session
from backend.database import get_db
from backend.models import Role, User, OperationLog, R, RoleSchema, UserSchema, LogSchema

router = APIRouter(prefix="/permissions", tags=["权限中心"])

auth_router = APIRouter(prefix="/auth", tags=["认证"])


def _uid():
    return hex(int(time.time() * 1000))[2:] + hex(random.randint(0, 0xFFFFFF))[2:]


def _now():
    return datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")


def _row(r):
    d = {c.name: getattr(r, c.name) for c in r.__table__.columns}
    for k in d:
        if isinstance(d[k], datetime): d[k] = d[k].isoformat()
    return d


def _add_log(db, log_type, icon, title, detail, operator="当前用户"):
    log = OperationLog(
        id="log_" + _uid(), type=log_type, icon=icon,
        title=title, detail=detail, operator=operator, time=_now()
    )
    db.add(log)
    # 限制日志总数
    count = db.query(OperationLog).count()
    if count > 500:
        oldest = db.query(OperationLog).order_by(OperationLog.created_at).first()
        if oldest:
            db.delete(oldest)


# ==================== 统计 ====================
@router.get("/stats")
def get_stats(db: Session = Depends(get_db)):
    roles = db.query(Role).all()
    users = db.query(User).all()
    logs_count = db.query(OperationLog).count()
    return R(data={
        "total_roles": len(roles), "total_users": len(users),
        "active_users": sum(1 for u in users if u.status == "active"),
        "online_users": sum(1 for u in users if u.online == "online"),
        "disabled_users": sum(1 for u in users if u.status == "disabled"),
        "total_logs": logs_count
    })

# ==================== 角色 ====================
@router.get("/roles")
def role_get_all(db: Session = Depends(get_db)):
    return R(data=[_row(r) for r in db.query(Role).all()])

@router.post("/roles")
def role_create(body: RoleSchema, db: Session = Depends(get_db)):
    item = Role(id=body.id or ("role_" + _uid()), name=body.name, icon=body.icon, description=body.description, permissions=body.permissions)
    db.add(item)
    _add_log(db, "role", "➕", "创建角色", f"创建角色：{body.name}")
    db.commit(); db.refresh(item)
    return R(data=_row(item), message="创建成功")

@router.put("/roles/all")
def role_set_all(data: list = Body(...), db: Session = Depends(get_db)):
    db.query(Role).delete()
    for i in data:
        db.add(Role(**{k: v for k, v in i.items() if k in Role.__table__.columns.keys()}))
    db.commit()
    return R(message="保存成功")

@router.get("/roles/{rid}")
def role_get(rid: str, db: Session = Depends(get_db)):
    item = db.query(Role).filter(Role.id == rid).first()
    if not item: return R(code=404, success=False, message="未找到")
    return R(data=_row(item))

@router.put("/roles/{rid}")
def role_update(rid: str, body: RoleSchema, db: Session = Depends(get_db)):
    item = db.query(Role).filter(Role.id == rid).first()
    if not item: return R(code=404, success=False, message="未找到")
    if body.name: item.name = body.name
    if body.icon: item.icon = body.icon
    if body.description is not None: item.description = body.description
    _add_log(db, "role", "✏️", "编辑角色", f"编辑角色：{item.name}")
    db.commit()
    return R(data=_row(item), message="更新成功")

@router.delete("/roles/{rid}")
def role_remove(rid: str, db: Session = Depends(get_db)):
    item = db.query(Role).filter(Role.id == rid).first()
    if not item: return R(code=404, success=False, message="未找到")
    # 从用户中移除
    for u in db.query(User).all():
        if rid in (u.roles or []):
            u.roles = [r for r in u.roles if r != rid]
    _add_log(db, "danger", "🗑️", "删除角色", f"删除角色：{item.name}")
    db.delete(item); db.commit()
    return R(message="删除成功")

@router.put("/roles/{rid}/permissions")
def role_save_perms(rid: str, body: dict = Body(...), db: Session = Depends(get_db)):
    item = db.query(Role).filter(Role.id == rid).first()
    if not item: return R(code=404, success=False, message="未找到")
    item.permissions = body.get("permissions", {})
    _add_log(db, "permission", "🔐", "保存权限", f'保存角色 "{item.name}" 权限配置')
    db.commit()
    return R(data=_row(item), message="权限已保存")

@router.put("/roles/{rid}/reset_permissions")
def role_reset_perms(rid: str, db: Session = Depends(get_db)):
    item = db.query(Role).filter(Role.id == rid).first()
    if not item: return R(code=404, success=False, message="未找到")
    item.permissions = {k: False for k in (item.permissions or {})}
    _add_log(db, "permission", "🔄", "重置权限", f'重置角色 "{item.name}" 所有权限')
    db.commit()
    return R(data=_row(item), message="权限已重置")

@router.put("/roles/{rid}/select_all")
def role_select_all(rid: str, db: Session = Depends(get_db)):
    item = db.query(Role).filter(Role.id == rid).first()
    if not item: return R(code=404, success=False, message="未找到")
    item.permissions = {k: True for k in (item.permissions or {})}
    _add_log(db, "permission", "✅", "全选权限", f'全选角色 "{item.name}" 所有权限')
    db.commit()
    return R(data=_row(item), message="已全选")

@router.get("/roles/{rid}/members")
def role_members(rid: str, db: Session = Depends(get_db)):
    count = sum(1 for u in db.query(User).all() if rid in (u.roles or []))
    return R(data={"count": count})

# ==================== 用户 ====================
@router.get("/users")
def user_get_all(db: Session = Depends(get_db)):
    return R(data=[_row(r) for r in db.query(User).all()])

@router.get("/users/search")
def user_search(keyword: str = Query(""), db: Session = Depends(get_db)):
    rows = db.query(User).all()
    if not keyword: return R(data=[_row(r) for r in rows])
    q = keyword.lower()
    return R(data=[_row(r) for r in rows if q in (r.name or "").lower() or q in (r.email or "").lower()])

@router.post("/users")
def user_create(body: UserSchema, db: Session = Depends(get_db)):
    item = User(id=body.id or ("u_" + _uid()), name=body.name, email=body.email, roles=body.roles, status=body.status, online=body.online)
    db.add(item)
    _add_log(db, "user", "➕", "添加用户", f"添加用户：{body.name}")
    db.commit(); db.refresh(item)
    return R(data=_row(item), message="创建成功")

@router.put("/users/all")
def user_set_all(data: list = Body(...), db: Session = Depends(get_db)):
    db.query(User).delete()
    for i in data:
        db.add(User(**{k: v for k, v in i.items() if k in User.__table__.columns.keys()}))
    db.commit()
    return R(message="保存成功")

@router.get("/users/role/{role_id}")
def user_by_role(role_id: str, db: Session = Depends(get_db)):
    return R(data=[_row(u) for u in db.query(User).all() if role_id in (u.roles or [])])

@router.get("/users/{uid}")
def user_get(uid: str, db: Session = Depends(get_db)):
    item = db.query(User).filter(User.id == uid).first()
    if not item: return R(code=404, success=False, message="未找到")
    return R(data=_row(item))

@router.put("/users/{uid}")
def user_update(uid: str, body: UserSchema, db: Session = Depends(get_db)):
    item = db.query(User).filter(User.id == uid).first()
    if not item: return R(code=404, success=False, message="未找到")
    if body.name: item.name = body.name
    if body.email is not None: item.email = body.email
    if body.roles is not None: item.roles = body.roles
    if body.status: item.status = body.status
    if body.online: item.online = body.online
    _add_log(db, "user", "✏️", "编辑用户", f"编辑用户：{item.name}")
    db.commit()
    return R(data=_row(item), message="更新成功")

@router.delete("/users/{uid}")
def user_remove(uid: str, db: Session = Depends(get_db)):
    item = db.query(User).filter(User.id == uid).first()
    if not item: return R(code=404, success=False, message="未找到")
    _add_log(db, "danger", "🗑️", "删除用户", f"删除用户：{item.name}")
    db.delete(item); db.commit()
    return R(message="删除成功")

@router.put("/users/{uid}/toggle_status")
def user_toggle(uid: str, db: Session = Depends(get_db)):
    item = db.query(User).filter(User.id == uid).first()
    if not item: return R(code=404, success=False, message="未找到")
    item.status = "disabled" if item.status == "active" else "active"
    if item.status == "disabled": item.online = "offline"
    label = "禁用" if item.status == "disabled" else "启用"
    _add_log(db, "danger" if item.status == "disabled" else "user", "🚫" if item.status == "disabled" else "✅", f"{label}用户", f"{label}用户：{item.name}")
    db.commit()
    return R(data=_row(item))

@router.put("/users/{uid}/roles")
def user_assign_roles(uid: str, body: dict = Body(...), db: Session = Depends(get_db)):
    item = db.query(User).filter(User.id == uid).first()
    if not item: return R(code=404, success=False, message="未找到")
    item.roles = body.get("role_ids", [])
    roles_all = db.query(Role).all()
    names = ", ".join(r.name for r in roles_all if r.id in item.roles)
    _add_log(db, "user", "🏷️", "分配角色", f'用户 "{item.name}" 角色变更为：{names}')
    db.commit()
    return R(data=_row(item), message="角色分配成功")

# ==================== 日志 ====================
@router.get("/logs")
def log_get_all(db: Session = Depends(get_db)):
    rows = db.query(OperationLog).order_by(OperationLog.created_at.desc()).all()
    return R(data=[_row(r) for r in rows])

@router.post("/logs")
def log_add(body: LogSchema, db: Session = Depends(get_db)):
    _add_log(db, body.type, body.icon, body.title, body.detail, body.operator)
    db.commit()
    return R(message="日志已记录")

@router.get("/logs/search")
def log_search(keyword: str = Query(""), db: Session = Depends(get_db)):
    rows = db.query(OperationLog).order_by(OperationLog.created_at.desc()).all()
    if not keyword: return R(data=[_row(r) for r in rows])
    q = keyword.lower()
    return R(data=[_row(r) for r in rows if q in (r.title or "").lower() or q in (r.detail or "").lower() or q in (r.operator or "").lower()])

@router.get("/logs/type/{log_type}")
def log_by_type(log_type: str, db: Session = Depends(get_db)):
    rows = db.query(OperationLog).filter(OperationLog.type == log_type).order_by(OperationLog.created_at.desc()).all()
    return R(data=[_row(r) for r in rows])

@router.delete("/logs")
def log_clear(db: Session = Depends(get_db)):
    db.query(OperationLog).delete(); db.commit()
    return R(message="日志已清空")


# ==================== 认证 ====================
@auth_router.post("/login")
def login(body: dict = Body(...)):
    username = body.get("username", "")
    if not username:
        return R(code=400, success=False, message="用户名不能为空")
    token = "token_" + _uid()
    return R(data={"token": token, "username": username, "login_time": _now()}, message="登录成功")

@auth_router.post("/logout")
def logout():
    return R(message="已退出")

@auth_router.get("/me")
def get_me():
    return R(data={"username": "admin", "role": "admin"})