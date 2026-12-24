# live-commerce-agent

> **传智杯参赛项目** · 直播电商 AI Agent —— 主播运营台 + 观众 H5 直播间
>
> 一套服务、一个端口、一条 WebSocket，同时支撑**桌面端主播运营台**与**移动优先观众直播间**，
> 由 AI Agent 负责话术生成、弹幕问答、场控提示与直播复盘。

---

## 复现性声明（比赛 2.2）

本项目按「**源码可获取、环境可搭建、依赖可安装、数据可重建、结果可验证**」五条标准交付。
评审按下文 ④ 的步骤操作，可在一台普通笔记本上完成**主播运营台 + 观众 H5 直播间**的双端联调。

| 声明项 | 声明内容 | 现场核验方式 |
| --- | --- | --- |
| 源码 | 公开仓库 <https://github.com/zbc-bbc/live-commerce-agent>，默认分支 `main` | `git remote -v`、`git log --oneline -5` |
| 运行环境 | Python **3.12–3.14**；Windows / macOS / Linux；无需 Docker、GPU、数据库服务端 | `python --version` |
| 依赖来源 | 全部为 PyPI 公开包，唯一清单 `requirements.txt`；无私有源、无内部镜像、无本地编译依赖 | `pip install -r requirements.txt` |
| 外部服务 | **核心直播链路零外部依赖**；AI 文字能力可选。启动校验要求：任一模型凭证 **或** `USE_FAKE_MODEL=true` | 见 ④.5 环境变量模板 |
| 初始化 | 首次启动自动建 `auth.db` / `viewers.db`、数据目录、12 件种子商品与模拟氛围数据，**无需手工导入 SQL** | 启动日志 + `src/data/live_commerce/data/` |
| 数据可重建 | 账号库在项目根目录，业务数据在 `src/data/live_commerce/`；删掉后重启即恢复初始态 | 见 ④.9 重置与二次复现 |
| 双端入口 | 主播 `/live-commerce/`，观众 `/viewer`，共用同一端口与 `/ws/live-commerce` | 浏览器双窗口 |
| 实测环境 | Windows 11 + Python 3.14.3 + Chrome / Edge；源码兼容 `>=3.12,<3.15` | — |

> **10 分钟的含义**：网络良好时，安装依赖 3–6 分钟、配置 1 分钟、启动 1 分钟、双端验证 2 分钟。
> 若网络较慢，可先单独执行安装步骤，再进入验证。
>
> 复现过程中若端口被占用、依赖安装缓慢等，见 ④.10 常见问题。

---

## ① 项目简介

`live-commerce-agent` 面向中小商家「一人开播」场景：主播在运营台完成选品、开播、话术、场控、答疑、复盘，
观众在手机浏览器打开直播间即可看播、发弹幕、下单、评价、私信。两端共用一套服务与一条长连接，
AI Agent 在后台承担话术生成、弹幕意图识别与自动回复、高频问题聚类、直播复盘报告。

### 双端架构

| 端 | 访问地址 | 形态 | 身份 | Token 有效期 |
| --- | --- | --- | --- | --- |
| 主播运营台 | `http://<HOST>:<PORT>/live-commerce/` | 桌面端 Web，左侧导航 | 主播账号（`auth.db`） | 7 天 |
| 观众直播间 | `http://<HOST>:<PORT>/viewer` | 移动优先 H5 单页，底部浮层操作 | 观众账号（`viewers.db`）或游客 | 24 小时 |
| 登录页 | `http://<HOST>:<PORT>/login` | 登录 / 注册 | 主播账号 | — |
| Vue 3 外壳（Phase 1） | `http://<HOST>:<PORT>/app/#/login` | Vue Router + Pinia，主播/观众页通过同源 iframe 桥接 | 主播账号 | — |
| 实时通道 | `ws://<HOST>:<PORT>/ws/live-commerce` | WebSocket 长连接 | 按握手凭据判定 | 随 Token |

### 主播运营台（10 个功能页面）

| 页面 | 能力 |
| --- | --- |
| 🎮 直播控制台 | 开播 / 下播、当前讲解商品切换、摄像头画面实时转发观众端、实时数据面板、场控智能提示 |
| 📦 商品管理 | 商品增删改、上下架、AI 生成商品图、库存与售价维护 |
| 🧾 订单管理 | 真实订单管理、发货、退款审核、导出、AI 催付 |
| 💬 弹幕与AI问答 | 弹幕流、意图识别、AI 回复、话术生成与一键发送 |
| 📊 商品数据分析 | 销量 / GMV / 转化可视化（ECharts） |
| 👥 观众列表 | 在线观众、会话明细、观众侧操作 |
| ✉️ 私信收件箱 | 观众私信收发、未读角标、快捷回复 |
| ⭐ 用户评价管理 | 真实观众评价的查看与处理 |
| 📋 直播复盘报告 | 自动生成并归档复盘报告 |
| ⚙️ 直播系统设置 | 大模型接入端口、敏感词、预设话术、导出等 |

### 观众端 H5 直播间

移动优先单页：商品卡 / 购物车、公屏弹幕、点赞互动、下单与支付、充值、订单查询、收货确认、评价、私信主播。
未登录为**游客态**，仅可看播与浏览公开商品；下单、评价、私信等操作需观众 JWT（服务端二次校验绑定身份）。

### 权限与数据隔离

- **角色由凭据决定，不由客户端自报**：握手时校验 JWT 的 `scope`，`host` → 主播，`viewer` → 观众，
  无 token 且未自称主播 → 游客；带了无效 / 过期 token 或自称 `host` 却无凭据，握手阶段直接拒绝（HTTP 403）。
- **消息白名单**：观众连接只允许调用 `_VIEWER_ALLOWED` 中列出的消息类型，未列出的类型一律要求主播角色。
- **按角色裁剪下发的数据**：主播 `init_state` 含 17 个键（统计、设置、私信会话、告警、真实弹幕、演示账号表等），
  观众只拿 7 个公开键（`role` / `liveStatus` / `currentProduct` / `products` / `hostProfile` / `allDanmaku` / `pinnedDanmaku`）；
  观众侧商品列表**只含已上架商品**，运营指标（AI 回复量、意图分、私信量）不下发。
