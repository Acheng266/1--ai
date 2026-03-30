"""
================================================================
数据模型（修正版）
SQLAlchemy ORM 模型 + Pydantic Schema
R() 改为普通dict工厂函数（不再是Pydantic BaseModel）
================================================================
"""

from datetime import datetime
from typing import Optional, List, Dict, Any
from sqlalchemy import Column, String, Text, Integer, Float, Boolean, DateTime, JSON
from pydantic import BaseModel, Field
from backend.database import Base


# ================================================================
# 统一响应（普通dict函数，不是Pydantic）
# ================================================================

def R(code=200, success=True, data=None, message="ok", time=None):
    """统一响应格式工厂函数"""
    return {
        "code": code,
        "success": success,
        "data": data,
        "message": message,
        "time": time or datetime.utcnow().isoformat()
    }


# ================================================================
# SQLAlchemy ORM 模型
# ================================================================

class AgentCategory(Base):
    __tablename__ = "agent_categories"
    id = Column(String(64), primary_key=True)
    name = Column(String(100), nullable=False)
    icon = Column(String(10), default="📁")
    order = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class Agent(Base):
    __tablename__ = "agents"
    id = Column(String(64), primary_key=True)
    name = Column(String(200), nullable=False)
    icon = Column(String(10), default="🤖")
    desc = Column(Text, default="")
    cat = Column(String(64), default="")
    status = Column(String(20), default="stopped")
    model = Column(String(64), default="")
    prompt = Column(Text, default="")
    prompt_history = Column(JSON, default=list)
    kb = Column(JSON, default=list)
    corpus = Column(JSON, default=list)
    train_logs = Column(JSON, default=list)
    answer_logs = Column(JSON, default=list)
    style = Column(JSON, default=lambda: {"formality": 5, "creativity": 5, "professionalism": 5, "detail": 5})
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class AIModel(Base):
    __tablename__ = "models"
    id = Column(String(64), primary_key=True)
    name = Column(String(200), nullable=False)
    icon = Column(String(10), default="🤖")
    type = Column(String(20), default="cloud")
    endpoint = Column(String(500), default="")
    key = Column(String(500), default="")
    model_id = Column(String(200), default="")
    addr = Column(String(200), default="")
    port = Column(String(20), default="")
    status = Column(String(20), default="offline")
    latency = Column(Integer, nullable=True)
    last_test = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class KBCategory(Base):
    __tablename__ = "kb_categories"
    id = Column(String(64), primary_key=True)
    name = Column(String(100), nullable=False)
    icon = Column(String(10), default="📁")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class KBDocument(Base):
    __tablename__ = "kb_documents"
    id = Column(String(64), primary_key=True)
    name = Column(String(300), nullable=False)
    type = Column(String(50), default="text")
    category = Column(String(64), default="")
    size = Column(Integer, default=0)
    content = Column(Text, default="")
    chunks = Column(Integer, default=0)
    status = Column(String(20), default="active")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class WFCategory(Base):
    __tablename__ = "wf_categories"
    id = Column(String(64), primary_key=True)
    name = Column(String(100), nullable=False)
    icon = Column(String(10), default="📁")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class Workflow(Base):
    __tablename__ = "workflows"
    id = Column(String(64), primary_key=True)
    name = Column(String(200), nullable=False)
    description = Column(Text, default="")
    category = Column(String(64), default="")
    status = Column(String(20), default="stopped")
    nodes = Column(JSON, default=list)
    connections = Column(JSON, default=list)
    variables = Column(JSON, default=dict)
    last_run = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class PJCategory(Base):
    __tablename__ = "pj_categories"
    id = Column(String(64), primary_key=True)
    name = Column(String(100), nullable=False)
    icon = Column(String(10), default="📁")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class Project(Base):
    __tablename__ = "projects"
    id = Column(String(64), primary_key=True)
    name = Column(String(200), nullable=False)
    icon = Column(String(10), default="📋")
    category = Column(String(64), default="")
    status = Column(String(20), default="active")
    start_date = Column(String(20), default="")
    end_date = Column(String(20), default="")
    description = Column(Text, default="")
    tasks = Column(JSON, default=list)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class Role(Base):
    __tablename__ = "roles"
    id = Column(String(64), primary_key=True)
    name = Column(String(100), nullable=False)
    icon = Column(String(10), default="🛡️")
    description = Column(Text, default="")
    permissions = Column(JSON, default=dict)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class User(Base):
    __tablename__ = "users"
    id = Column(String(64), primary_key=True)
    name = Column(String(100), nullable=False)
    email = Column(String(200), default="")
    password_hash = Column(String(200), default="")
    roles = Column(JSON, default=list)
    status = Column(String(20), default="active")
    online = Column(String(20), default="offline")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class OperationLog(Base):
    __tablename__ = "operation_logs"
    id = Column(String(64), primary_key=True)
    type = Column(String(30), default="system")
    icon = Column(String(10), default="📋")
    title = Column(String(200), default="")
    detail = Column(Text, default="")
    operator = Column(String(100), default="系统")
    time = Column(String(50), default="")
    created_at = Column(DateTime, default=datetime.utcnow)


