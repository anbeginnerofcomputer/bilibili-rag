# 多平台内容知识库系统架构设计文档

## 1. 设计目标

系统需要支持以下扩展方向：

1. 多平台支持  
   不只支持 Bilibili，还能扩展抖音、小红书、微博、知乎、公众号等平台。

2. 多内容类型支持  
   支持视频、音频、图片博客、图文笔记、纯文本博客、网页文章等内容。

3. 多问答模型支持  
   支持 DashScope、OpenAI、DeepSeek、Moonshot、智谱、Ollama、本地模型等。

4. 多嵌入模型支持  
   支持 DashScope Embedding、OpenAI Embedding、BGE、Jina、E5、本地 embedding 服务等。

5. 多向量数据库支持  
   默认可使用 ChromaDB，但后续能切换到 Milvus、Qdrant、Weaviate、PGVector、Elasticsearch 等。

核心设计原则：

- 平台接入和内容处理解耦。
- 内容统一标准化后再进入知识库。
- LLM、Embedding、Vector Store 全部通过 Provider 接口抽象。
- 同步、处理、索引、问答分层，避免业务逻辑堆在路由里。
- 数据库保存业务状态，向量库只保存可检索文本块和元数据。
- 所有外部能力都可插拔，新增平台或模型不影响核心流程。

## 2. 总体架构

```text
用户 / 前端
   |
   v
API Gateway / FastAPI
   |
   +-------------------+
   |                   |
平台管理 API        知识库 API
账号授权 API        问答 API
内容同步 API        检索 API
   |                   |
   v                   v
Application Services 应用服务层
   |
   +---------------------------------------------------+
   | Platform Service      平台账号、收藏夹、内容列表    |
   | Ingestion Service     内容同步、增量更新、任务调度  |
   | Content Service       内容标准化、解析、清洗        |
   | Indexing Service      分块、嵌入、写入向量库        |
   | Retrieval Service     检索、重排、过滤              |
   | Chat Service          问答路由、上下文组装、调用 LLM |
   +---------------------------------------------------+
   |
   v
Domain Core 领域核心
   |
   +---------------------------+
   | Platform Connector 接口    |
   | Content Processor 接口     |
   | LLM Provider 接口          |
   | Embedding Provider 接口    |
   | Vector Store Provider 接口 |
   +---------------------------+
   |
   v
Infrastructure 基础设施
   |
   +---------------------------------------------------+
   | SQLite/PostgreSQL        业务数据库                |
   | Chroma/Milvus/Qdrant     向量数据库                |
   | Redis/Celery/RQ          后台任务与队列，可选       |
   | Object Storage           图片、音频、视频缓存，可选 |
   | External APIs            B站、抖音、小红书、LLM等   |
   +---------------------------------------------------+
```

## 3. 核心领域模型

系统不再以“视频”为中心，而是以“内容条目 Content Item”为中心。

### 3.1 Platform 平台

表示内容来源平台。

```text
Platform
- id
- code: bilibili / douyin / xiaohongshu / zhihu / web
- name
- auth_type: cookie / oauth / qrcode / token / none
- enabled
- config_json
```

### 3.2 Account 平台账号

表示用户绑定的某个平台账号。

```text
PlatformAccount
- id
- user_id
- platform_code
- display_name
- external_user_id
- avatar_url
- credential_json
- credential_status
- created_at
- updated_at
```

说明：

- Bilibili 存 `SESSDATA`、`bili_jct` 等。
- 抖音、小红书可能存 Cookie、Token 或人工导入凭证。
- 后续可做凭证加密，不建议明文保存。

### 3.3 Collection 内容集合

统一表示收藏夹、合集、专辑、笔记夹、主页列表等。

```text
Collection
- id
- account_id
- platform_code
- external_id
- title
- description
- collection_type: favorite / playlist / album / profile / manual
- item_count
- last_sync_at
- sync_status
```

例子：

- Bilibili 收藏夹。
- 抖音收藏列表。
- 小红书收藏夹或用户主页笔记。
- 手动导入的网页文章集合。

### 3.4 Content Item 内容条目

统一表示平台上的一条内容。