- **推送事件同样按角色裁剪**：`status_update` 剥掉 `totalAIReplies` / `totalPrivateMessages` / `totalDanmaku`；
  `live_started` 内嵌状态同样裁剪；`live_ended`（含复盘报告）只给观众 `endTime` / `duration`；
  `stage_changed` 只给阶段名，不下发阶段策略话术。
- **观众操作身份服务端绑定**：`send_danmaku` / `place_order` / `recharge` 等不采信客户端自报 `userId`，
  统一由服务端从握手身份取值，避免越权读取他人余额、订单。

### 第一轮交付（已验收）

目录骨架、`.env.example` 环境变量模板、基础 WebSocket 服务入口（`/ws/live-commerce`）、
非法消息返回 `error`、`/health` 健康检查。后续轮次在此骨架上按模块递进，详见第 ⑤ 节。

> 说明：早期骨架实现了应用层 `ping` / `pong`；当前版本已改为由 uvicorn 承担协议级心跳
> （`ws_ping_interval=20s` / `ws_ping_timeout=20s`），应用层未知消息（含 `ping`）统一返回 `error`。

---

## ② 技术栈

| 层次 | 选型 | 说明 |
| --- | --- | --- |
| 语言 / 运行时 | Python 3.12 – 3.14 | `pyproject.toml` 约束 `>=3.12,<3.15` |
| Web 框架 | FastAPI + Uvicorn | HTTP 路由、OpenAPI 文档、ASGI 生命周期 |
| 实时通信 | WebSocket（Starlette） | 单一端点 `/ws/live-commerce`，消息信封 `{type, data, timestamp}` |
| 鉴权 | 自实现 JWT（HMAC-SHA256） | 双角色 `scope=host/viewer`，PBKDF2-HMAC-SHA256 口令散列，仅用标准库 + `sqlite3` / `aiosqlite` |
| AI 编排 | LangGraph / LangChain | `src/agents/live_commerce_agent/` 业务智能体，OpenAI-compatible 接入 |
| 前端 | Vue 3 + Vite + Vue Router + Pinia；旧页面为原生 HTML / CSS / JavaScript | Phase 1 新增 `/app/` 外壳与工程化构建；运营台、观众端旧页面保留并由 iframe 桥接 |
| 可视化 | ECharts（本地离线副本） | `src/live_commerce/echarts.min.js`，断网可用 |
| 持久化 | JSON 文件 + SQLite | 运行时业务数据为 JSON；账号与 Token 为 SQLite（WAL） |
| 工程 | Git 细粒度分模块提交 | 每次 commit 对应一轮 AI 交互，见第 ⑤ 节 |

---

## ③ 目录结构

```text
live-commerce-agent/
├── src/
│   ├── run_service.py                 # 项目统一启动入口（uvicorn / 端口 / 热重载 / WS 心跳）
│   ├── service/
│   │   ├── service.py                 # FastAPI 应用、路由注册、静态挂载、/health
│   │   ├── live_commerce_ws.py        # WebSocket 核心处理（握手鉴权、消息路由、广播）
│   │   ├── auth.py                    # 主播账号与 JWT（7 天，scope=host）
│   │   ├── viewer_auth.py             # 观众账号与 JWT（24 小时，scope=viewer）
│   │   ├── auth_routes.py             # /auth/* 注册、登录、当前用户
│   │   ├── auth_middleware.py         # 全局 JWT 中间件（按路径校验角色）
│   │   ├── admin_routes.py            # /admin/* 用户管理（仅主播）
│   │   ├── product_routes.py          # /api/products 商品管理
│   │   ├── upload_routes.py           # /api/avatar/upload 头像上传
│   │   ├── product_image_routes.py    # /api/product/{id}/generate-image 商品图生成
│   │   ├── ai_live.py                 # AI 话术 / 回复 / 摘要业务
│   │   ├── ai_endpoints.py            # 大模型接入端口管理
│   │   └── image_gen.py               # 图片生成 provider（默认 pollinations）
│   ├── live_commerce/                 # 主播运营台前端
│   │   ├── index.html                 # 10 个功能页面 + 左侧导航
│   │   ├── login.html                 # 登录 / 注册（/login）
│   │   └── echarts.min.js             # 离线图表库
│   ├── viewer/
│   │   └── index.html                 # 观众端移动优先 H5 直播间（/viewer）
│   ├── agents/
│   │   └── live_commerce_agent/       # AI Agent 业务包
│   │       ├── live_commerce_agent.py # LangGraph 图与提示词
│   │       └── tools.py               # 商品检索、话术、统计等工具函数
│   ├── data/live_commerce/            # 业务数据层
│   │   ├── data_manager.py            # 统一数据管理（商品/弹幕/订单/会话/统计）
│   │   ├── danmaku.py                 # 弹幕数据模型与聚合
│   │   ├── products.py                # 商品数据访问
│   │   ├── llm_endpoint_store.py      # 大模型接入端口持久化
│   │   ├── products_data.json         # 商品种子数据
│   │   ├── data/                      # 运行时 JSON（首次启动自动生成）
│   │   │   ├── reports/               # 复盘报告输出
│   │   │   └── uploads/               # 商品图 / 头像上传目录（对外 /uploads）
│   │   └── archives/                  # 直播场次归档
│   ├── schema/                        # 数据模型与校验（Pydantic）
│   ├── core/                          # 配置与模型注册（settings、models）
│   ├── client/                        # 通用 HTTP 客户端
│   ├── memory/                        # 会话记忆（checkpointer / store）
│   ├── voice/                         # 语音输入输出（可选）
│   └── streamlit_app.py               # 通用 Agent 调试台（可选，不参与直播业务）
├── frontend/                          # Vue 3 + Vite 工程（Phase 1）
│   ├── src/                           # 路由、Pinia、登录页、iframe 外壳
│   ├── app-dist/                      # 生产构建产物（FastAPI 挂载到 /app）
│   └── vite.config.js                 # base=/app/、开发代理
├── docs/                              # 技术文档与业务流程图
├── .env.example                       # 环境变量模板
├── requirements.txt                   # 依赖清单
├── pyproject.toml / uv.lock           # 项目元数据与锁定依赖（uv 可选）
├── LICENSE
└── README.md
```

