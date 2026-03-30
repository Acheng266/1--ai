"""
================================================================
Agent Boss 后端主入口
FastAPI + SQLite
启动: cd backend && uvicorn main:app --reload --port 3000
================================================================
"""

import os
import sys
import json
import time
from datetime import datetime
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Body
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse

# 将项目根目录加入path，确保backend包可导入
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT_DIR)

from backend.database import init_db, SessionLocal, get_db
from backend.models import (
    R, AgentCategory, Agent, AIModel,
    KBCategory, KBDocument, WFCategory, Workflow,
    PJCategory, Project, Role, User, OperationLog, Setting
)


# ================================================================
# 数据库初始化 + 默认数据填充
# ================================================================

def seed_defaults():
    """首次启动时填充默认数据"""
    db = SessionLocal()
    try:
        # 如果已有数据则跳过
        if db.query(Agent).count() > 0:
            return

        print("[Seed] 填充默认数据...")

        # 智能体分类
        for cat in [
            {"id": "cat_1", "name": "客服智能体", "icon": "💬", "order": 0},
            {"id": "cat_2", "name": "写作助手", "icon": "✍️", "order": 1},
            {"id": "cat_3", "name": "数据分析", "icon": "📊", "order": 2},
            {"id": "cat_4", "name": "编程助手", "icon": "💻", "order": 3},
        ]:
            db.add(AgentCategory(**cat))

        # 默认智能体
        db.add(Agent(
            id="a1", name="客服小助手", icon="💬", desc="自动回复客户常见问题",
            cat="cat_1", status="running", model="m2",
            prompt="你是一个专业的客服人员，回答要简洁礼貌。",
            prompt_history=[{"text": "你是客服", "time": "01-15 09:00"}],
            kb=["kb1"],
            corpus=[{"q": "退货流程", "a": "请在订单详情中点击申请退货"}, {"q": "发货时间", "a": "付款后48小时内发货"}],
            train_logs=[{"msg": "自动学习完成：12条知识", "type": "success", "time": "01-20 10:00"}],
            answer_logs=[{"q": "怎么退货", "a": "您可以在订单详情页面点击申请退货按钮。", "time": "01-22 09:30"}],
            style={"formality": 7, "creativity": 3, "professionalism": 8, "detail": 6}
        ))

        # 32个预置模型
        default_models = [
            {"id": "m1", "name": "豆包", "icon": "🫘", "type": "cloud", "endpoint": "https://api.doubao.com/v1", "model_id": "doubao-pro", "status": "online"},
            {"id": "m2", "name": "DeepSeek", "icon": "🔍", "type": "cloud", "endpoint": "https://api.deepseek.com/v1", "model_id": "deepseek-chat", "status": "online"},
            {"id": "m3", "name": "ChatGPT", "icon": "💚", "type": "cloud", "endpoint": "https://api.openai.com/v1", "model_id": "gpt-4o", "status": "online"},
            {"id": "m4", "name": "Claude", "icon": "🟠", "type": "cloud", "endpoint": "https://api.anthropic.com/v1", "model_id": "claude-3.5-sonnet", "status": "online"},
            {"id": "m5", "name": "Gemini", "icon": "💎", "type": "cloud", "endpoint": "https://generativelanguage.googleapis.com", "model_id": "gemini-1.5-pro", "status": "online"},
            {"id": "m6", "name": "文心一言", "icon": "📖", "type": "cloud", "endpoint": "https://aip.baidubce.com", "model_id": "ernie-4.0", "status": "online"},
            {"id": "m7", "name": "讯飞星火", "icon": "✨", "type": "cloud", "endpoint": "https://spark-api.xf-yun.com", "model_id": "spark-v3.5", "status": "online"},
            {"id": "m8", "name": "智谱GLM", "icon": "🧠", "type": "cloud", "endpoint": "https://open.bigmodel.cn/api", "model_id": "glm-4", "status": "online"},
            {"id": "m9", "name": "通义千问", "icon": "🌐", "type": "cloud", "endpoint": "https://dashscope.aliyuncs.com", "model_id": "qwen-max", "status": "online"},
            {"id": "m10", "name": "百川", "icon": "🌊", "type": "cloud", "endpoint": "https://api.baichuan-ai.com", "model_id": "baichuan-4", "status": "online"},
            {"id": "m11", "name": "月之暗面", "icon": "🌙", "type": "cloud", "endpoint": "https://api.moonshot.cn", "model_id": "moonshot-v1-128k", "status": "online"},
            {"id": "m12", "name": "Groq", "icon": "⚡", "type": "cloud", "endpoint": "https://api.groq.com", "model_id": "llama-3.1-70b", "status": "online"},
            {"id": "m13", "name": "Llama 3", "icon": "🦙", "type": "local", "addr": "127.0.0.1", "port": "11434", "status": "offline"},
            {"id": "m14", "name": "Mistral", "icon": "🌀", "type": "cloud", "endpoint": "https://api.mistral.ai", "model_id": "mistral-large", "status": "online"},
            {"id": "m15", "name": "Cohere", "icon": "🔗", "type": "cloud", "endpoint": "https://api.cohere.ai", "model_id": "command-r-plus", "status": "online"},
            {"id": "m16", "name": "Perplexity", "icon": "🔎", "type": "cloud", "endpoint": "https://api.perplexity.ai", "model_id": "pplx-70b-online", "status": "online"},
            {"id": "m17", "name": "腾讯混元", "icon": "🐧", "type": "cloud", "endpoint": "https://hunyuan.tencentcloudapi.com", "model_id": "hunyuan-pro", "status": "online"},
            {"id": "m18", "name": "百度千帆", "icon": "🚢", "type": "cloud", "endpoint": "https://qianfan.baidubce.com", "model_id": "ernie-3.5", "status": "online"},
            {"id": "m19", "name": "阿里云百炼", "icon": "🔥", "type": "cloud", "endpoint": "https://bailian.aliyuncs.com", "model_id": "bailian-v1", "status": "online"},
            {"id": "m20", "name": "金山云", "icon": "☁️", "type": "cloud", "endpoint": "https://api.ksyun.com", "model_id": "kingsoft-ai", "status": "online"},
            {"id": "m21", "name": "360智脑", "icon": "🛡️", "type": "cloud", "endpoint": "https://api.360.cn", "model_id": "360gpt-pro", "status": "online"},
            {"id": "m22", "name": "字节云雀", "icon": "🐦", "type": "cloud", "endpoint": "https://api.volcengine.com", "model_id": "skylark-pro", "status": "online"},
            {"id": "m23", "name": "京东言犀", "icon": "🐕", "type": "cloud", "endpoint": "https://api.jdcloud.com", "model_id": "yanxi-v1", "status": "online"},
            {"id": "m24", "name": "小米小爱", "icon": "📱", "type": "cloud", "endpoint": "https://api.ai.xiaomi.com", "model_id": "xiaoai-v1", "status": "online"},
            {"id": "m25", "name": "华为盘古", "icon": "🏔️", "type": "cloud", "endpoint": "https://api.huaweicloud.com", "model_id": "pangu-v3", "status": "online"},
            {"id": "m26", "name": "联想LeAI", "icon": "💻", "type": "cloud", "endpoint": "https://api.lenovo.com", "model_id": "leai-v1", "status": "online"},
            {"id": "m27", "name": "达摩院", "icon": "🏛️", "type": "cloud", "endpoint": "https://damo.alibaba.com", "model_id": "damo-nlp", "status": "online"},
            {"id": "m28", "name": "第四范式", "icon": "4️⃣", "type": "cloud", "endpoint": "https://api.4paradigm.com", "model_id": "sage-v1", "status": "online"},
            {"id": "m29", "name": "昆仑万维", "icon": "🌋", "type": "cloud", "endpoint": "https://api.kunlun.com", "model_id": "skywork-v1", "status": "online"},
            {"id": "m30", "name": "阶跃星辰", "icon": "🪜", "type": "cloud", "endpoint": "https://api.stepfun.com", "model_id": "step-1-200k", "status": "online"},
            {"id": "m31", "name": "MiniMax", "icon": "🔶", "type": "cloud", "endpoint": "https://api.minimax.chat", "model_id": "abab6-chat", "status": "online"},
            {"id": "m32", "name": "Zhipu AI", "icon": "🧩", "type": "cloud", "endpoint": "https://open.bigmodel.cn", "model_id": "glm-4-flash", "status": "online"},
        ]
        for m in default_models:
            db.add(AIModel(**{k: v for k, v in m.items() if k in AIModel.__table__.columns.keys()}))

        # 知识库分类
        for c in [
            {"id": "kbc_1", "name": "技术文档", "icon": "💻"},
            {"id": "kbc_2", "name": "产品资料", "icon": "📦"},
            {"id": "kbc_3", "name": "培训材料", "icon": "📚"},
        ]:
            db.add(KBCategory(**c))

        db.add(KBDocument(id="kb1", name="客服FAQ文档", type="text", category="kbc_1", size=25600, chunks=128, status="active"))

        # 工作流/项目分类
        db.add(WFCategory(id="wfc_1", name="自动化", icon="⚡"))
        db.add(WFCategory(id="wfc_2", name="数据处理", icon="📊"))
        db.add(PJCategory(id="pjc_1", name="产品项目", icon="🚀"))
        db.add(PJCategory(id="pjc_2", name="技术项目", icon="💻"))

        # 角色
        db.add(Role(id="role_admin", name="超级管理员", icon="👑", description="拥有所有权限", permissions={}))
        db.add(Role(id="role_editor", name="编辑者", icon="✏️", description="可编辑内容", permissions={}))
        db.add(Role(id="role_viewer", name="查看者", icon="👁️", description="仅可查看", permissions={}))

        # 用户
        db.add(User(id="u1", name="张三", email="zhangsan@example.com", roles=["role_admin"], status="active", online="online"))

        # 初始日志
        db.add(OperationLog(
            id="log_init", type="system", icon="🚀",
            title="系统初始化", detail="Agent Boss 后端启动完成",
            operator="系统", time=datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
        ))

        # 默认设置
        defaults_settings = {
            "site_name": "Agent Boss", "language": "zh-CN", "theme": "dark",
            "auto_save": "true", "notification": "true",
            "api_base_url": "", "default_model": "", "timezone": "Asia/Shanghai"
        }
        for k, v in defaults_settings.items():
            db.add(Setting(key=k, value=v))

        db.commit()
        print("[Seed] 默认数据填充完成")

    except Exception as e:
        db.rollback()
        print(f"[Seed] 填充失败: {e}")
    finally:
        db.close()