```text
ContentItem
- id
- platform_code
- account_id
- collection_id
- external_id
- url
- title
- description
- author_name
- author_id
- cover_url
- content_type: video / audio / image_note / text_note / article / mixed
- publish_time
- raw_metadata_json
- sync_status
- process_status
- created_at
- updated_at
```

### 3.5 Content Asset 媒体资源

一条内容可能有多个资源，比如视频、音频、多张图片、正文 HTML。

```text
ContentAsset
- id
- item_id
- asset_type: video / audio / image / text / html / subtitle
- url
- local_path
- mime_type
- metadata_json
- created_at
```

### 3.6 Content Document 可入库文本

表示经过抽取、OCR、ASR、清洗之后的标准文本。

```text
ContentDocument
- id
- item_id
- source_type: asr / ocr / subtitle / description / html / markdown / manual
- title
- text
- language
- quality_score
- metadata_json
- created_at
```

### 3.7 Document Chunk 文本分块

```text
DocumentChunk
- id
- document_id
- item_id
- chunk_index
- text
- token_count
- metadata_json
- embedding_status
```

### 3.8 Embedding Index 嵌入索引记录

业务库记录向量写入状态，向量本身存向量库。

```text
EmbeddingIndex
- id
- chunk_id
- vector_store_code
- embedding_provider_code
- embedding_model
- vector_id
- status
- created_at
```

## 4. 平台扩展设计

### 4.1 PlatformConnector 接口

每个平台实现一个 Connector。

```python
class PlatformConnector:
    platform_code: str

    async def auth_start(self, payload: dict) -> dict:
        """发起登录，例如二维码、OAuth URL、Cookie 校验"""

    async def auth_poll(self, auth_key: str) -> dict:
        """轮询登录状态，可选"""

    async def validate_credential(self, credential: dict) -> dict:
        """校验账号凭证并返回用户信息"""

    async def list_collections(self, account: PlatformAccount) -> list[CollectionDTO]:
        """获取收藏夹、合集、笔记夹等集合"""

    async def list_items(
        self,
        account: PlatformAccount,
        collection: Collection,
        cursor: str | None = None,
    ) -> PageResult[ContentItemDTO]:
        """分页获取集合内内容"""

    async def fetch_item_detail(
        self,
        account: PlatformAccount,
        item: ContentItem,
    ) -> ContentDetailDTO:
        """获取内容详情，包括正文、图片、音频、视频、字幕等资源"""
```

### 4.2 平台实现示例

```text
connectors/
├── base.py
├── registry.py
├── bilibili/
│   ├── connector.py
│   ├── auth.py
│   ├── client.py
│   └── parser.py
├── douyin/
│   ├── connector.py
│   ├── client.py
│   └── parser.py
└── xiaohongshu/
    ├── connector.py
    ├── client.py
    └── parser.py
```

当前项目中的 `BilibiliService` 应拆成：

- `BilibiliClient`：只负责请求 B 站 API。
- `BilibiliConnector`：实现统一平台接口。
- `BilibiliParser`：把 B 站返回结构转换成统一 DTO。

这样新增抖音、小红书时，只需要新增 Connector，不需要改知识库、问答和向量逻辑。

## 5. 多内容类型处理设计

内容处理分两步：

1. 平台 Connector 负责“拿到原始内容”。
2. Content Processor 负责“把不同内容转成统一文本”。

### 5.1 ContentProcessor 接口

```python
class ContentProcessor:
    supported_types: list[str]

    async def process(
        self,
        item: ContentItem,
        assets: list[ContentAsset],
    ) -> list[ContentDocument]:
        """从内容和资源中提取可入库文本"""
```

### 5.2 处理器类型

```text
processors/
├── video_processor.py       # 视频：字幕优先、ASR 兜底、简介兜底
├── audio_processor.py       # 音频：ASR
├── image_note_processor.py  # 图片笔记：OCR + 图片描述 + 原文
├── text_note_processor.py   # 文本笔记：正文清洗
├── article_processor.py     # 网页文章：HTML 抽取、正文清洗
└── mixed_processor.py       # 图文混合内容
```

### 5.3 不同内容的处理策略

视频内容：