class Setting(Base):
    __tablename__ = "settings"
    key = Column(String(100), primary_key=True)
    value = Column(Text, default="")


# ================================================================
# Pydantic Schemas（请求体模型）
# ================================================================

class CategorySchema(BaseModel):
    id: Optional[str] = None
    name: str = ""
    icon: str = "📁"
    order: Optional[int] = 0
    class Config:
        from_attributes = True


class AgentSchema(BaseModel):
    id: Optional[str] = None
    name: str = "新智能体"
    icon: str = "🤖"
    desc: str = ""
    cat: str = ""
    status: str = "stopped"
    model: str = ""
    prompt: str = ""
    prompt_history: list = []
    kb: list = []
    corpus: list = []
    train_logs: list = []
    answer_logs: list = []
    style: dict = {"formality": 5, "creativity": 5, "professionalism": 5, "detail": 5}
    class Config:
        from_attributes = True


class ModelSchema(BaseModel):
    id: Optional[str] = None
    name: str = ""
    icon: str = "🤖"
    type: str = "cloud"
    endpoint: str = ""
    key: str = ""
    model_id: str = ""
    addr: str = ""
    port: str = ""
    status: str = "offline"
    class Config:
        from_attributes = True


class KBDocSchema(BaseModel):
    id: Optional[str] = None
    name: str = ""
    type: str = "text"
    category: str = ""
    size: int = 0
    content: str = ""
    chunks: int = 0
    status: str = "active"
    class Config:
        from_attributes = True


class WorkflowSchema(BaseModel):
    id: Optional[str] = None
    name: str = "新工作流"
    description: str = ""
    category: str = ""
    status: str = "stopped"
    nodes: list = []
    connections: list = []
    variables: dict = {}
    class Config:
        from_attributes = True


class ProjectSchema(BaseModel):
    id: Optional[str] = None
    name: str = ""
    icon: str = "📋"
    category: str = ""
    status: str = "active"
    start_date: str = ""
    end_date: str = ""
    description: str = ""
    tasks: list = []
    class Config:
        from_attributes = True


class RoleSchema(BaseModel):
    id: Optional[str] = None
    name: str = ""
    icon: str = "🛡️"
    description: str = ""
    permissions: dict = {}
    class Config:
        from_attributes = True


class UserSchema(BaseModel):
    id: Optional[str] = None
    name: str = ""
    email: str = ""
    password: Optional[str] = None
    roles: list = []
    status: str = "active"
    online: str = "offline"
    class Config:
        from_attributes = True


class LogSchema(BaseModel):
    type: str = "system"
    icon: str = "📋"
    title: str = ""
    detail: str = ""
    operator: str = "当前用户"
    class Config:
        from_attributes = True
# ================================================================
# AI模型统一适配器

# ================================================================


import httpx
import asyncio
import time
import random
from typing import Optional, Dict, Any