> 运行时数据（`data/*.json`、`reports/`、`uploads/`、`archives/`、`*.db`）已在 `.gitignore` 中排除，
> 仅保留目录骨架，首次启动会自动重建。

---

## ④ 10 分钟极速复现

> **目标**：从零启动一套服务，同时打开**主播运营台**与**观众 H5 直播间**，
> 完成「开播 → 挂商品 → 发弹幕 → 下单」的双端实时联调。
>
> **计时基准**：Windows 11 + Python 3.14.3 + 100 Mbps 网络。
> 依赖下载受网络影响较大；若网络较慢，可先单独完成第 3 步安装，再开始计时。

### 0. 时间预算与成功标志

| 步骤 | 操作 | 预计耗时 | 成功标志 |
| --- | --- | --- | --- |
| 1 | 环境自检 | < 1 分钟 | `python --version` 为 3.12–3.14 |
| 2 | 获取代码 | < 1 分钟 | `git log` 能看到提交 |
| 3 | 安装依赖 | 3–6 分钟 | pip 输出 `Successfully installed` |
| 4 | 配置 `.env` | 1 分钟 | 至少一个模型凭证，或 `USE_FAKE_MODEL=true` |
| 5 | 启动服务 | < 1 分钟 | `Application startup complete.` |
| 6 | 双端验证 | 2 分钟 | 两端实时收到弹幕 / 状态变化 |

### 1. 环境准备

**复现矩阵**

| 项 | 最低要求 | 推荐 | 说明 |
| --- | --- | --- | --- |
| 操作系统 | Windows 10 / macOS 12 / Ubuntu 22.04 | Windows 11 / macOS 14 | 源码跨平台，无平台专属依赖 |
| Python | **3.12 – 3.14** | 3.14.x | `pyproject.toml` 约束 `>=3.12,<3.15` |
| Git | 2.30+ | 最新版 | 克隆仓库 |
| 浏览器（主播端） | Chrome / Edge 120+ | 最新版 | 桌面端运营台 |
| 浏览器（观众端） | Chrome / Safari / 移动端浏览器 | 手机尺寸窗口 | 移动优先 H5 |
| Node.js | **不需要** | — | `frontend/app-dist/` 已随仓库提交；仅改 Vue 源码时才需要 |
| Docker | **不需要** | — | 直接以 Python 进程运行 |
| 数据库服务端 | **不需要** | — | 账号用 SQLite，业务数据用 JSON |
| GPU | **不需要** | — | AI 调用走云端 API 或内置规则 |
| 端口 | 8080 可用 | 8080 | 可用 `.env` 的 `PORT` 修改 |
| 磁盘 | 3 GB 可用 | 5 GB | 依赖体积较大：本机 `.venv` 实测约 1.2 GB，另需运行时数据与报告空间 |
| 内存 | 4 GB | 8 GB | 单进程服务 |

**自检命令**

```bash
python --version     # 期望 Python 3.12.x / 3.13.x / 3.14.x
git --version
```

Windows 若同时装了多个 Python，先用 `py -0p` 查看版本，再用明确版本号建虚拟环境：

```powershell
py -0p
py -3.12 -m venv .venv
```

**端口检查与释放**

```bash
# Windows
netstat -ano | findstr :8080

# macOS / Linux
lsof -i :8080
```

端口被占用时，改 `.env` 的 `PORT`（如 `8090`），后续所有 URL 与演示数据脚本的
`--base-url` 同步修改即可。

### 2. 获取代码

```bash
git clone https://github.com/zbc-bbc/live-commerce-agent.git
cd live-commerce-agent
git log --oneline -3
```

> 仓库已包含运行所需的前端产物（`src/live_commerce/`、`src/viewer/`、`frontend/app-dist/`），
> 克隆后无需 `npm install` 即可打开两端页面。

### 3. 创建虚拟环境并安装依赖

**Windows（PowerShell / CMD）**

```powershell
python -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

**macOS / Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

> 后续所有命令都应在**已激活虚拟环境**、且**当前目录为项目根目录**的前提下执行。
> Windows 若 `python` 指向应用商店占位程序，请改用 `py -3.12`。

**可选：使用 uv 加速**

```bash
uv venv .venv
# 激活方式同上，然后：
uv pip install -r requirements.txt
```

**可选：网络受限时使用公开镜像**

```bash
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
```

> 镜像只影响下载速度，不改变依赖来源；`requirements.txt` 中没有任何私有包或本地路径。

### 4. 依赖清单

唯一权威清单是根目录 [`requirements.txt`](requirements.txt)，`uv.lock` 提供可选的锁定版本。
直播电商双端实际运行所需依赖按用途分组如下：

| 分组 | 包与版本约束 | 用途 |
| --- | --- | --- |
| Web 服务 | `fastapi ~=0.138.2`、`uvicorn[standard] ~=0.49.0`、`python-multipart >=0.0.9` | HTTP / WebSocket / 表单上传 |
| 配置与校验 | `python-dotenv ~=1.2.2`、`pydantic ~=2.13.4`、`pydantic-settings ~=2.14.2` | `.env` 加载、请求与数据模型校验 |
| 鉴权 | `python-jose[cryptography] >=3.3`、`passlib[bcrypt] >=1.7` | 账号鉴权兼容依赖；直播电商 JWT 实际使用标准库 HMAC-SHA256 + PBKDF2 |
| 存储 | `aiosqlite >=0.20`、`langgraph-checkpoint-sqlite ~=3.1.0` | SQLite 账号库与 LangGraph checkpointer |
| AI 编排 | `langchain ~=1.3.11`、`langchain-core ~=1.4.8`、`langgraph ~=1.2.7`、`langgraph-supervisor ~=0.0.31` | Agent 图、提示词、状态编排 |
| 模型接入 | `langchain-openai ~=1.3.3`、`langchain-anthropic ~=1.4.8`、`langchain-google-genai ~=4.2.6`、`langchain-groq ~=1.1.3`、`langchain-ollama ~=1.1.0`、`langchain-aws ~=1.6.1`、`langchain-community ~=0.4.2` | 多家模型供应商适配 |
| 检索与工具 | `langchain-chroma ~=1.1.0`、`langchain-mcp-adapters >=0.3.0`、`tiktoken >=0.13.0`、`ddgs >=9.14.4`、`duckduckgo-search >=8.1.1` | 知识库、MCP、分词与搜索工具 |
| 可观测性（可选） | `langfuse ~=4.12`、`langsmith ~=0.9.4` | 调用链追踪；不配置也能运行 |
| 数据处理 | `numpy ~=2.5.0`、`pandas ~=3.0.3`、`numexpr ~=2.14.1`、`pyarrow >=23.0.1`、`onnxruntime ~=1.27.0` | 向量化、数据分析与本地推理依赖 |
| 文档解析（可选） | `pypdf ~=6.14.2`、`docx2txt ~=0.8` | 通用 Agent 的文档读取能力 |
| 通用调试台（可选） | `streamlit ~=1.58.0` | `src/streamlit_app.py`，不参与直播业务 |
| 其他 | `httpx ~=0.28.1`、`jiter ~=0.16.0`、`setuptools ~=82.0.1`、`pyowm ~=3.5.0` | HTTP 客户端与通用工具 |

<details>
<summary>展开完整 requirements.txt</summary>

```text
# Live Commerce Platform - Dependencies

