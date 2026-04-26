# app 目录说明

## 1. 项目概述

`app` 是 Bilibili RAG 知识库系统的后端应用目录，基于 FastAPI 对外提供登录、收藏夹管理、知识库同步、语义检索和智能问答 API。

核心功能包括：

- B 站扫码登录：生成登录二维码、轮询扫码状态，并保存用户会话与 Cookie。
- 收藏夹读取与整理：读取用户收藏夹及视频列表，支持默认收藏夹整理预览、批量移动、清理失效内容。
- 知识库构建：同步收藏夹视频，过滤失效视频，缓存视频元信息与正文内容，并写入向量库。
- 内容提取：当前主流程优先获取视频音频并调用 DashScope ASR 转写，ASR 不可用时使用视频标题和简介兜底。
- 智能问答：根据问题类型在直接回答、数据库列表/总结、向量检索 RAG 之间路由，并返回答案与来源视频。

## 2. 技术栈

### 前端

前端不在 `app` 目录内，由仓库根目录的 `frontend/` 提供，使用 Next.js、React、TypeScript、Tailwind CSS，并通过 HTTP 调用本目录提供的 API。

### 后端

- FastAPI：提供 REST API、依赖注入、后台任务和 OpenAPI 文档。
- Uvicorn：本地运行 ASGI 服务。
- httpx：异步访问 B 站接口、字幕和音频资源。
- Pydantic / pydantic-settings：定义 API 数据结构和环境变量配置。
- Loguru：输出控制台日志和 `logs/app.log` 文件日志。

### 数据库与存储

- SQLite + SQLAlchemy Async：存储用户会话、收藏夹、收藏夹视频关系和视频内容缓存。
- ChromaDB：持久化向量库，保存视频内容分块后的向量索引。

### AI 与检索

- LangChain：封装 embedding、向量库、提示模板和检索问答链路。
- DashScope：用于 embedding 和 ASR；配置项兼容 `DASHSCOPE_API_KEY`。
- OpenAI SDK / OpenAI 兼容接口：用于聊天模型调用，也可通过 `OPENAI_BASE_URL` 接入兼容服务。

### 开发工具与系统依赖

- python-dotenv：加载 `.env` 配置。
- qrcode / Pillow：生成 B 站扫码登录二维码图片。
- ffmpeg / ffprobe：在音频直链不可直接转写时，用于本地音频转码和切分。

## 3. 项目架构

`app` 采用典型的 API 路由层、服务层、数据层分层设计：

- `main.py` 创建 FastAPI 应用，初始化日志、目录、数据库，并注册各业务路由。
- `routers/` 负责 HTTP 接口编排、请求校验、鉴权检查、任务状态维护和响应结构。
- `services/` 负责外部能力封装，包括 B 站 API、Wbi 签名、内容获取、ASR 和向量检索。
- `models.py` 同时定义 SQLAlchemy 数据表模型和 Pydantic API 模型。
- `database.py` 提供异步数据库引擎、会话工厂和 FastAPI 依赖。
- `config.py` 从 `.env` 或环境变量读取 LLM、ASR、数据库、ChromaDB 和服务端口配置。

主要数据流如下：

1. 用户调用 `/auth/qrcode` 获取二维码，扫码确认后 `/auth/qrcode/poll/{qrcode_key}` 保存 `UserSession`。
2. 前端携带 `session_id` 调用收藏夹接口，`auth.get_session()` 从内存或 SQLite 中恢复 B 站 Cookie。
3. 知识库同步接口调用 `BilibiliService` 拉取收藏夹视频，过滤无效视频，写入 `FavoriteFolder`、`FavoriteVideo` 和 `VideoCache`。
4. 对新增或需要刷新的视频，`ContentFetcher` 获取音频 URL，调用 `ASRService` 转写；失败时使用基础信息兜底。
5. `RAGService` 将视频内容切分为文本块，写入 ChromaDB，并在删除或更新时同步清理旧向量。
6. 问答接口根据用户问题和收藏夹数据选择回答路径：通用问题直接回答，列表/总结问题读取数据库，具体主题问题走向量检索后组装上下文调用 LLM。

## 4. 目录结构

