"""
================================================================
AI模型路由
对应前端 API.Model
================================================================
"""

import time
import random
from datetime import datetime
from fastapi import APIRouter, Depends, Body
from sqlalchemy.orm import Session
from backend.database import get_db
from backend.models import AIModel, R, ModelSchema
from backend.utils.ai_adapter import ai_adapter

router = APIRouter(prefix="/models", tags=["模型管理"])


def _uid():
    return hex(int(time.time() * 1000))[2:] + hex(random.randint(0, 0xFFFFFF))[2:]


def _row(r):
    d = {c.name: getattr(r, c.name) for c in r.__table__.columns}
    for k in d:
        if isinstance(d[k], datetime):
            d[k] = d[k].isoformat()
    return d


@router.get("/")
def get_all(db: Session = Depends(get_db)):
    return R(data=[_row(r) for r in db.query(AIModel).all()])


@router.post("/")
def create(body: ModelSchema, db: Session = Depends(get_db)):
    item = AIModel(
        id=body.id or ("m_" + _uid()),
        name=body.name, icon=body.icon, type=body.type,
        endpoint=body.endpoint, key=body.key, model_id=body.model_id,
        addr=body.addr, port=body.port, status="offline"
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return R(data=_row(item), message="创建成功")


@router.put("/all")
def set_all(data: list = Body(...), db: Session = Depends(get_db)):
    db.query(AIModel).delete()
    for item in data:
        db.add(AIModel(**{k: v for k, v in item.items() if k in AIModel.__table__.columns.keys()}))
    db.commit()
    return R(message="保存成功")


@router.post("/test_all")
def test_all(db: Session = Depends(get_db)):
    rows = db.query(AIModel).all()
    results = []
    for m in rows:
        result = ai_adapter.mock_test()
        m.status = result["status"]
        m.latency = result.get("latency")
        m.last_test = datetime.utcnow()
        results.append({"id": m.id, "name": m.name, **result})
    db.commit()
    return R(data=results, message="批量测试完成")


@router.get("/{mid}")
def get_by_id(mid: str, db: Session = Depends(get_db)):
    item = db.query(AIModel).filter(AIModel.id == mid).first()
    if not item:
        return R(code=404, success=False, message="未找到")
    return R(data=_row(item))


@router.put("/{mid}")
def update(mid: str, body: dict = Body(...), db: Session = Depends(get_db)):
    item = db.query(AIModel).filter(AIModel.id == mid).first()
    if not item:
        return R(code=404, success=False, message="未找到")
    for k, v in body.items():
        if hasattr(item, k):
            setattr(item, k, v)
    db.commit()
    return R(data=_row(item), message="更新成功")


@router.delete("/{mid}")
def remove(mid: str, db: Session = Depends(get_db)):
    item = db.query(AIModel).filter(AIModel.id == mid).first()
    if not item:
        return R(code=404, success=False, message="未找到")
    db.delete(item)
    db.commit()
    return R(message="删除成功")


@router.post("/{mid}/test")
def test_connection(mid: str, db: Session = Depends(get_db)):
    item = db.query(AIModel).filter(AIModel.id == mid).first()
    if not item:
        return R(code=404, success=False, message="模型不存在")
    result = ai_adapter.mock_test()
    item.status = result["status"]
    item.latency = result.get("latency")
    item.last_test = datetime.utcnow()
    db.commit()
    if result["status"] == "online":
        return R(data=result)
    else:
        return R(code=408, success=False, message=result.get("message", "连接失败"))