aiosqlite >=0.20
docx2txt ~=0.8
duckduckgo-search>=8.1.1
fastapi ~=0.138.2
httpx ~=0.28.1
jiter ~=0.16.0
langchain ~=1.3.11
langchain-core ~=1.4.8
langchain-community ~=0.4.2
langchain-anthropic ~=1.4.8
langchain-aws ~=1.6.1
langchain-chroma ~=1.1.0
langchain-google-genai ~=4.2.6
langchain-google-vertexai>=3.2.4
langchain-groq ~=1.1.3
langchain-ollama ~=1.1.0
langchain-openai ~=1.3.3
langfuse ~=4.12
langgraph ~=1.2.7
langgraph-checkpoint-mongodb ~=0.4.0
langgraph-checkpoint-postgres ~=3.1.0
langgraph-checkpoint-sqlite ~=3.1.0
langgraph-supervisor ~=0.0.31
langsmith ~=0.9.4
numexpr ~=2.14.1
numpy ~=2.5.0
onnxruntime ~= 1.27.0
pandas ~=3.0.3
psycopg[binary,pool] ~=3.3.4
pyarrow >=23.0.1
pydantic ~=2.13.4
pydantic-settings ~=2.14.2
pypdf ~=6.14.2
pyowm ~=3.5.0
python-dotenv ~=1.2.2
setuptools ~=82.0.1
streamlit ~=1.58.0
tiktoken >=0.13.0
uvicorn ~=0.49.0
langchain-mcp-adapters>=0.3.0
ddgs>=9.14.4

# Additional required packages
python-dotenv>=1.0
python-multipart>=0.0.9
python-jose[cryptography]>=3.3
passlib[bcrypt]>=1.7
uvicorn[standard]>=0.27
```

</details>

> 开发/测试工具（`pytest`、`pytest-asyncio`、`ruff`、`mypy`、`pre-commit`）不在
> `requirements.txt` 中，定义于 `pyproject.toml` 的 `dev` 依赖组；**复现双端不需要安装**。

### 5. 环境变量模板

```bash
# Windows
copy .env.example .env

# macOS / Linux
cp .env.example .env
```

`.env.example` 已覆盖全部变量。**最小复现只需填好下面两个小节**：

```dotenv
# ───────────────────────────────────────────────
# ① 服务监听（改端口后，所有 URL 与 seed 脚本 --base-url 同步修改）
# ───────────────────────────────────────────────
HOST=0.0.0.0
PORT=8080
MODE=

# ───────────────────────────────────────────────
# ② 模型凭证：以下两种方案必须二选一，否则启动会报
#    "At least one LLM API key must be provided."
# ───────────────────────────────────────────────

# 方案 A（推荐，完整 AI 演示）：以 DeepSeek 为例
# USE_FAKE_MODEL=false
# DEEPSEEK_API_KEY=sk-你的key
# DEFAULT_MODEL=deepseek-chat

# 方案 B（零 Key 自检）：仅验证双端链路，AI 文本为占位内容
USE_FAKE_MODEL=true

