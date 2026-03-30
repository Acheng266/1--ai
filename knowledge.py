"""
================================================================
知识库路由
对应前端 API.Knowledge + API.Knowledge.category
================================================================
"""

import time, random, os
from datetime import datetime
from fastapi import APIRouter, Depends, Body, Query, UploadFile, File
from sqlalchemy.orm import Session
from backend.database import get_db
from backend.models import KBCategory, KBDocument, R, CategorySchema, KBDocSchema
from backend.utils.vector import split_text

router = APIRouter(prefix="/knowledge", tags=["知识库"])

UPLOAD_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)


def _uid():
    return hex(int(time.time() * 1000))[2:] + hex(random.randint(0, 0xFFFFFF))[2:]


def _row(r):
    d = {c.name: getattr(r, c.name) for c in r.__table__.columns}
    for k in d:
        if isinstance(d[k], datetime):
            d[k] = d[k].isoformat()
    return d


# ==================== 分类 ====================
@router.get("/categories")
def cat_get_all(db: Session = Depends(get_db)):
    return R(data=[_row(r) for r in db.query(KBCategory).all()])

@router.post("/categories")
def cat_create(body: CategorySchema, db: Session = Depends(get_db)):
    item = KBCategory(id=body.id or ("kbc_" + _uid()), name=body.name, icon=body.icon)
    db.add(item); db.commit(); db.refresh(item)
    return R(data=_row(item), message="创建成功")

@router.put("/categories/all")
def cat_set_all(data: list = Body(...), db: Session = Depends(get_db)):
    db.query(KBCategory).delete()
    for i in data:
        db.add(KBCategory(**{k: v for k, v in i.items() if k in KBCategory.__table__.columns.keys()}))
    db.commit()
    return R(message="保存成功")

@router.put("/categories/{cid}")
def cat_update(cid: str, body: CategorySchema, db: Session = Depends(get_db)):
    item = db.query(KBCategory).filter(KBCategory.id == cid).first()
    if not item: return R(code=404, success=False, message="未找到")
    if body.name: item.name = body.name
    if body.icon: item.icon = body.icon
    db.commit()
    return R(data=_row(item), message="更新成功")

@router.delete("/categories/{cid}")
def cat_remove(cid: str, db: Session = Depends(get_db)):
    db.query(KBCategory).filter(KBCategory.id == cid).delete()
    db.commit()
    return R(message="删除成功")

# ==================== 文档 ====================
@router.get("/")
def get_all(db: Session = Depends(get_db)):
    return R(data=[_row(r) for r in db.query(KBDocument).all()])

@router.get("/search")
def search(keyword: str = Query(""), db: Session = Depends(get_db)):
    rows = db.query(KBDocument).all()
    if not keyword:
        return R(data=[_row(r) for r in rows])
    q = keyword.lower()
    result = [_row(r) for r in rows if q in (r.name or "").lower() or q in (r.content or "").lower()]
    return R(data=result)

@router.get("/stats")
def get_stats(db: Session = Depends(get_db)):
    docs = db.query(KBDocument).all()
    cats = db.query(KBCategory).all()
    return R(data={
        "total_documents": len(docs), "total_categories": len(cats),
        "total_size": sum(d.size or 0 for d in docs),
        "total_chunks": sum(d.chunks or 0 for d in docs)
    })

@router.post("/")
def create(body: KBDocSchema, db: Session = Depends(get_db)):
    item = KBDocument(
        id=body.id or ("kb_" + _uid()), name=body.name, type=body.type,
        category=body.category, size=body.size, content=body.content,
        chunks=body.chunks or len(split_text(body.content)), status=body.status
    )
    db.add(item); db.commit(); db.refresh(item)
    return R(data=_row(item), message="创建成功")

@router.post("/upload")
def upload(body: dict = Body(...), db: Session = Depends(get_db)):
    item = KBDocument(
        id=_uid(), name=body.get("name", ""), type=body.get("type", "text"),
        category=body.get("category", ""), size=body.get("size", 0),
        content=body.get("content", ""), status="active",
        chunks=len(split_text(body.get("content", ""))) or random.randint(10, 60)
    )
    db.add(item); db.commit(); db.refresh(item)
    return R(data=_row(item), message="上传成功")

@router.put("/all")
def set_all(data: list = Body(...), db: Session = Depends(get_db)):
    db.query(KBDocument).delete()
    for i in data:
        db.add(KBDocument(**{k: v for k, v in i.items() if k in KBDocument.__table__.columns.keys()}))
    db.commit()
    return R(message="保存成功")

@router.post("/batch_remove")
def batch_remove(body: dict = Body(...), db: Session = Depends(get_db)):
    ids = body.get("ids", [])
    db.query(KBDocument).filter(KBDocument.id.in_(ids)).delete(synchronize_session=False)
    db.commit()
    return R(message="批量删除成功")

@router.get("/category/{cat_id}")
def get_by_category(cat_id: str, db: Session = Depends(get_db)):
    rows = db.query(KBDocument).filter(KBDocument.category == cat_id).all()
    return R(data=[_row(r) for r in rows])

@router.get("/{did}")
def get_by_id(did: str, db: Session = Depends(get_db)):
    item = db.query(KBDocument).filter(KBDocument.id == did).first()
    if not item: return R(code=404, success=False, message="未找到")
    return R(data=_row(item))

@router.put("/{did}")
def update(did: str, body: dict = Body(...), db: Session = Depends(get_db)):
    item = db.query(KBDocument).filter(KBDocument.id == did).first()
    if not item: return R(code=404, success=False, message="未找到")
    for k, v in body.items():
        if hasattr(item, k): setattr(item, k, v)
    db.commit()
    return R(data=_row(item), message="更新成功")

@router.delete("/{did}")
def remove(did: str, db: Session = Depends(get_db)):
    db.query(KBDocument).filter(KBDocument.id == did).delete()
    db.commit()
    return R(message="删除成功")