```text
视频详情
 -> 字幕抽取
 -> 无字幕则下载音频
 -> ASR 转写
 -> 标题/简介兜底
 -> 生成 ContentDocument
```

图片博客内容：

```text
图文详情
 -> 提取正文文字
 -> 下载或读取图片
 -> OCR 提取图中文字
 -> 可选：图片理解模型生成图片描述
 -> 合并为结构化文本
 -> 生成 ContentDocument
```

文本博客内容：

```text
文章详情
 -> HTML/Markdown/纯文本解析
 -> 去除导航、广告、重复内容
 -> 保留标题、正文、标签、作者、发布时间
 -> 生成 ContentDocument
```

混合内容：

```text
正文 + 图片 + 视频 + 评论/标签
 -> 分别处理资产
 -> 按内容结构合并
 -> 标记来源段落
 -> 生成一个或多个 ContentDocument
```

## 6. LLM 多模型设计

### 6.1 LLMProvider 接口

```python
class LLMProvider:
    provider_code: str

    async def chat(
        self,
        messages: list[dict],
        model: str,
        temperature: float = 0.5,
        stream: bool = False,
        **kwargs,
    ) -> ChatResult:
        """普通或流式对话"""

    async def route(
        self,
        question: str,
        candidates: list[str],
    ) -> str:
        """可选：用于问题路由"""
```

### 6.2 支持的 Provider

```text
llm/
├── base.py
├── registry.py
├── openai_provider.py
├── dashscope_provider.py
├── deepseek_provider.py
├── zhipu_provider.py
├── moonshot_provider.py
└── ollama_provider.py
```

配置示例：

```yaml
llm:
  default_provider: deepseek
  default_model: deepseek-chat
  providers:
    deepseek:
      api_key: ${DEEPSEEK_API_KEY}
      base_url: https://api.deepseek.com
    openai:
      api_key: ${OPENAI_API_KEY}
      base_url: https://api.openai.com/v1
    ollama:
      base_url: http://localhost:11434
```

Chat Service 不直接依赖 DashScope 或 OpenAI SDK，只依赖 `LLMProvider`。

## 7. Embedding 多模型设计

### 7.1 EmbeddingProvider 接口

```python
class EmbeddingProvider:
    provider_code: str

    async def embed_texts(
        self,
        texts: list[str],
        model: str,
        **kwargs,
    ) -> list[list[float]]:
        ...

    async def embed_query(
        self,
        query: str,
        model: str,
        **kwargs,
    ) -> list[float]:
        ...
```

### 7.2 支持方式

```text
embeddings/
├── base.py
├── registry.py
├── openai_embedding.py
├── dashscope_embedding.py
├── bge_local_embedding.py
├── jina_embedding.py
└── ollama_embedding.py
```

注意事项：

- 不同 embedding 模型维度不同。
- 同一个向量集合不能混用不同维度的 embedding。
- `embedding_provider + embedding_model + vector_store` 应组成一个明确的索引配置。

建议新增 `KnowledgeIndex`：

```text
KnowledgeIndex
- id
- name
- embedding_provider
- embedding_model
- vector_store_provider
- vector_store_collection
- dimension
- chunk_strategy
- created_at
```

## 8. 向量数据库扩展设计

### 8.1 VectorStoreProvider 接口

```python
class VectorStoreProvider:
    provider_code: str

    async def create_collection(self, name: str, dimension: int, metadata: dict):
        pass

    async def upsert(
        self,
        collection: str,
        vectors: list[VectorRecord],
    ):
        pass

    async def search(
        self,
        collection: str,
        query_vector: list[float],
        top_k: int,
        filters: dict | None = None,
    ) -> list[SearchResult]:
        pass

    async def delete_by_item(self, collection: str, item_id: str):
        pass

    async def delete_by_filter(self, collection: str, filters: dict):
        pass
```

### 8.2 支持的向量库

```text
vectorstores/
├── base.py
├── registry.py
├── chroma_store.py
├── qdrant_store.py
├── milvus_store.py
├── pgvector_store.py
└── elasticsearch_store.py
```

向量库中建议保存的 metadata：

```text
- item_id
- document_id
- chunk_id
- platform_code
- content_type
- collection_id
- title
- author_name
- url
- publish_time
```