# ───────────────────────────────────────────────
# ③ 可选
# ───────────────────────────────────────────────
AUTH_SECRET=
IMAGE_PROVIDER=pollinations
# LOG_LEVEL=INFO
# IMAGE_GEN_TIMEOUT=60
```

> **关于“零 Key 模式”**：`USE_FAKE_MODEL=true` 让服务在没有真实模型时也能通过启动校验。
> 此时 AI 话术 / 弹幕回复会返回英文占位文本 `This is a test response from the fake model.`，
> 但商品、直播、弹幕、订单、购物车、复盘等核心链路完全可用。
>
> **要演示中文 AI 能力**：使用方案 A，或在启动后进入运营台
> 「⚙️ 直播系统设置 → 大模型接入端口」添加任意 OpenAI-compatible 端点并启用。
> 运营台配置的端点优先级高于 `.env`，且支持在线切换，无需重启。
>
> **不要同时开启真实 Key 和 `USE_FAKE_MODEL=true`**：默认模型可能落到 fake，
> 除非你明确希望使用占位模型。

**常用变量说明**

| 变量 | 必填 | 默认值 | 说明 |
| --- | --- | --- | --- |
| `HOST` | 否 | `0.0.0.0` | 监听地址；`0.0.0.0` 允许同局域网手机访问 |
| `PORT` | 否 | `8080` | HTTP / WebSocket 共用端口 |
| `MODE` | 否 | 空 | 填 `dev` 开启 uvicorn 热重载；运行数据与 `*.db` 已排除在重载之外 |
| `LOG_LEVEL` | 否 | `WARNING` | 调成 `INFO` 可看到数据初始化与连接日志 |
| `USE_FAKE_MODEL` | 二选一 | `false` | `true` = 零 Key 启动，AI 文本为占位内容 |
| `DEFAULT_MODEL` | 否 | 自动推导 | 如 `deepseek-chat`；配置了对应供应商 Key 时可省略 |
| `DEEPSEEK_API_KEY` | 否 | 空 | DeepSeek 凭证（推荐的中文模型方案之一） |
| `OPENAI_API_KEY` | 否 | 空 | OpenAI 凭证 |
| `ANTHROPIC_API_KEY` | 否 | 空 | Anthropic 凭证 |
| `GOOGLE_API_KEY` / `GROQ_API_KEY` / `OPENROUTER_API_KEY` | 否 | 空 | 其他供应商凭证 |
| `COMPATIBLE_MODEL` / `COMPATIBLE_BASE_URL` / `COMPATIBLE_API_KEY` | 否 | 空 | 任意 OpenAI-compatible 端点三件套 |
| `OLLAMA_MODEL` / `OLLAMA_BASE_URL` | 否 | 空 | 本地 Ollama 模型 |
| `AUTH_SECRET` | 生产必填 | 空 | 通用 Agent API 的 Bearer 校验密钥；留空会打印告警，但**不影响主播/观众 JWT 与运营台登录** |
| `IMAGE_PROVIDER` | 否 | `pollinations` | AI 商品图生成 provider；默认免费、无需 Key，但需联网 |
| `IMAGE_GEN_TIMEOUT` | 否 | `60` | 单次商品图生成超时（秒） |
| `DATABASE_TYPE` | 否 | `sqlite` | LangGraph checkpointer 存储类型；直播业务数据始终为 JSON，不受此影响 |
| `SQLITE_DB_PATH` | 否 | `checkpoints.db` | SQLite checkpointer 文件路径 |
| `POSTGRES_*` | 否 | 空 | 仅 `DATABASE_TYPE=postgres` 时需要 |
| `LANGFUSE_TRACING` / `LANGFUSE_*` | 否 | 关闭 | Langfuse 调用链追踪，复现时无需配置 |
| `LANGCHAIN_TRACING_V2` / `LANGCHAIN_API_KEY` / `LANGCHAIN_PROJECT` | 否 | 关闭 | LangSmith 调用链追踪，复现时无需配置 |

> 语音相关变量（`VOICE_STT_PROVIDER` / `VOICE_TTS_PROVIDER`）只服务通用 Agent 调试台，
> 直播电商双端不需要配置。

### 6. 启动服务

在项目根目录执行（确保 `.env` 位于当前目录）：

```bash
# 已在 .venv 中
python src/run_service.py
```

Windows 也可以直接用虚拟环境解释器，避免忘记激活：

```powershell
.venv\Scripts\python.exe src/run_service.py
```

**正常启动输出（关键行；`LOG_LEVEL=INFO` 可看到更完整的业务初始化日志）**

```text
INFO:service.service:Live Commerce WebSocket 端点已注册
INFO:service.service:观众端路由: /viewer
INFO:service.service:运营台首页闸门已启用: /live-commerce/ 需登录，退出走 /logout
INFO:service.service:登录页面路由: /login
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:8080 (Press CTRL+C to quit)
```

**首次启动会自动完成**

- 创建 `auth.db`（主播账号）、`viewers.db`（观众账号）、`checkpoints.db`（LangGraph 状态）；
- 创建 `src/data/live_commerce/data/`、`reports/`、`uploads/` 等运行时目录；
- 导入 **12 件种子商品**，并生成弹幕、评价、会话等模拟氛围数据；
- 直播状态初始为「未开播」，等待主播在运营台点击「开始直播」。

> **重启行为**：模拟氛围数据会重新生成，直播状态回到未开播；
> 真实注册的账号、订单、评价、私信等会保留。
> 需要完全干净的环境时，见 [④.9 重置与二次复现](#9-重置与二次复现)。

**修改端口**

```dotenv
PORT=8090
```

重启后两端地址变为 `http://127.0.0.1:8090/live-commerce/` 与
`http://127.0.0.1:8090/viewer`；WebSocket 端口同步变化。

### 7. 验证：HTTP、双端与权限

以下命令默认服务运行在 `8080`，示例使用 bash 语法（Git Bash / macOS / Linux）。
Windows PowerShell 中 `curl` 可能是 `Invoke-WebRequest` 的别名，请改用 `curl.exe`，
并注意单引号与换行续写符的差异。

#### 7.1 健康检查与接口文档

```bash
curl http://127.0.0.1:8080/health
# → {"status":"ok"}

# 浏览器打开自动生成的 OpenAPI 文档
# http://127.0.0.1:8080/docs
```

#### 7.2 主播端：注册 → 登录 → 进入运营台

```bash
# ① 注册主播账号（数据库中的第一个账号自动成为 admin）
curl -X POST http://127.0.0.1:8080/auth/register \
  -H "Content-Type: application/json" \
  -d '{"username":"host01","password":"host123456","email":"host01@example.com"}'
# → 201 {"message":"Registration successful. Please log in.","user":{...,"role":"admin",...}}

# ② 登录并保存 HttpOnly cookie（运营台整页导航靠它认人）
curl -c cookies.txt -X POST http://127.0.0.1:8080/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"host01","password":"host123456"}'
# → 200 {"access_token":"eyJ...","token_type":"bearer","role":"host","expires_in":604800,...}
#    expires_in=604800 = 7 天

# ③ 带 cookie 访问运营台首页
curl -b cookies.txt -o /dev/null -w "%{http_code}\n" http://127.0.0.1:8080/live-commerce/
# → 200
```

浏览器方式（推荐）：

1. 打开 <http://127.0.0.1:8080/login> → 「注册」页签 → 注册并登录；
2. 自动进入运营台 <http://127.0.0.1:8080/live-commerce/>；
3. 左侧 10 个页面可切换：
   直播控制台 / 商品管理 / 订单管理 / 弹幕与 AI 问答 / 商品数据分析 /
   观众列表 / 私信收件箱 / 用户评价管理 / 直播复盘报告 / 直播系统设置。

> 可选：`http://127.0.0.1:8080/app/#/login` 是 Vue 3 迁移外壳（Phase 1），
> 通过同源 iframe 复用上述运营台与观众端；本次复现验收以 `/live-commerce/` + `/viewer` 为准。

#### 7.3 观众端：游客态 → 注册 / 登录

