# 交大新生助手

面向上海交通大学新生与家长的校园智能助手。项目使用 FastAPI 构建后端，Web 端使用原生 HTML/CSS/JavaScript，小程序端使用微信小程序原生框架。系统结合本地 Markdown 知识库、LLM 综合回答和工具调用，支持入学问答、校园导航、食堂推荐、校历查询、报到清单、家长模式和校园参观路线推荐。

## 功能概览

- 新生问答：检索 `data/knowledge/` 下的本地知识库，回答报到、材料、缴费、校园生活等问题。
- LLM 驱动工具：由模型判断是否需要调用地图、食堂等工具，再结合工具结果生成自然回答。
- 校园导航：支持“包图怎么走”“从当前位置到一餐怎么走”等问题，可结合定位、上下文和地点别名补全起终点。
- 食堂推荐：结合本地食堂资料、campuslife 实时拥挤度接口和用户历史偏好进行推荐。
- 校历查询：用户索要校历文件时返回 calendar card；询问假期、考试周等内容时从本地文字版校历回答。
- 新生 checklist：读取本地 JSON，前端支持勾选状态保存。
- 家长模式：回答更关注陪同报到、交通接送、住宿生活、安全医疗、缴费防诈骗和孩子适应大学。
- 校园参观路线：按参观目的区分新生熟悉路线、游客景点打卡路线、家长陪同参观路线。
- 多端展示：Web 前端、飞书机器人和微信小程序实验端都支持基础聊天能力。

## 技术架构

```text
.
├── app/                         # FastAPI 后端
│   ├── main.py                  # 应用入口、静态文件托管、全局异常处理
│   ├── routes.py                # /health、/api/chat、/api/search
│   ├── agent.py                 # Agent 编排：RAG、工具、LLM 回答
│   ├── llm.py                   # LLM 调用、工具规划、参观目的分类
│   ├── knowledge_base.py        # 本地 Markdown/文本知识库检索
│   ├── database.py              # SQLAlchemy 引擎和 Session 配置
│   ├── models.py                # 用户、会话、消息、清单进度、反馈表模型
│   ├── schemas.py               # 请求和响应模型
│   ├── feishu_routes.py         # 飞书事件回调入口
│   ├── repositories/            # 数据库读写封装
│   ├── services/                # 用户身份解析、PDF 导入等服务
│   ├── integrations/            # 外部平台接入
│   └── tools/                   # 工具层
│       ├── amap.py              # 高德 POI 与步行路线
│       ├── calendar.py          # 离线校历配置读取
│       ├── checklist.py         # 新生 checklist
│       ├── dining.py            # 食堂推荐与拥挤度
│       ├── parent.py            # 家长 checklist
│       ├── places.py            # 地点识别、别名、路线补全
│       └── tours.py             # 校园参观路线
├── data/
│   ├── raw/                     # 原始 PDF 或官方下载文件
│   ├── knowledge/               # Markdown/文本知识库，用于 RAG
│   ├── official/                # 校历等结构化官方配置
│   ├── checklists/              # checklist JSON
│   ├── places/                  # 地点坐标、别名、校区
│   ├── dining/                  # 食堂静态资料
│   └── tours/                   # 校园参观路线配置
├── frontend/                    # Web 前端
│   ├── index.html
│   ├── style.css
│   ├── app.js
│   └── config.js
├── miniprogram/                 # 微信小程序前端
├── alembic/                     # 数据库迁移
├── scripts/
│   ├── import_pdf_handbook.py   # PDF 新生手册转 Markdown
│   ├── update_calendar_config.py# 离线更新校历配置/下载校历
│   └── sync_miniprogram_appid.py
└── requirements.txt
```

## 环境要求

- Python 3.10+
- 一个 OpenAI 兼容格式的大模型 API
- 高德 Web Service Key，可选；未配置时路线和 POI 能力会降级
- campuslife 食堂拥挤度接口，可选；不可用时使用本地食堂资料降级推荐
- 飞书开放平台自建应用，可选；用于飞书机器人入口

## 快速开始

安装依赖：

```powershell
pip install -r requirements.txt
```

## 配置

复制 `.env.example` 为 `.env`，再按需填写：

```env
OPENAI_API_KEY=你的模型 API Key
OPENAI_BASE_URL=你的模型服务地址，例如 https://example.com/api/v1
OPENAI_MODEL=deepseek-chat
AMAP_API_KEY=你的高德 Web Service Key
# 也兼容旧变量名：AMAP_WEB_SERVICE_KEY
CAMPUSLIFE_DINING_URL=campuslife 食堂实时拥挤度接口地址
ADMIN_PASSWORD=知识库管理后台密码

# 飞书机器人，可选
FEISHU_APP_ID=飞书自建应用 App ID
FEISHU_APP_SECRET=飞书自建应用 App Secret
FEISHU_VERIFICATION_TOKEN=飞书事件订阅 Verification Token
```

