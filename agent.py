"""
================================================================
智能体路由
对应前端 API.Agent + API.Agent.category
================================================================
"""

import time
import random
from datetime import datetime
from fastapi import APIRouter, Depends, Body, Query
from sqlalchemy.orm import Session
from backend.database import get_db
from backend.models import Agent, AgentCategory, R, AgentSchema, CategorySchema
from backend.utils.ai_adapter import ai_adapter

router = APIRouter(prefix="/agents", tags=["智能体"])


def _uid():
    return hex(int(time.time() * 1000))[2:] + hex(random.randint(0, 0xFFFFFF))[2:]


def _now():
    return datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")


def _row_to_dict(row):
    """ORM对象转dict"""
    d = {c.name: getattr(row, c.name) for c in row.__table__.columns}
    for k in d:
        if isinstance(d[k], datetime):
            d[k] = d[k].isoformat()
    return d


# ==================== 分类 ====================

@router.get("/categories")
def cat_get_all(db: Session = Depends(get_db)):
    rows = db.query(AgentCategory).order_by(AgentCategory.order).all()
    return R(data=[_row_to_dict(r) for r in rows])


@router.post("/categories")
def cat_create(body: CategorySchema, db: Session = Depends(get_db)):
    item = AgentCategory(
        id=body.id or ("cat_" + _uid()),
        name=body.name, icon=body.icon, order=body.order or 0
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return R(data=_row_to_dict(item), message="创建成功")


@router.put("/categories/all")
def cat_set_all(data: list = Body(...), db: Session = Depends(get_db)):
    db.query(AgentCategory).delete()
    for item in data:
        db.add(AgentCategory(**{k: v for k, v in item.items() if k in AgentCategory.__table__.columns.keys()}))
    db.commit()
    return R(message="保存成功")


@router.put("/categories/swap")
def cat_swap(body: dict = Body(...), db: Session = Depends(get_db)):
    a = db.query(AgentCategory).filter(AgentCategory.id == body.get("from_id")).first()
    b = db.query(AgentCategory).filter(AgentCategory.id == body.get("to_id")).first()
    if not a or not b:
        return R(code=404, success=False, message="分类不存在")
    a.order, b.order = b.order, a.order
    db.commit()
    return R(message="排序成功")


@router.put("/categories/{cid}")
def cat_update(cid: str, body: CategorySchema, db: Session = Depends(get_db)):
    item = db.query(AgentCategory).filter(AgentCategory.id == cid).first()
    if not item:
        return R(code=404, success=False, message="未找到")
    if body.name:
        item.name = body.name
    if body.icon:
        item.icon = body.icon
    if body.order is not None:
        item.order = body.order
    db.commit()
    return R(data=_row_to_dict(item), message="更新成功")


@router.delete("/categories/{cid}")
def cat_remove(cid: str, db: Session = Depends(get_db)):
    item = db.query(AgentCategory).filter(AgentCategory.id == cid).first()
    if not item:
        return R(code=404, success=False, message="未找到")
    db.delete(item)
    db.commit()
    return R(message="删除成功")


# ==================== 智能体 CRUD ====================

@router.get("/")
def get_all(db: Session = Depends(get_db)):
    rows = db.query(Agent).all()
    return R(data=[_row_to_dict(r) for r in rows])


@router.get("/search")
def search(keyword: str = Query(""), db: Session = Depends(get_db)):
    q = keyword.lower()
    rows = db.query(Agent).all()
    if not q:
        return R(data=[_row_to_dict(r) for r in rows])
    result = [_row_to_dict(r) for r in rows if q in (r.name or "").lower() or q in (r.desc or "").lower()]
    return R(data=result)


@router.post("/")
def create(body: AgentSchema, db: Session = Depends(get_db)):
    item = Agent(
        id=body.id or ("a_" + _uid()),
        name=body.name, icon=body.icon, desc=body.desc,
        cat=body.cat, status=body.status, model=body.model,
        prompt=body.prompt, prompt_history=body.prompt_history,
        kb=body.kb, corpus=body.corpus,
        train_logs=body.train_logs, answer_logs=body.answer_logs,
        style=body.style
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return R(data=_row_to_dict(item), message="创建成功")


@router.put("/all")
def set_all(data: list = Body(...), db: Session = Depends(get_db)):
    db.query(Agent).delete()
    for item in data:
        db.add(Agent(**{k: v for k, v in item.items() if k in Agent.__table__.columns.keys()}))
    db.commit()
    return R(message="保存成功")


@router.post("/batch_remove")
def batch_remove(body: dict = Body(...), db: Session = Depends(get_db)):
    ids = body.get("ids", [])
    count = db.query(Agent).filter(Agent.id.in_(ids)).delete(synchronize_session=False)
    db.commit()
    return R(message=f"删除{count}条")


@router.post("/batch_move")
def batch_move(body: dict = Body(...), db: Session = Depends(get_db)):
    ids = body.get("ids", [])
    cat_id = body.get("category_id", "")
    db.query(Agent).filter(Agent.id.in_(ids)).update({"cat": cat_id}, synchronize_session=False)
    db.commit()
    return R(message=f"移动{len(ids)}个")


@router.get("/{aid}")
def get_by_id(aid: str, db: Session = Depends(get_db)):
    item = db.query(Agent).filter(Agent.id == aid).first()
    if not item:
        return R(code=404, success=False, message="未找到")
    return R(data=_row_to_dict(item))


@router.put("/{aid}")
def update(aid: str, body: dict = Body(...), db: Session = Depends(get_db)):
    item = db.query(Agent).filter(Agent.id == aid).first()
    if not item:
        return R(code=404, success=False, message="未找到")
    for k, v in body.items():
        if hasattr(item, k):
            setattr(item, k, v)
    item.updated_at = datetime.utcnow()
    db.commit()
    return R(data=_row_to_dict(item), message="更新成功")


@router.delete("/{aid}")
def remove(aid: str, db: Session = Depends(get_db)):
    item = db.query(Agent).filter(Agent.id == aid).first()
    if not item:
        return R(code=404, success=False, message="未找到")
    db.delete(item)
    db.commit()
    return R(message="删除成功")


@router.put("/{aid}/toggle_status")
def toggle_status(aid: str, db: Session = Depends(get_db)):
    item = db.query(Agent).filter(Agent.id == aid).first()
    if not item:
        return R(code=404, success=False, message="未找到")
    item.status = "stopped" if item.status == "running" else "running"
    db.commit()
    return R(data=_row_to_dict(item))


@router.put("/{aid}/prompt")
def save_prompt(aid: str, body: dict = Body(...), db: Session = Depends(get_db)):
    item = db.query(Agent).filter(Agent.id == aid).first()
    if not item:
        return R(code=404, success=False, message="未找到")
    new_prompt = body.get("prompt_text", "")
    history = list(item.prompt_history or [])
    if item.prompt and item.prompt != new_prompt:
        history.insert(0, {"text": item.prompt, "time": _now()})
        if len(history) > 20:
            history = history[:20]
    item.prompt = new_prompt
    item.prompt_history = history
    db.commit()
    return R(data=_row_to_dict(item), message="提示词已保存")


@router.put("/{aid}/knowledge")
def bind_knowledge(aid: str, body: dict = Body(...), db: Session = Depends(get_db)):
    item = db.query(Agent).filter(Agent.id == aid).first()
    if not item:
        return R(code=404, success=False, message="未找到")
    item.kb = body.get("kb_ids", [])
    db.commit()
    return R(data=_row_to_dict(item), message="知识库关联已更新")


@router.put("/{aid}/model")
def bind_model(aid: str, body: dict = Body(...), db: Session = Depends(get_db)):
    item = db.query(Agent).filter(Agent.id == aid).first()
    if not item:
        return R(code=404, success=False, message="未找到")
    item.model = body.get("model_id", "")
    db.commit()
    return R(data=_row_to_dict(item), message="模型绑定成功")


@router.post("/{aid}/corpus")
def add_corpus(aid: str, body: dict = Body(...), db: Session = Depends(get_db)):
    item = db.query(Agent).filter(Agent.id == aid).first()
    if not item:
        return R(code=404, success=False, message="未找到")
    corpus = list(item.corpus or [])
    corpus.append({"q": body.get("question", ""), "a": body.get("answer", ""), "id": _uid()})
    item.corpus = corpus
    logs = list(item.train_logs or [])
    logs.insert(0, {"msg": f"手动添加语料：{body.get('question', '')}", "type": "success", "time": _now()})
    item.train_logs = logs
    db.commit()
    return R(data=_row_to_dict(item), message="语料添加成功")


@router.delete("/{aid}/corpus/{index}")
def remove_corpus(aid: str, index: int, db: Session = Depends(get_db)):
    item = db.query(Agent).filter(Agent.id == aid).first()
    if not item:
        return R(code=404, success=False, message="未找到")
    corpus = list(item.corpus or [])
    if 0 <= index < len(corpus):
        corpus.pop(index)
        item.corpus = corpus
        db.commit()
    return R(data=_row_to_dict(item), message="语料删除成功")


@router.post("/{aid}/train")
def auto_train(aid: str, body: dict = Body(...), db: Session = Depends(get_db)):
    item = db.query(Agent).filter(Agent.id == aid).first()
    if not item:
        return R(code=404, success=False, message="未找到")
    train_type = body.get("train_type", "all")
    messages = {
        "dialog": "自动学习对话记录完成",
        "kb": "自动学习知识库内容完成",
        "prompt": "提示词自动优化完成",
        "all": "全面训练完成：对话+知识库+提示词"
    }
    logs = list(item.train_logs or [])
    logs.insert(0, {
        "msg": f"{messages.get(train_type, '训练完成')} ({random.randint(5, 25)}条知识)",
        "type": "success", "time": _now()
    })
    item.train_logs = logs
    item.status = "running"
    db.commit()
    return R(data=_row_to_dict(item), message="训练完成")


@router.put("/{aid}/style")
def save_style(aid: str, body: dict = Body(...), db: Session = Depends(get_db)):
    item = db.query(Agent).filter(Agent.id == aid).first()
    if not item:
        return R(code=404, success=False, message="未找到")
    item.style = body.get("style", item.style)
    db.commit()
    return R(data=_row_to_dict(item), message="风格设置已保存")


@router.post("/{aid}/chat")
def chat(aid: str, body: dict = Body(...), db: Session = Depends(get_db)):
    item = db.query(Agent).filter(Agent.id == aid).first()
    if not item:
        return R(code=404, success=False, message="智能体不存在")
    message = body.get("message", "")
    reply = ai_adapter.mock_chat(message, item.corpus)

    answer_logs = list(item.answer_logs or [])
    answer_logs.insert(0, {"q": message, "a": reply, "time": _now()})
    if len(answer_logs) > 500:
        answer_logs = answer_logs[:500]
    item.answer_logs = answer_logs
    db.commit()
    return R(data={"reply": reply, "agent_id": aid}, message="回复成功")