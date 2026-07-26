# 使用 AI 大模型

import os

import httpx
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI
from langchain_tavily import TavilySearch

DEAD_PROXY_VALUES = {"http://127.0.0.1:9", "https://127.0.0.1:9"}
for proxy_key in (
    "HTTP_PROXY",
    "HTTPS_PROXY",
    "ALL_PROXY",
    "http_proxy",
    "https_proxy",
    "all_proxy",
):
    if os.environ.get(proxy_key) in DEAD_PROXY_VALUES:
        os.environ.pop(proxy_key, None)

os.environ.setdefault("LANGCHAIN_OPENAI_TCP_KEEPALIVE", "0")

OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "EMPTY")
OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")

llm = ChatOpenAI(
    temperature=0,
    model=OPENAI_MODEL,
    api_key=OPENAI_API_KEY,
    base_url=OPENAI_BASE_URL,
    http_client=httpx.Client(trust_env=False),
)


@tool
def web_search(query: str) -> str:
    """
    联网搜索工具。当本地数据库查询没有结果时，使用此工具在互联网中搜索真实信息。
    可用于搜索酒店推荐、航班信息、租车服务、旅游景点、天气等各类旅行相关信息。
    """
    if not os.getenv("TAVILY_API_KEY"):
        return "Tavily API Key 未配置，无法执行联网搜索。请在 .env 中设置 TAVILY_API_KEY。"
    search = TavilySearch(max_results=3)
    return search.invoke(query)