当前前端支持用户在聊天框旁选择模型，后端仍会用 `.env` 中的 `OPENAI_MODEL` 作为默认模型。`.env` 不要提交到 Git；仓库只保留不含密钥的 `.env.example`。

## 本地运行

启动后端：

```powershell
uvicorn app.main:app --reload
```

访问 Web 前端：

```text
http://127.0.0.1:8000/
```

后端会托管 `frontend/`，建议优先通过后端地址访问，避免直接打开 HTML 时出现“后端未连接”。

常用入口：

```text
GET  /                 Web 首页和聊天
GET  /admin            单管理员知识库后台
GET  /health           服务健康检查
GET  /api/db/health    数据库连接检查
POST /api/chat         聊天接口
```

## Web 前端

Web 端首页包含项目介绍、功能入口、快捷问题和聊天区。聊天区支持：

- 身份选择：新生 / 家长
- 模型选择
- 校区、学院、专业、宿舍等 profile 信息
- 浏览器定位
- 中止回答
- 清空对话
- cards 渲染：route、place、food、calendar、checklist、parent_checklist、campus_tour

快捷问题会复用原有 `sendMessage()` 流程，不单独绕开 `/api/chat`。

## 微信小程序

小程序目录位于 `miniprogram/`，通过 `wx.request` 调用现有 FastAPI `/api/chat`。该端目前作为实验端保留；如果不准备申请微信小程序正式发布所需的域名和 HTTPS 配置，可以优先使用 Web 端和飞书机器人端。

当前支持：

- 基础聊天
- 定位并传给后端
- 模型选择
- route card 的小程序 `<map>` 展示
- 食堂推荐和“导航过去”
- calendar、checklist、parent_checklist、campus_tour 基础展示

本地开发时请在微信开发者工具中打开 `miniprogram/`，并把小程序端 API 地址指向正在运行的 FastAPI 服务。

## 飞书机器人

项目新增飞书机器人入口，适合部署在已有服务器上长期运行。用户在飞书私聊或群聊中向机器人发文字消息，飞书事件回调到 FastAPI，后端复用现有 Agent、RAG 和 tools 生成回答，再通过飞书消息接口回复。

服务端接口：

```text
POST /api/feishu/events
GET  /api/feishu/health
```

飞书开放平台配置建议：

1. 创建企业自建应用，启用机器人能力。
2. 在服务器 `.env` 中配置 `FEISHU_APP_ID`、`FEISHU_APP_SECRET`、`FEISHU_VERIFICATION_TOKEN`。
3. 在飞书开放平台的事件订阅中配置 Request URL：

```text
https://你的域名/api/feishu/events
```

4. 订阅接收消息事件 `im.message.receive_v1`。
5. 如果需要 checklist 在飞书卡片里可勾选，还需要启用卡片交互回调事件 `card.action.trigger`，回调地址同样使用 `/api/feishu/events`。
6. 给应用开通发送/回复消息所需权限，并在发布或测试企业内启用机器人。

飞书端会优先把路线、校历、食堂、checklist、参观路线等 cards 转成飞书 interactive 消息卡片；如果飞书卡片接口失败，会自动降级为文字、路线顺序和链接。Web 端仍保留完整地图和交互卡片。

飞书端额外支持几个轻量命令：

- `帮助`：查看常见问法和入口。
- `设置`：在飞书卡片内选择新生/家长身份、默认校区和默认模型。
- `清空对话`：清空当前飞书会话上下文。

也可以在飞书开放平台配置机器人菜单，把常用入口放到聊天窗口里。菜单事件需要订阅 `application.bot.menu_v6`，回调地址仍然使用 `/api/feishu/events`。建议菜单项 `event_key`：

- `help`：打开帮助卡片。
- `settings`：打开个人设置卡片。
- `checklist`：生成新生报到清单。
- `calendar`：查询校历。
- `dining`：推荐食堂。
- `tour`：推荐校园参观路线。
- `parent`：生成家长陪同报到建议。
- `clear`：清空菜单会话上下文。

Checklist 在飞书端使用按钮式勾选，勾选状态按飞书用户保存在 `data/feishu/checklist_state.json`；飞书个人设置保存在 `data/feishu/user_settings.json`；飞书食堂偏好保存在 `data/feishu/dining_preferences.json`；回答反馈保存在 `data/feishu/feedback.json`。这些都是运行时数据，已经通过 `.gitignore` 忽略。