```bash
# 观众注册会直接返回 viewer JWT（24 小时）
curl -X POST http://127.0.0.1:8080/auth/viewer/register \
  -H "Content-Type: application/json" \
  -d '{"nickname":"viewer01","password":"viewer123456"}'
# → 201 {"access_token":"eyJ...","role":"viewer","expires_in":86400,...}

# 再次登录
curl -X POST http://127.0.0.1:8080/auth/viewer/login \
  -H "Content-Type: application/json" \
  -d '{"nickname":"viewer01","password":"viewer123456"}'
# → 200 {"access_token":"eyJ...","role":"viewer",...}
```

浏览器方式：

1. 打开 <http://127.0.0.1:8080/viewer>，未登录时为**游客态**：可看播、浏览公开商品；
2. 在页面内注册 / 登录观众账号后，可发弹幕、点赞、加购、下单、支付、评价、私信；
3. 建议把窗口调成手机尺寸（DevTools → Toggle device toolbar），或同一局域网手机访问
   `http://<本机IP>:8080/viewer`。

#### 7.4 权限矩阵（必须全部符合）

`HOST` / `VIEWER` 替换为上两步拿到的 `access_token`：

```bash
HOST=<host access_token>
VIEWER=<viewer access_token>

curl -o /dev/null -w "%{http_code}\n" http://127.0.0.1:8080/live-commerce/                      # 401
curl -o /dev/null -w "%{http_code}\n" -H "Authorization: Bearer $VIEWER" \
  http://127.0.0.1:8080/live-commerce/                                                            # 401
curl -o /dev/null -w "%{http_code}\n" -H "Authorization: Bearer $HOST" \
  http://127.0.0.1:8080/live-commerce/                                                            # 200
curl -o /dev/null -w "%{http_code}\n" -H "Authorization: Bearer $VIEWER" \
  http://127.0.0.1:8080/auth/me                                                                   # 401
curl -o /dev/null -w "%{http_code}\n" -H "Authorization: Bearer $HOST" \
  http://127.0.0.1:8080/auth/me                                                                   # 200
curl -o /dev/null -w "%{http_code}\n" -H "Authorization: Bearer $HOST" \
  http://127.0.0.1:8080/auth/viewer/me                                                            # 401
curl -o /dev/null -w "%{http_code}\n" -H "Authorization: Bearer $VIEWER" \
  http://127.0.0.1:8080/auth/viewer/me                                                            # 200
curl -o /dev/null -w "%{http_code}\n" -H "Authorization: Bearer $VIEWER" \
  http://127.0.0.1:8080/admin/users                                                               # 401
```

| 请求 | 携带凭据 | 预期 |
| --- | --- | --- |
| `GET /live-commerce/` | 无 | **401** |
| `GET /live-commerce/` | viewer JWT | **401**（角色不符） |
| `GET /live-commerce/` | host JWT | 200 |
| `GET /auth/me` | viewer JWT | **401** |
| `GET /auth/me` | host JWT | 200 |
| `GET /auth/viewer/me` | host JWT | **401** |
| `GET /auth/viewer/me` | viewer JWT | 200 |
| `GET /admin/users` | viewer JWT | **401** |

#### 7.5 双窗口实时联调（核心验收）

1. 主播端「🎮 直播控制台」点击**开始直播** → 观众端直播状态变为“直播中”；
   点击「📷 开启」授权摄像头 → 观众端舞台实时显示主播画面（约 8 fps）；点击「⏹ 关闭」后观众端立即回落商品图；
2. 主播端「📦 商品管理」上架 / 挂载商品 → 观众端商品横条出现该商品；
   已下架商品不会下发给观众；
3. 主播端「💬 弹幕与 AI 问答」发送弹幕 / 置顶 → 观众端实时收到并高亮置顶条；
4. 观众端发弹幕 → 主播端弹幕流实时出现；
5. 观众端点击商品 → 加购 → 下单 → 支付 → 确认收货 → 评价；
6. 观众端发私信 → 主播端「✉️ 私信收件箱」出现未读会话；
7. 主播端「📊 商品数据分析」随本场数据更新；下播后在「📋 直播复盘报告」生成并查看本场复盘。

#### 7.6 WebSocket 连通性验证

浏览器 WS API 不能设置请求头，token 走 query 参数：

```text
ws://<HOST>:<PORT>/ws/live-commerce?token=<host JWT>      # 主播
ws://<HOST>:<PORT>/ws/live-commerce?token=<viewer JWT>    # 观众（绑定账号）
ws://<HOST>:<PORT>/ws/live-commerce?role=viewer           # 游客（仅公开数据）
```

| 连接方式 | 判定角色 | `init_state` 内容 |
| --- | --- | --- |
| `?token=<host JWT>` | `host` | 17 个键：统计、设置、私信会话、告警、真实弹幕、演示账号表等；商品含已下架 |
| `?token=<viewer JWT>` | `viewer` | 7 个键，仅公开数据；商品列表只含已上架 |
| 无 token / `?role=viewer` | 游客 `viewer` | 同 viewer，无账号绑定 |
| 无效 / 过期 token | — | 握手被拒（HTTP 403） |
| 自称 `?role=host` 但无 token | — | 握手被拒（HTTP 403） |

命令行快速验证（`websockets` 随 `uvicorn[standard]` 安装）：

```python
# ws_probe.py
import asyncio, json, websockets

async def main(token: str):
    url = f"ws://127.0.0.1:8080/ws/live-commerce?token={token}"
    async with websockets.connect(url) as ws:
        while True:                      # 首帧可能是 status_update，需等到 init_state
            msg = json.loads(await ws.recv())
            if msg["type"] == "init_state":
                data = msg["data"]
                print("role:", data["role"], "keys:", len(data),
                      "products:", len(data["products"]),
                      "liveStatus:", sorted(data["liveStatus"]))
                break

asyncio.run(main("把上一步的 access_token 粘到这里"))
```

首次启动、种子商品未被改动时，预期输出：

```text
# 主播 token（17 个键 = 7 个公开键 + 10 个主播键）
role: host keys: 17 products: 12 liveStatus: ['currentStage','liveDuration','onlineCount','realOnlineCount','sessionId','startTime','status','totalAIReplies','totalDanmaku','totalPrivateMessages']

# 观众 / 游客（7 个公开键）
role: viewer keys: 7 products: 12 liveStatus: ['currentStage','liveDuration','onlineCount','startTime','status']
```