```text
app/
├── __init__.py                 # Python 包初始化文件
├── main.py                     # FastAPI 应用入口；配置生命周期、日志、CORS 和路由注册
├── config.py                   # 环境变量与运行配置；创建 data、ChromaDB、logs 等目录
├── database.py                 # SQLAlchemy 异步引擎、会话工厂、数据库初始化与依赖注入
├── models.py                   # SQLAlchemy 表模型、Pydantic 请求/响应模型、内容来源枚举
├── routers/
│   ├── __init__.py             # 路由模块导出
│   ├── auth.py                 # B 站扫码登录、登录状态轮询、会话读取和退出登录
│   ├── favorites.py            # 收藏夹列表、视频列表、默认收藏夹整理和失效内容清理
│   ├── knowledge.py            # 收藏夹同步、后台构建任务、入库状态、向量库清理和单视频删除
│   └── chat.py                 # 问答、流式问答、语义搜索和问题路由逻辑
└── services/
    ├── __init__.py             # 服务模块导出
    ├── bilibili.py             # B 站 API 封装；登录、收藏夹、视频信息、音频、字幕、移动和清理
    ├── content_fetcher.py      # 视频正文获取；ASR 优先，基础信息兜底，包含字幕/摘要辅助方法
    ├── asr.py                  # DashScope ASR；支持 URL 转写、本地文件直传、转码和结果下载
    ├── rag.py                  # ChromaDB 向量库、文本分块、检索、问答和向量删除
    └── wbi.py                  # B 站 Wbi 参数签名器
```

未列入 `.venv`、`dist`、`node_modules`、`.git` 等运行时、构建或版本控制目录。

## 5. 核心文件说明

### 项目入口与配置文件

- `main.py`：创建 `FastAPI` 实例，注册 `auth`、`favorites`、`knowledge`、`chat` 四组路由；应用启动时调用 `ensure_directories()` 和 `init_db()`，并提供 `/` 与 `/health` 基础接口。
- `config.py`：集中读取 `DASHSCOPE_API_KEY` / `OPENAI_API_KEY`、`OPENAI_BASE_URL`、`LLM_MODEL`、`EMBEDDING_MODEL`、ASR 配置、数据库地址和 ChromaDB 持久化路径。
- `database.py`：使用 `create_async_engine` 和 `async_sessionmaker` 创建异步数据库访问层，`get_db()` 用于 FastAPI 依赖注入，`get_db_context()` 用于后台任务或内部服务逻辑。

### 数据模型和 API 数据结构

- `models.py`：
  - `UserSession` 保存 B 站登录态、用户信息和会话有效状态。
  - `FavoriteFolder` 保存用户收藏夹的本地记录和同步时间。
  - `FavoriteVideo` 保存收藏夹与 BV 号的关联关系。
  - `VideoCache` 保存视频标题、简介、UP 主、正文内容、内容来源、处理状态和封面等元信息。
  - `QRCodeResponse`、`LoginStatusResponse`、`FavoriteFolderInfo`、`ChatRequest`、`ChatResponse` 等模型用于接口请求和响应。

### 核心业务逻辑实现

- `routers/auth.py`：封装扫码登录完整流程。登录成功后生成本地 `session_id`，把 Cookie 和 B 站用户信息写入 `UserSession`，并用内存字典缓存活跃会话。
- `routers/favorites.py`：读取收藏夹和视频列表；过滤失效视频；提供收藏夹整理预览、批量移动到目标收藏夹、清理失效资源等操作。
- `routers/knowledge.py`：知识库同步的核心编排文件。它会拉取收藏夹视频、更新本地数据库、判断缓存是否需要刷新、调用内容提取与向量化，并在收藏夹移除视频时清理无引用向量。
- `routers/chat.py`：问答路由核心。它通过规则和 LLM 路由在 `direct`、`db_list`、`db_content`、`vector` 之间选择处理方式，支持普通问答、流式问答和独立检索接口。

### 关键服务模块

- `services/bilibili.py`：对 B 站非官方接口进行异步封装，包括二维码登录、用户信息、收藏夹列表、收藏夹内容、视频详情、播放器信息、音频 URL、字幕下载、收藏夹移动和清理失效内容。
- `services/wbi.py`：获取并缓存 B 站 Wbi keys，对需要鉴权的播放器、摘要、音频等请求参数进行签名。
- `services/content_fetcher.py`：负责把视频变成可入库文本。当前主流程跳过 AI 摘要，优先使用 ASR；如果音频 URL 不可被外部 ASR 服务访问，会下载音频到本地再交给 ASR；最终失败时使用标题和简介兜底。
- `services/asr.py`：封装 DashScope `Transcription` 和 `Recognition`。支持远程 URL 转写、本地音频转码为 PCM/WAV、上传临时文件、轮询任务结果并提取文本。
- `services/rag.py`：初始化 embedding、ChromaDB 和聊天模型；将视频内容按中文和常见标点切分为重叠文本块；提供向量写入、相似度检索、统计、清空、按 BV 删除等能力。