注意：飞书事件回调需要快速返回，项目中普通消息事件会放入 FastAPI 后台任务处理；URL 校验 challenge 会同步返回。

## 本地知识库与数据维护

低频官方资料采用离线维护机制：维护者定期更新 `data/`，用户查询时直接读取服务器本地资料，不在每次请求时实时抓学校官网。

### 老师后台上传

项目提供单管理员知识库后台：

```text
GET /admin
```

使用前需要在本地 `.env` 或云托管环境变量中配置：

```env
ADMIN_PASSWORD=老师自己的管理密码
```

老师打开 `/admin` 后输入管理密码，选择资料类型、填写标题和年份，上传 PDF，系统会自动：

- 保存原始 PDF 到 `data/raw/`；
- 转换 Markdown 到 `data/knowledge/`；
- 更新 `data/official/knowledge_manifest.json`；
- 刷新内存中的知识库检索索引。

后台也提供“导出资料包”按钮，会把老师上传后生成的 `data/raw/`、`data/knowledge/` 和 `data/official/knowledge_manifest.json` 打成 zip。下载后可解压合并回本地项目，再提交 Git 或重新部署，避免云托管容器重建后资料丢失。

后台上传只适合单管理员使用。请不要把 `ADMIN_PASSWORD` 写进 Git；云托管中要在服务环境变量里配置。注意：如果部署环境的容器文件系统不是持久化的，重新部署后后台上传的文件可能丢失，正式长期使用建议接入对象存储或持久化挂载。

建议老师的日常维护流程：

1. 打开 `/admin` 上传 PDF。
2. 上传后在页面里确认资料列表能看到新文件。
3. 点击“导出资料包”下载 zip。
4. 把 zip 里的 `data/raw/`、`data/knowledge/`、`data/official/knowledge_manifest.json` 合并回本地仓库。
5. 本地提交代码并重新部署服务。

### 新生手册

把 PDF 放入 `data/raw/` 后运行：

```powershell
py scripts/import_pdf_handbook.py --all --overwrite
```

脚本会把 PDF 转成 `data/knowledge/*.md`，供 RAG 检索。PDF 转换依赖 `pypdf`。

`scripts/import_pdf_handbook.py` 是维护者命令行入口，核心逻辑在 `app/services/pdf_importer.py`，因此 Web 后台和命令行脚本共用同一套 PDF 转 Markdown 行为。

### 校历

建议维护两份资料：

```text
data/raw/年份_calendar.pdf
data/knowledge/年份_calendar_text
```

用户明确索要校历文件，例如“给我校历”“校历在哪里”，系统优先返回本地 PDF card。用户询问校历内容，例如“国庆放几天”“寒假什么时候”，系统从文字版校历中检索回答。

可手动维护 `data/official/calendar_2025_2026.json` 等年度结构化配置，也可使用脚本自动从教务处校历页匹配下载：

```powershell
py scripts/update_calendar_config.py --auto --download --calendar-year 2026 --school-year "2026-2027" --overwrite
```

如果官网资源是图片，脚本会尝试用 Pillow 转为 PDF。

### Checklist

新生清单：

```text
data/checklists/freshman_checklist.json
```

家长清单：

```text
data/checklists/parent_checklist.json
```

前端会在本地保存勾选状态，后端只负责返回稳定的清单数据。

### 地点、食堂和参观路线

- `data/places/places.json`：地点坐标、别名、校区、分类。
- `data/dining/canteens.json`：食堂静态知识库。
- `data/official/canteens.json`：整理后的食堂结构化资料。
- `data/tours/campus_tours.json`：校园参观路线配置。
- `data/knowledge/campus_routes.md`：参观路线分类知识库。

## 降级策略

项目对外部服务失败做了友好降级：

- LLM 调用失败：回退到本地 fallback 回答，`used_llm=false`。
- 知识库为空或文件损坏：跳过异常文件，不影响工具 card。
- 高德失败：如果已识别目的地，返回地点或路线 fallback card。
- 食堂实时拥挤度失败：使用本地食堂知识库推荐。
- 校历/checklist 缺失：返回友好提示，不暴露 traceback。
- Web/小程序请求失败：显示“暂时连接不上服务，请稍后再试。”
- 飞书回复失败：服务端记录日志，用户不会看到 Python traceback。

## 数据库持久化