`totalAIReplies` / `totalPrivateMessages` / `totalDanmaku` / `realOnlineCount` 只出现在主播侧；
观众侧商品列表只含已上架商品。观众调用主播专用消息（如 `start_live` / `end_live` /
`get_stats` / `switch_stage`）会被拒绝：

```json
{"type":"error","data":{"code":"forbidden","message":"无权调用: start_live"},"timestamp":"..."}
```

发送未知类型消息返回 `{"type":"error","data":{"message":"未知消息类型: xxx"},...}`。

**弹幕消息速查**

```json
// 发送（观众 / 主播，扁平结构；sender/role 仅为展示，身份以握手凭据为准）
{"type":"danmaku","content":"弹幕文本","sender":"用户名","role":"viewer"}

// 广播（服务端 → 全部在线连接）
{"type":"new_danmaku","data":{"danmakuId":"dm_ws_...","content":"...","sender":"用户名","role":"viewer"}}

// 拉取本场最近 20 条历史
{"type":"get_danmaku_history","data":{"limit":20}}
→ {"type":"danmaku_history","data":{"history":[...],"pinned":{...}}}

// 置顶 / 取消置顶（仅主播）
{"type":"pin_danmaku","data":{"danmakuId":"dm_ws_..."}}
{"type":"unpin_danmaku","data":{}}
```

### 8. 可选：生成演示观众与订单

需要让「商品数据分析 → 转化漏斗 / 阶段对比 / 商品 Top」和订单管理一打开就有数据时，
可在服务启动后执行（所有记录都走线上真实链路落库，不是直接写 JSON）：

```bash
# 默认 24 个观众：开一场新直播 → 注册/登录 → 发弹幕 → 点商品 → 加购
# → 下单 → 支付 →（主播发货）→ 确认收货 → 评价/申请退款
.venv/Scripts/python.exe scripts/seed_demo_viewers.py \
  --base-url http://127.0.0.1:8080

# 已经在直播中，沿用本场只补人气（不新增订单）
.venv/Scripts/python.exe scripts/seed_demo_viewers.py \
  --base-url http://127.0.0.1:8080 --no-orders --no-start-live

# 自定义主播账号 / 观众数量 / 观众密码
.venv/Scripts/python.exe scripts/seed_demo_viewers.py \
  --base-url http://127.0.0.1:8080 --host-user host01 --host-pass host123456 \
  --viewers 24 --password demo123456
```

> 脚本内置默认值是 `--base-url http://127.0.0.1:8085`。**按本文使用 8080 时，务必显式传
> `--base-url`**，否则会连接失败。脚本默认主播账号为 `host01 / host123456`，与 7.2 注册的账号一致。

- 演示账号昵称与密码固定（默认 `demo123456`），重复执行会**登录复用**，不会每次多造新号；
- 运营台的真实口径（订单管理、退款审核、本场数据总览、转化漏斗、本场商品 Top）
  只统计真人账号，`demo_viewer_ids.json` 中登记的演示账号会被排除；
- **私信默认不生成**。确需演示时加 `--with-private-messages`，用完可停服执行
  `scripts/purge_demo_private_messages.py` 清理；
- 数据按**场次**统计：重新开播后「本场」归零，需要再跑一次；历史订单、观众账号、
  进场记录仍持久化在 `viewers.db` 与 `src/data/live_commerce/data/` 下。

### 9. 重置与二次复现

> ⚠️ 以下操作会**删除全部本地账号、订单、弹幕、评价、上传文件与报告**。
> 演示前如需保留数据，请先备份 `auth.db`、`viewers.db` 和 `src/data/live_commerce/data/`。

**① 停止服务**：在运行 `run_service.py` 的终端按 `Ctrl+C`。

**② 删除运行时数据**

```bash
# Git Bash / macOS / Linux
rm -f auth.db viewers.db checkpoints.db checkpoints.db-shm checkpoints.db-wal
rm -rf src/data/live_commerce/data src/data/live_commerce/archives
git checkout -- src/data/live_commerce/data src/data/live_commerce/archives
```

```powershell
# Windows PowerShell
Remove-Item auth.db, viewers.db, checkpoints.db* -Force -ErrorAction SilentlyContinue
Remove-Item src/data/live_commerce/data, src/data/live_commerce/archives -Recurse -Force
git checkout -- src/data/live_commerce/data src/data/live_commerce/archives
```

`git checkout --` 会恢复被删除的 `.gitkeep` 目录骨架；`.env` 不属于运行时数据，不会被删除。

**③ 重新启动**：再次执行 `python src/run_service.py`，即回到首次启动状态
（重新建库、导入 12 件种子商品、生成模拟氛围数据）。

### 10. 常见问题

| 现象 | 原因 / 解决 |
| --- | --- |
| 启动报 `Value error, At least one LLM API key must be provided.` | `.env` 中没有任何模型凭证。二选一：填写 `DEEPSEEK_API_KEY` 等真实 Key，或设置 `USE_FAKE_MODEL=true` |
| AI 话术/回复返回英文 `This is a test response...` | 当前是零 Key 的 fake 模式。填写真实 Key，或到运营台「大模型接入端口」添加并启用端点 |
| `ModuleNotFoundError: No module named 'fastapi'` | 未激活虚拟环境，或用了系统 Python。确认 `python --version` ≥ 3.12，且已 `activate` |
| 启动报 `[WinError 10048] 端口被占用` | 改 `.env` 的 `PORT`，或结束占用 8080 的进程；别忘了同步修改 URL 与 seed 的 `--base-url` |
| 访问 `/live-commerce/` 返回 401 | 未登录，属预期；先访问 `/login` 登录。观众 JWT 不能进主播端 |
| 页面能开但数据为空 | 首次启动会自动生成数据；将 `LOG_LEVEL` 设为 `INFO` 后重启，查看是否出现数据初始化日志 |
| 手机打不开 `/viewer` | 确认手机与电脑同一局域网；`HOST=0.0.0.0`；Windows 防火墙放行 Python；用 `http://<电脑IP>:8080/viewer`，不要用 `127.0.0.1` |
| 修改 HTML 不生效 | 运营台页面每次请求从磁盘读取，刷新即可；`MODE=dev` 时运行数据与 `*.db` 已排除热重载 |
| `pip install` 很慢或失败 | 确认 Python 3.12–3.14 有对应 wheel；升级 pip；网络受限时使用公开镜像；或改用 `uv` |
| 重启后直播状态变成未开播 | 属预期：模拟氛围数据会重建、直播状态归零；真实账号/订单/评价保留 |
| `scripts/seed_demo_viewers.py` 连接失败 | 脚本默认连 8085；按本文 8080 运行时加 `--base-url http://127.0.0.1:8080`，并确认服务已启动 |
| 改了 `PORT` 但访问 8080 无响应 | 前端使用同源相对路径；请访问 `.env` 里配置的新端口，并确认修改后已重启服务 |