业务数据库是事实来源，向量库是检索索引。切换向量库时，可以根据 `DocumentChunk` 和 `EmbeddingProvider` 重建索引。

## 9. 核心业务流程

### 9.1 平台账号绑定流程

```text
前端选择平台
 -> POST /platforms/{platform}/auth/start
 -> 返回二维码 / 授权链接 / Cookie 提交方式
 -> POST /platforms/{platform}/auth/poll 或 validate
 -> 保存 PlatformAccount
```

### 9.2 内容同步流程

```text
用户选择平台账号和集合
 -> 创建 SyncJob
 -> Connector 拉取集合内容
 -> upsert ContentItem
 -> fetch_item_detail 获取详情与资源
 -> 保存 ContentAsset
 -> 标记待处理
```

### 9.3 内容处理流程

```text
待处理 ContentItem
 -> 根据 content_type 选择 Processor
 -> ASR / OCR / HTML 清洗 / 文本清洗
 -> 生成 ContentDocument
 -> 标记待索引
```

### 9.4 索引构建流程

```text
ContentDocument
 -> Chunker 分块
 -> EmbeddingProvider 生成向量
 -> VectorStoreProvider 写入向量库
 -> 保存 EmbeddingIndex
```

### 9.5 问答流程

```text
用户提问
 -> 判断查询范围：全部 / 某平台 / 某集合 / 某内容类型
 -> Query Router 判断问题类型
 -> 需要检索：EmbeddingProvider 生成 query embedding
 -> VectorStoreProvider 搜索
 -> 可选 Reranker 重排
 -> 组装上下文
 -> LLMProvider 生成答案
 -> 返回答案 + 来源列表
```

## 10. 推荐目录结构

```text
app/
├── main.py
├── config/
│   ├── settings.py
│   └── providers.py
├── api/
│   ├── routes_platforms.py
│   ├── routes_accounts.py
│   ├── routes_collections.py
│   ├── routes_items.py
│   ├── routes_ingestion.py
│   ├── routes_chat.py
│   └── routes_admin.py
├── domain/
│   ├── models.py
│   ├── enums.py
│   └── dto.py
├── db/
│   ├── session.py
│   ├── models.py
│   └── repositories/
├── services/
│   ├── platform_service.py
│   ├── ingestion_service.py
│   ├── content_service.py
│   ├── indexing_service.py
│   ├── retrieval_service.py
│   └── chat_service.py
├── connectors/
│   ├── base.py
│   ├── registry.py
│   ├── bilibili/
│   ├── douyin/
│   └── xiaohongshu/
├── processors/
│   ├── base.py
│   ├── video_processor.py
│   ├── image_note_processor.py
│   ├── text_note_processor.py
│   └── article_processor.py
├── llm/
│   ├── base.py
│   ├── registry.py
│   └── providers/
├── embeddings/
│   ├── base.py
│   ├── registry.py
│   └── providers/
├── vectorstores/
│   ├── base.py
│   ├── registry.py
│   └── providers/
├── chunking/
│   ├── splitter.py
│   └── strategies.py
└── workers/
    ├── sync_worker.py
    ├── process_worker.py
    └── index_worker.py
```

## 11. API 设计草案

### 平台能力

```text
GET    /platforms
POST   /platforms/{platform_code}/auth/start
POST   /platforms/{platform_code}/auth/poll
POST   /platforms/{platform_code}/auth/validate
```

### 账号与集合

```text
GET    /accounts
DELETE /accounts/{account_id}

GET    /accounts/{account_id}/collections
POST   /collections/{collection_id}/sync
GET    /collections/{collection_id}/items
```

### 内容与知识库

```text
GET    /items
GET    /items/{item_id}
POST   /items/{item_id}/process
POST   /items/{item_id}/reindex

POST   /knowledge/indexes
GET    /knowledge/indexes
POST   /knowledge/indexes/{index_id}/rebuild
```

### 问答与检索

```text
POST   /chat/ask
POST   /chat/ask/stream
POST   /search
```

请求示例：