项目新增了可选数据库层，用于保存用户画像、会话记录、Checklist 进度和反馈；本地 Markdown 知识库仍然保留在 `data/knowledge/`，不会迁移进数据库。

本地开发可以直接使用 SQLite：

```env
DB_DRIVER=sqlite
DB_NAME=./dev.db
USER_ID_SALT=本地开发用随机字符串
```

生产环境使用 MySQL 8，建议字符集使用 `utf8mb4`：

```env
DB_DRIVER=mysql+pymysql
DB_HOST=你的 MySQL 地址
DB_PORT=3306
DB_USER=数据库用户名
DB_PASSWORD=数据库密码
DB_NAME=数据库名
USER_ID_SALT=用于哈希用户标识的随机盐
```

后端会优先读取 `DATABASE_URL`；如果未配置，则使用 `DB_DRIVER`、`DB_HOST`、`DB_PORT`、`DB_USER`、`DB_PASSWORD`、`DB_NAME` 通过 SQLAlchemy `URL.create` 组装连接地址。不要把数据库密码、API Key 或真实微信 openid 写入代码或提交到 Git。

数据库迁移使用 Alembic。首次初始化或生产部署前执行：

```powershell
alembic upgrade head
```

维护者后续修改数据库模型后，可以生成新迁移：

```powershell
alembic revision --autogenerate -m "describe schema change"
alembic upgrade head
```

Docker 或云托管启动时不自动执行 migration，避免多实例同时迁移；请在部署前单独运行迁移命令。

新增表关系：

- `users`：只保存哈希后的 `user_key`，不保存原始微信 openid。
- `user_profiles`：一名用户一份画像，保存校区、年级、专业和角色。
- `chat_sessions`：用户的多轮会话。
- `chat_messages`：会话消息，保存回答、sources、cards、used_llm。
- `checklist_progress`：只保存用户勾选状态，不复制固定 checklist 文案。
- `feedback`：保存点赞/点踩和可选文字反馈。

新增 API：

```text
GET    /api/profile
PUT    /api/profile
GET    /api/sessions
POST   /api/sessions
GET    /api/sessions/{session_id}/messages
DELETE /api/sessions/{session_id}
GET    /api/checklists/{checklist_key}/progress
PUT    /api/checklists/{checklist_key}/progress
POST   /api/feedback
```

云托管需要继续配置原有模型和地图变量，并增加：

```text
DB_DRIVER
DB_HOST
DB_PORT
DB_USER
DB_PASSWORD
DB_NAME
USER_ID_SALT
```

## 腾讯 CloudBase 云托管

项目根目录已包含 `Dockerfile`，容器启动命令为：

```text
uvicorn app.main:app --host 0.0.0.0 --port 80
```

云托管控制台建议填写：

- 服务端口：`80`
- 服务名称：与小程序 `miniprogram/config.js` 中的 `cloudbase.serviceName` 保持一致
- 云环境 ID：与小程序 `cloudbase.env` 保持一致
- 环境变量：模型、高德、数据库、`USER_ID_SALT`、`ADMIN_PASSWORD` 等

部署后先测试：

```text
GET /health
GET /api/db/health
POST /api/chat
```

如果只改了后端或 `data/`，重新部署云托管即可；如果改了 `miniprogram/`，还需要在微信开发者工具里重新上传小程序体验版。

测试数据库 API：

```powershell
python -m pytest -q tests/test_database_api.py
```

本次数据库相关文件主要包括：`app/database.py`、`app/models.py`、`app/repositories/`、`app/services/identity.py`、`alembic.ini`、`alembic/`、`tests/test_database_api.py`，以及 `app/routes.py`、`app/schemas.py` 和小程序聊天页的适配。

## 测试建议

代码级检查：

```powershell
python -m compileall app scripts
python -m pytest -q tests/test_database_api.py tests/test_admin_api.py
node --check frontend/admin.js
node --check miniprogram/pages/chat/chat.js
```

启动后端后可以尝试：

```text
包图怎么走
从当前位置到一餐怎么走
推荐几个食堂，导航到那里去
给我一份新生报到清单
校历在哪里
国庆放几天
送孩子报到要准备什么
第一次来上海交大，想了解一下校园，怎么参观？
交大有哪些适合拍照打卡的地方？
我是新生家长，送孩子报到想提前看看学校
```

## 注意事项

- 不要把真实 API Key、微信 AppID 等敏感信息提交到仓库。
- 具体政策、日期、费用、电话和现场安排应以学校或学院最新官方通知为准。
- 静态官方资料通过 `data/` 离线维护；实时信息如路线规划、食堂拥挤度可以继续调用外部 API。
