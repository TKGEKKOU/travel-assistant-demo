"""
旅行助手 - Web 服务入口
启动后访问 http://127.0.0.1:8001/static/index.html
"""
import logging

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.staticfiles import StaticFiles
from pydantic import BaseModel

from agent.workflow import graph

# 用户路由
from routers.user import router as user_router
from tools.booking_query import list_all_bookings

logger = logging.getLogger(__name__)


# ============================================================
# 请求/响应模型
# ============================================================
class ChatRequest(BaseModel):
    question: str
    thread_id: str = "default"
    passenger_id: int = 1


class ChatResponse(BaseModel):
    reply: str
    need_confirm: bool = False


def is_local_booking_query(question: str) -> bool:
    """Handle clear personal booking lookups locally when the LLM is unavailable."""
    normalized = question.strip().lower()
    keywords = (
        "查我的航班",
        "我的航班",
        "查航班",
        "我的机票",
        "查机票",
        "我的预订",
        "我的订单",
        "全部预订",
        "所有预订",
    )
    return any(keyword in normalized for keyword in keywords)


def local_chat_reply(question: str) -> str | None:
    """Return a local response for simple chat when the remote LLM is offline."""
    normalized = question.strip().lower()
    greetings = {"你好", "您好", "hi", "hello", "嗨", "在吗", "在嗎"}
    help_keywords = ("帮助", "幫助", "help", "能做什么", "你会什么", "使用说明")

    if normalized in greetings or any(keyword in normalized for keyword in help_keywords):
        return (
            "你好，我是旅行助手：\n"
            "可查看你的机票、酒店、租车和景点预订。\n"
        )

    return None


# ============================================================
# 应用初始化
# ============================================================
app = FastAPI(title="旅行助手")

# 静态文件（前端页面）
app.mount("/static", StaticFiles(directory="static"), name="static")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册用户路由
app.include_router(user_router)


# ============================================================
# 聊天 API（核心接口）
# ============================================================
@app.post("/api/chat", response_model=ChatResponse)
def chat(request: ChatRequest):
    """接收用户问题，驱动 LangGraph 工作流，返回 AI 回复"""
    config = {
        "configurable": {
            "thread_id": request.thread_id,
            "passenger_id": request.passenger_id,
        }
    }

    # 判断是正常提问还是确认操作（输入 y）
    local_reply = local_chat_reply(request.question)
    if local_reply:
        return ChatResponse(reply=local_reply, need_confirm=False)

    if is_local_booking_query(request.question):
        try:
            reply = list_all_bookings.invoke({}, config=config)
        except Exception:
            logger.exception("Local booking query failed")
            reply = "本地预订查询失败，请检查数据库连接后重试。"
        return ChatResponse(reply=reply, need_confirm=False)

    is_confirmation = request.question.strip().lower() == "y"

    # 执行 LangGraph 工作流
    reply = ""
    try:
        if is_confirmation:
            # 确认操作：不传新消息，让图从中断点恢复执行
            for event in graph.stream(None, config, stream_mode="values"):
                messages = event.get("messages", [])
                if messages:
                    last = messages[-1]
                    if hasattr(last, "content") and last.content:
                        reply = last.content
        else:
            input_data = ("user", request.question)
            for event in graph.stream({"messages": [input_data]}, config, stream_mode="values"):
                messages = event.get("messages", [])
                if messages:
                    last = messages[-1]
                    if hasattr(last, "content") and last.content:
                        reply = last.content

        # 检查是否需要用户确认（工作流中断在敏感工具前）
        current_state = graph.get_state(config)
        need_confirm = bool(current_state.next)
    except Exception:
        logger.exception("Chat workflow failed")
        fallback_reply = local_chat_reply("帮助")
        return ChatResponse(
            reply=f"AI 服务暂时不可用，请检查大模型 API 地址、密钥或本机网络代理后重试。\n\n{fallback_reply}",
            need_confirm=False,
        )

    if need_confirm:
        reply = "AI 即将执行以下操作，是否批准？输入 y 确认，或说明您的更改要求。\n"

    return ChatResponse(reply=reply, need_confirm=need_confirm)


# ============================================================
# 启动
# ============================================================
if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8001)