```json
{
  "question": "我收藏里关于 AI Agent 的内容有哪些？",
  "scope": {
    "platforms": ["bilibili", "xiaohongshu"],
    "content_types": ["video", "text_note"],
    "collection_ids": [1, 2]
  },
  "llm": {
    "provider": "deepseek",
    "model": "deepseek-chat"
  },
  "index_id": 1
}
```

## 12. 配置设计

```yaml
app:
  host: 0.0.0.0
  port: 8000
  debug: true

database:
  url: sqlite+aiosqlite:///./data/app.db

platforms:
  enabled:
    - bilibili
    - douyin
    - xiaohongshu

llm:
  default_provider: dashscope
  default_model: qwen-plus

embedding:
  default_provider: dashscope
  default_model: text-embedding-v3

vector_store:
  default_provider: chroma
  chroma:
    persist_directory: ./data/chroma_db
  qdrant:
    url: http://localhost:6333

processing:
  enable_asr: true
  enable_ocr: true
  enable_image_caption: false
  chunk_size: 1000
  chunk_overlap: 200
```

## 13. 当前项目迁移方案

建议分阶段演进，避免一次性大重写。

### 第一阶段：抽象核心接口

目标：先让现有 Bilibili 能跑在新架构上。

改造内容：

- 把 `BilibiliService` 拆成 `BilibiliClient` 和 `BilibiliConnector`。
- 新增统一模型：`PlatformAccount`、`Collection`、`ContentItem`、`ContentDocument`。
- 把 `VideoCache` 迁移为更通用的 `ContentItem + ContentDocument`。
- 把 `RAGService` 拆成：
  - `EmbeddingProvider`
  - `VectorStoreProvider`
  - `IndexingService`
  - `RetrievalService`

### 第二阶段：支持多内容类型

目标：不再只处理视频。

新增：

- `ContentProcessor` 接口。
- `VideoProcessor` 迁移现有 ASR 逻辑。
- `TextNoteProcessor` 支持纯文本和文章。
- `ImageNoteProcessor` 预留 OCR 和图片理解能力。

### 第三阶段：支持多模型

目标：问答模型和 embedding 模型可配置切换。

新增：

- `LLMProvider` registry。
- `EmbeddingProvider` registry。
- `KnowledgeIndex` 索引配置表。
- 前端或配置文件允许选择默认模型。

### 第四阶段：支持多向量库

目标：ChromaDB 只是默认实现。

新增：

- `VectorStoreProvider` registry。
- `ChromaVectorStore` 适配当前逻辑。
- 后续添加 Qdrant、Milvus、PGVector。
- 支持按索引重建向量库。

### 第五阶段：新增平台

优先顺序建议：

1. Bilibili：迁移现有能力，作为标准 Connector 样板。
2. 小红书：验证图文、图片 OCR、文本笔记能力。
3. 抖音：验证短视频、图文、音频提取能力。
4. Web/手动导入：降低平台 API 不稳定带来的风险。

## 14. 关键设计取舍

### 为什么不要让平台 Connector 直接写向量库？

因为平台只负责“拿内容”，不应该知道 embedding、分块、向量库细节。否则每接一个平台都要重复索引逻辑。

### 为什么需要 ContentDocument？

因为视频、图文、文章最终都要变成“可检索文本”。`ContentDocument` 是统一入口，后续 RAG 只关心文档，不关心原始平台。

### 为什么业务数据库和向量库都需要？

向量库适合检索，不适合做完整业务状态管理。账号、集合、同步状态、处理状态、来源关系都应该存在业务数据库。

### 为什么 embedding index 要记录模型？

因为不同 embedding 模型维度和语义空间不同。换模型后必须重建索引，不能混用。

## 15. 最小可行版本建议

第一版不要同时做完所有平台，可以先完成架构骨架：

- 平台抽象：只接 Bilibili。
- 内容抽象：支持 video、text_note 两种。
- LLM 抽象：支持 DashScope、OpenAI-compatible。
- Embedding 抽象：支持 DashScope、OpenAI-compatible。
- VectorStore 抽象：支持 ChromaDB。
- 数据模型从 video-centric 改成 content-centric。

这样既能保持当前功能可用，又能为小红书、抖音和其他模型预留干净扩展点。