### 11. 复现验收清单

按顺序打勾，全部通过即复现成功：

- [ ] `python --version` 在 3.12–3.14 之间；
- [ ] `pip install -r requirements.txt` 无报错；
- [ ] `GET /health` 返回 `{"status":"ok"}`；
- [ ] `GET /docs` 返回 200，能看到 `/auth/*`、`/api/*` 等路由；
- [ ] 主播账号注册成功，首账号为 `admin`；
- [ ] 主播登录后能进入 `/live-commerce/`，左侧 10 个页面可切换；
- [ ] 观众 `/viewer` 游客态可看播，注册/登录后可互动；
- [ ] 权限矩阵 8 项状态码全部符合（401 / 401 / 200 / 401 / 200 / 401 / 200 / 401）；
- [ ] WebSocket `init_state`：主播 17 键、观众 7 键，商品 12 件（未新增商品时）；
- [ ] 主播开播 → 观众端状态实时变为“直播中”；
- [ ] 主播发弹幕/置顶 → 观众端实时收到；观众发弹幕 → 主播端实时收到；
- [ ] 观众端完成加购 → 下单 → 支付 → 确认收货 → 评价；
- [ ] 观众私信 → 主播端私信收件箱出现；
- [ ] 配置真实模型后，AI 话术/弹幕回复为中文（零 Key 模式下为占位文本，属预期）；
- [ ] 可选：`seed_demo_viewers.py --base-url http://127.0.0.1:8080` 成功生成演示数据。

---

## ⑤ 开发迭代说明

本项目采用 **AI 结对开发 + 细粒度 Git 提交**：**每完成一轮 AI 交互产出的可运行增量，即提交一次**，
commit message 统一为 `<type>(<scope>): <中文摘要>`，`scope` 对应模块名。
评审可通过 `git log --stat` 逐条回溯「一次 AI 对话 → 一个提交 → 一个模块增量」的对应关系。

### 提交规范

| type | 含义 |
| --- | --- |
| `feat` | 新增功能模块 |
| `fix` | 缺陷修复 |
| `docs` | 文档 |
| `refactor` | 不改变行为的重构 |
| `chore` | 工程配置、依赖 |

粒度原则：一次提交只承载一个可独立验证的模块（如「鉴权」「商品」「WebSocket 广播」），
避免「一次提交改十个模块」的不可审查历史。

### 迭代记录（节选，完整 25 次提交见 `docs/Git提交日志.md`）

| 轮次 | 提交 | 日期 | 模块（scope） | 交付内容 |
| --- | --- | --- | --- | --- |
| 第 1 轮 | `c48d9b7` | 2026-12-23 | `skeleton` | 目录骨架、`.env.example` 环境变量模板、`/ws/live-commerce` 基础 WebSocket 端点、非法消息 `error`、`/health` 健康检查 |
| 第 2 轮 | `1a4060f` | 2026-12-23 | `auth` | JWT 双角色鉴权（主播 7 天 / 观众 24 小时）、全局 JWT 中间件、WebSocket 握手身份校验与消息白名单、运营台整页登录闸门 |
| 第 3 轮 | `a864e28` | 2026-12-23 | `product` | 商品数据模型与校验、主播商品管理接口（增改 / 上下架）、上下架状态 WebSocket 广播、观众端仅下发已上架商品 |
| 第 4 轮 | `7c1a7e8` | 2026-12-23 | `live` | 直播电商 AI Agent（话术 / 回复 / 摘要）、弹幕与私信、订单与充值、AI 端点管理、商品图生成、上传、运营台 9 页前端与观众端 H5 |
| 第 5 轮 | `bcf5515` | 2026-12-23 | `docs` | 复现文档：环境、依赖、变量模板、启动与接口验证、迭代记录 |
| 第 6 轮 | `35c563e` | 2026-12-23 | `auth` | 角色不符统一返回 401；观众侧推送事件裁剪（`status_update` 运营指标、`live_ended` 复盘报告、`stage_changed` 策略话术）；补齐观众注册 / 登录接口与鉴权自测矩阵 |
| 第 7 轮 | `1c6aee5` | 2026-12-23 | `danmaku` | 弹幕收发与全房间广播、扁平消息结构兼容（`type=danmaku`）、本场最近 20 条历史缓存与 `get_danmaku_history` 拉取、主播置顶 / 取消置顶（`pin_danmaku` / `unpin_danmaku`） |
| 第 8–25 轮 | 见 `docs/Git提交日志.md` | 2026-12-23 — 12-24 | `order` / `review` / `analysis` / `camera` | 商品订单与售后、弹幕场次复盘、直播复盘报告、数据分析大屏、主播摄像头画面实时转发观众端与断流兜底（`d3324d8`） |

### 评审如何核对

```bash
git log --oneline --stat        # 每个提交改动的文件与行数，模块边界清晰
git show <commit>               # 查看某一轮的完整增量
```

---

## ⑥ License

本项目基于 [Agent Service Toolkit](https://github.com/JoshuaC215/agent-service-toolkit) 扩展开发，
沿用其 **MIT License**（见 [LICENSE](LICENSE)），Copyright (c) 2024 Joshua Carroll。
直播电商业务模块（`src/agents/live_commerce_agent/`、`src/service/live_commerce_ws.py`、
`src/live_commerce/`、`src/viewer/` 等）由本项目团队实现，同样以 MIT 协议开源。