# ================================================================
# 生命周期
# ================================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    # 启动时
    init_db()
    seed_defaults()
    print("")
    print("\033[32m  ╔══════════════════════════════════════════╗\033[0m")
    print("\033[32m  ║                                          ║\033[0m")
    print("\033[32m  ║   🤖 Agent Boss Backend v2.0             ║\033[0m")
    print("\033[32m  ║   Framework: FastAPI + SQLite             ║\033[0m")
    print("\033[32m  ║   URL: http://localhost:3000              ║\033[0m")
    print("\033[32m  ║   API: /api/*                             ║\033[0m")
    print("\033[32m  ║                                          ║\033[0m")
    print("\033[32m  ╚══════════════════════════════════════════╝\033[0m")
    print("")
    yield
    # 关闭时
    print("[Server] 服务已停止")


# ================================================================
# 创建 FastAPI 应用
# ================================================================

app = FastAPI(
    title="Agent Boss API",
    version="2.0.0",
    description="智能体管理平台后端",
    lifespan=lifespan
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ================================================================
# 注册路由
# ================================================================

from backend.routes.agent import router as agent_router
from backend.routes.model import router as model_router
from backend.routes.knowledge import router as knowledge_router
from backend.routes.workflow import router as workflow_router
from backend.routes.project import router as project_router
from backend.routes.auth import router as permission_router, auth_router

app.include_router(agent_router, prefix="/api")
app.include_router(model_router, prefix="/api")
app.include_router(knowledge_router, prefix="/api")
app.include_router(workflow_router, prefix="/api")
app.include_router(project_router, prefix="/api")
app.include_router(permission_router, prefix="/api")
app.include_router(auth_router, prefix="/api")


# ================================================================
# 仪表盘路由（直接在main中定义，较简短）
# ================================================================

@app.get("/api/dashboard/overview")
def dashboard_overview():
    db = SessionLocal()
    try:
        agents = db.query(Agent).all()
        kb_docs = db.query(KBDocument).all()
        workflows = db.query(Workflow).all()
        projects = db.query(Project).all()
        users = db.query(User).all()
        models_list = db.query(AIModel).all()

        total_tasks = done_tasks = 0
        for p in projects:
            for t in (p.tasks or []):
                total_tasks += 1
                if t.get("status") == "done":
                    done_tasks += 1

        return R(data={
            "agents": {"total": len(agents), "running": sum(1 for a in agents if a.status == "running"), "stopped": sum(1 for a in agents if a.status == "stopped"), "training": sum(1 for a in agents if a.status == "training")},
            "knowledge": {"total_documents": len(kb_docs), "total_size": sum(d.size or 0 for d in kb_docs)},
            "workflows": {"total": len(workflows), "running": sum(1 for w in workflows if w.status == "running")},
            "projects": {"total": len(projects), "active": sum(1 for p in projects if p.status == "active"), "total_tasks": total_tasks, "done_tasks": done_tasks},
            "users": {"total": len(users), "online": sum(1 for u in users if u.online == "online")},
            "models": {"total": len(models_list), "online": sum(1 for m in models_list if m.status == "online")}
        })
    finally:
        db.close()


@app.get("/api/dashboard/activity")
def dashboard_activity(limit: int = 20):
    db = SessionLocal()
    try:
        rows = db.query(OperationLog).order_by(OperationLog.created_at.desc()).limit(limit).all()
        return R(data=[{c.name: getattr(r, c.name) for c in r.__table__.columns} for r in rows])
    finally:
        db.close()


# ================================================================
# 设置路由
# ================================================================

@app.get("/api/settings")
def settings_get_all():
    db = SessionLocal()
    try:
        rows = db.query(Setting).all()
        data = {r.key: r.value for r in rows}
        return R(data=data)
    finally:
        db.close()


@app.put("/api/settings")
def settings_save(body: dict = Body(...)):
    db = SessionLocal()
    try:
        for k, v in body.items():
            item = db.query(Setting).filter(Setting.key == k).first()
            if item:
                item.value = str(v)
            else:
                db.add(Setting(key=k, value=str(v)))
        db.commit()
        return R(message="设置已保存")
    finally:
        db.close()


@app.get("/api/settings/{key}")
def settings_get_key(key: str):
    db = SessionLocal()
    try:
        item = db.query(Setting).filter(Setting.key == key).first()
        return R(data=item.value if item else None)
    finally:
        db.close()


@app.put("/api/settings/{key}")
def settings_set_key(key: str, body: dict = Body(...)):
    db = SessionLocal()
    try:
        item = db.query(Setting).filter(Setting.key == key).first()
        if item:
            item.value = str(body.get("value", ""))
        else:
            db.add(Setting(key=key, value=str(body.get("value", ""))))
        db.commit()
        return R(message="设置已保存")
    finally:
        db.close()


# ================================================================
# 导入导出路由
# ================================================================

MODULE_TABLE_MAP = {
    "agents": [("agent_categories", AgentCategory), ("agents", Agent), ("models", AIModel)],
    "knowledge": [("kb_categories", KBCategory), ("kb_documents", KBDocument)],
    "workflows": [("wf_categories", WFCategory), ("workflows", Workflow)],
    "projects": [("pj_categories", PJCategory), ("projects", Project)],
    "permissions": [("roles", Role), ("users", User), ("operation_logs", OperationLog)],
}


@app.get("/api/data/export/{module}")
def export_data(module: str):
    if module == "all":
        tables = []
        for v in MODULE_TABLE_MAP.values():
            tables.extend(v)
    else:
        tables = MODULE_TABLE_MAP.get(module)
        if not tables:
            return R(code=400, success=False, message="未知模块")

    db = SessionLocal()
    try:
        data = {}
        for name, model_cls in tables:
            rows = db.query(model_cls).all()
            data[name] = []
            for r in rows:
                d = {}
                for c in r.__table__.columns:
                    val = getattr(r, c.name)
                    if isinstance(val, datetime):
                        val = val.isoformat()
                    d[c.name] = val
                data[name].append(d)
        data["_meta"] = {"module": module, "version": "2.0", "export_time": datetime.utcnow().isoformat()}
        return R(data=data, message="导出成功")
    finally:
        db.close()


@app.post("/api/data/import/{module}")
def import_data(module: str, body: dict = Body(...)):
    if module == "all":
        tables = []
        for v in MODULE_TABLE_MAP.values():
            tables.extend(v)
    else:
        tables = MODULE_TABLE_MAP.get(module)
        if not tables:
            return R(code=400, success=False, message="未知模块")

    db = SessionLocal()
    try:
        for name, model_cls in tables:
            if name in body:
                db.query(model_cls).delete()
                for item in body[name]:
                    # 过滤有效字段
                    valid = {k: v for k, v in item.items() if k in model_cls.__table__.columns.keys()}
                    db.add(model_cls(**valid))
        db.commit()
        return R(message="导入成功")
    except Exception as e:
        db.rollback()
        return R(code=500, success=False, message=f"导入失败: {str(e)}")
    finally:
        db.close()


# ================================================================
# 健康检查
# ================================================================

@app.get("/api/health")
def health():
    return R(data={
        "status": "running",
        "version": "2.0.0",
        "framework": "FastAPI",
        "database": "SQLite",
        "time": datetime.utcnow().isoformat()
    }, message="Agent Boss Backend is running")


# ================================================================
# 静态文件（前端页面）
# ================================================================

# 挂载前端静态文件
if os.path.exists(os.path.join(ROOT_DIR, "index.html")):
    app.mount("/", StaticFiles(directory=ROOT_DIR, html=True), name="static")


# ================================================================
# 启动入口
# ================================================================

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.main:app", host="0.0.0.0", port=3000, reload=True)