class AIAdapter:
    """AI模型统一调用适配器"""

    def __init__(self):
        self.timeout = 30  # 请求超时秒数

    async def chat(self, model_config: dict, message: str, system_prompt: str = "") -> dict:
        """
        统一对话接口
        :param model_config: 模型配置 {type, endpoint, key, model_id, addr, port}
        :param message: 用户消息
        :param system_prompt: 系统提示词
        :return: {"reply": "...", "usage": {...}}
        """
        model_type = model_config.get("type", "cloud")

        try:
            if model_type == "local":
                return await self._call_local(model_config, message, system_prompt)
            else:
                return await self._call_cloud(model_config, message, system_prompt)
        except Exception as e:
            return {"reply": f"调用失败: {str(e)}", "error": True}

    async def _call_cloud(self, config: dict, message: str, system_prompt: str) -> dict:
        """调用云端API模型（OpenAI兼容格式）"""
        endpoint = config.get("endpoint", "").rstrip("/")
        api_key = config.get("key", "")
        model_id = config.get("model_id", "")

        if not endpoint or not api_key:
            return {"reply": "请配置API地址和密钥", "error": True}

        # 构建OpenAI兼容格式请求
        url = f"{endpoint}/chat/completions"
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}"
        }
        payload = {
            "model": model_id,
            "messages": []
        }

        if system_prompt:
            payload["messages"].append({"role": "system", "content": system_prompt})
        payload["messages"].append({"role": "user", "content": message})

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            resp = await client.post(url, headers=headers, json=payload)
            resp.raise_for_status()
            data = resp.json()

            reply = data.get("choices", [{}])[0].get("message", {}).get("content", "")
            usage = data.get("usage", {})
            return {"reply": reply, "usage": usage, "error": False}

    async def _call_local(self, config: dict, message: str, system_prompt: str) -> dict:
        """调用本地模型（Ollama兼容格式）"""
        addr = config.get("addr", "127.0.0.1")
        port = config.get("port", "11434")

        url = f"http://{addr}:{port}/api/chat"
        payload = {
            "model": config.get("model_id", "llama3"),
            "messages": [],
            "stream": False
        }

        if system_prompt:
            payload["messages"].append({"role": "system", "content": system_prompt})
        payload["messages"].append({"role": "user", "content": message})

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            resp = await client.post(url, json=payload)
            resp.raise_for_status()
            data = resp.json()

            reply = data.get("message", {}).get("content", "")
            return {"reply": reply, "error": False}

    async def test_connection(self, model_config: dict) -> dict:
        """
        测试模型连接
        :return: {"status": "online"|"error", "latency": ms, "message": "..."}
        """
        start = time.time()
        model_type = model_config.get("type", "cloud")

        try:
            if model_type == "local":
                addr = model_config.get("addr", "127.0.0.1")
                port = model_config.get("port", "11434")
                url = f"http://{addr}:{port}/api/tags"
                async with httpx.AsyncClient(timeout=10) as client:
                    resp = await client.get(url)
                    latency = int((time.time() - start) * 1000)
                    if resp.status_code == 200:
                        return {"status": "online", "latency": latency, "message": f"连接成功，延迟 {latency}ms"}
                    else:
                        return {"status": "error", "latency": None, "message": f"HTTP {resp.status_code}"}
            else:
                endpoint = model_config.get("endpoint", "").rstrip("/")
                api_key = model_config.get("key", "")
                if not endpoint:
                    return {"status": "error", "latency": None, "message": "未配置Endpoint"}

                # 尝试请求 models 列表
                url = f"{endpoint}/models"
                headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}
                async with httpx.AsyncClient(timeout=10) as client:
                    resp = await client.get(url, headers=headers)
                    latency = int((time.time() - start) * 1000)
                    if resp.status_code == 200:
                        return {"status": "online", "latency": latency, "message": f"连接成功，延迟 {latency}ms"}
                    elif resp.status_code == 401:
                        return {"status": "error", "latency": latency, "message": "API Key 无效"}
                    else:
                        return {"status": "error", "latency": latency, "message": f"HTTP {resp.status_code}"}

        except httpx.ConnectError:
            return {"status": "error", "latency": None, "message": "连接被拒绝"}
        except httpx.TimeoutException:
            return {"status": "error", "latency": None, "message": "连接超时"}
        except Exception as e:
            return {"status": "error", "latency": None, "message": str(e)}

    def mock_test(self) -> dict:
        """模拟测试（无需真实连接）"""
        latency = random.randint(50, 350)
        success = random.random() > 0.15
        if success:
            return {"status": "online", "latency": latency, "message": f"连接成功，延迟 {latency}ms"}
        else:
            return {"status": "error", "latency": None, "message": "连接超时"}

    def mock_chat(self, message: str, corpus: list = None) -> str:
        """模拟对话回复（无需真实模型）"""
        # 先查语料库
        if corpus:
            for c in corpus:
                if message in c.get("q", "") or c.get("q", "") in message:
                    return c.get("a", "")

        fallbacks = [
            "好的，我来帮您处理这个问题。",
            "收到您的消息，让我分析一下。",
            "这个问题我了解，以下是我的建议...",
            "已收到，正在处理中，请稍候。",
            "感谢您的提问，以下是详细回答..."
        ]
        return random.choice(fallbacks)


# 全局适配器实例
ai_adapter = AIAdapter()