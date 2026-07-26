# Travel Assistant

一个基于 FastAPI、LangGraph 和 LangChain 的旅行助手示例项目，提供航班、酒店、租车、景点和政策问答能力，并带有可直接访问的本地 Web 页面。

## 功能概览

- 用户注册与登录
- 聊天式旅行助手入口
- 航班查询、预订、改签、取消
- 酒店查询、预订、修改、取消
- 租车查询、预订、修改、取消
- 景点/行程推荐与预订
- FAQ / 政策检索
- 联网搜索补充信息
- 对敏感操作进行确认中断

## 技术栈

- FastAPI
- Uvicorn
- LangGraph
- LangChain Core / LangChain OpenAI
- Tavily
- SQLAlchemy + PyMySQL
- Dynaconf

## 项目结构

```text
travel_assistant/
|-- main.py
|-- static/index.html
|-- agent/workflow.py
|-- graph_chat/
|-- tools/
|-- routers/
|-- db/
|-- config/
|-- order_faq.md
```

## 运行前准备

1. 创建并激活虚拟环境
2. 安装依赖
3. 复制 `.env.example` 为 `.env` 并填写模型与搜索相关密钥
4. 准备 MySQL，并根据需要调整 `config/development.yml` 或使用环境变量覆盖数据库配置

## 安装依赖

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## 环境变量

项目使用根目录的 `.env` 文件加载敏感配置，公开仓库中不包含真实密钥。

常用变量：

- `OPENAI_MODEL`
- `OPENAI_API_KEY`
- `OPENAI_BASE_URL`
- `TAVILY_API_KEY`
- `ZHIPU_API_KEY`

数据库配置也可以通过 Dynaconf 环境变量覆盖，例如：

```text
EMP_CONF_DATABASE__HOST
EMP_CONF_DATABASE__PORT
EMP_CONF_DATABASE__NAME
EMP_CONF_DATABASE__USERNAME
EMP_CONF_DATABASE__PASSWORD
```

## 启动项目

FastAPI 入口是 `main.py`：

```powershell
.\.venv\Scripts\python.exe -B main.py
```

启动后默认访问：

```text
http://127.0.0.1:8001/static/index.html
```

## 数据库说明

项目当前依赖 MySQL 作为运行时数据库。仓库内原有的本地 SQLite 大文件不会被提交到 GitHub。

如需把本地 SQLite 数据导入 MySQL，可参考：

```powershell
.\.venv\Scripts\python.exe -m db.init_mysql_full
```

## 接口说明

- `POST /api/register`
- `POST /api/login`
- `POST /api/chat`

## 工作流说明

主流程由 LangGraph 驱动：

- 主助手负责识别用户意图
- 子助手分别处理航班、酒店、租车、景点场景
- 安全工具与敏感工具分流
- 对敏感操作使用中断确认机制

核心入口文件：

- [main.py](/D:/CodePython/travel_assistant/main.py)
- [agent/workflow.py](/D:/CodePython/travel_assistant/agent/workflow.py)
- [graph_chat/assistant.py](/D:/CodePython/travel_assistant/graph_chat/assistant.py)

## 公开仓库说明

为了适合公开托管，这个仓库版本移除了硬编码第三方密钥，并忽略了虚拟环境、日志和本地数据库大文件。
