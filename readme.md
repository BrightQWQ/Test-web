# Shawfee

AI 驱动的测试任务管理平台。管理员通过可视化表单设计器创建模板并发布任务，测试员在前台填写提交，支持多模态 AI 对话（Gemini / Qwen）、音乐生成（Lyria）和视频剪辑等高级字段。

---

## 最近更新 (2026-06-11)

### 管理端 UI 全面优化
- **表格类页面**（任务/人员/分区）：行 hover 高亮；状态/角色标签改为带背景色的药丸 badge；操作列平铺文字改为 icon 按钮组（hover tooltip），删除按钮低调化。
- **模板管理卡片**：消灭"暂无描述"占位符（无描述时卡片自适应收缩）；版本号 badge 加 `border` 提升质感；操作区 icon 化并底部固定。
- **测试结果看板**：去掉卡片内字段预览（只保留任务名+提交人+状态+时间）；状态标签改为中文 badge（已提交/草稿）；操作 icon 化。
- **详情弹窗**：元数据四格用 `bg-slate-50 rounded-xl` 隔离；表单/附件标题加粗；视频/图片限高 `max-h-[400px]` 并居中；字段区块标题加粗并圆角化。

### 测试端任务大厅重构
- **分区标题重塑**：移除彩色竖条，标题加大加粗（`text-xl font-semibold`），数量改为药丸 badge。
- **信息减负**：卡片内去掉与分区标题重复的模板名称标签。
- **分区折叠**：每个分区标题右侧新增 toggle 按钮，支持收起/展开。
- **侧边电梯导航**：`lg` 断点以上显示右侧固定圆点导航，hover 显示分区名，点击平滑滚动。

### 统一日志系统
- **后端**：Python `logging` 多路输出（彩色控制台 + 按天滚动文件保留 14 天），FastAPI lifespan 初始化，全局异常 handler 捕获未处理异常。
- **前端**：`WebLogger` 三通道（console + 内存环形缓冲区 500 行 + 后端批量上报），`window.onerror` / `onunhandledrejection` / Vue `errorHandler` 全局捕获，`sendBeacon` 页面关闭兜底。
- **后端接收**：`/api/logs/batch` 接收前端日志，自动处理 LogRecord 保留字段冲突（`ctx_` 前缀）。

### 此前已完成
- **AI 字段支持手动关联同表单媒体**：GeminiField / QwenField 支持引用同表单其他媒体字段，选择状态持久化。
- **Logo 组件化**：统一 Logo 展示 + 悬停动效 + 尺寸控制。
- **Gemini 视频分析方案验证**：中转站模式、轮询等待、FFmpeg 压缩标准化。
- **WaveSurfer.js 音频波形播放器**：支持播放/暂停、时间显示、错误处理
- **Lyria 字段多会话保留**：支持多版本生成、会话保留、歌词折叠、删除版本
- **DaisyUI 接入**：Tailwind 插件形式引入，prefix `dy-` 避免样式冲突
- **WebSocket 增强**：自动重连策略、暴露 `socketStatus` / `socketError` 状态
- **前端动效完善**：GSAP 删除动画、主题色过渡、打字机效果、骨架屏
- **前端架构重构**：Feature-based 目录结构

---

---

## 功能特性

- **可视化表单设计器**：三栏布局（字段库 + 画布 + 属性面板），实时预览，支持 13 种字段类型
- **多角色权限系统**：管理员 / 测试员 / 观察员，路由级权限拦截 + 导航守卫
- **分区管理**：任务按分区归类，支持按分区筛选和看板展示
- **可重复提交**：任务支持单次或多次提交模式
- **草稿机制**：每个用户每个任务始终只有一份草稿，2 秒防抖自动保存
- **实时通知**：Socket.io 推送新任务发布和新提交更新
- **文件上传与自动归类**：音频/视频/图片按分区自动归档到 drafts / results
- **AI 排队系统**：每个 Provider 独立队列，串行执行避免 API 限流

### 支持的字段类型

| 字段 | 图标 | 说明 |
|------|------|------|
| 单行文本 | 📝 | 普通文本输入 |
| 多行文本 | 📄 | 长文本输入 |
| 数字评分 | ⭐ | 可配置 min/max 的星级评分 |
| 下拉选择 | 📋 | 单选下拉框 |
| 音频上传 | 🎵 | 音频文件上传 + 播放 |
| 视频上传 | 🎬 | 视频文件上传 + 播放 |
| 视频剪辑 | ✂️ | 视频裁剪、合并片段、音频滤镜（mute / video_black） |
| 时间轴标记 | ⏱️ | 视频时间点标记 |
| AI 对话 | 💬 | 手动填写多轮问答（用户 + AI） |
| Qwen | 🤖 | 阿里通义千问多模态 AI 对话（支持图片/视频附件） |
| Gemini | ✨ | Google Gemini 多模态 AI 对话（支持图片/视频附件） |
| Prompt 规则 | 📝 | 管理员预设 Prompt，测试员可编辑修改 |
| 预置媒体 | 🎯 | 管理员上传参考媒体，测试员仅播放 |
| Lyria 生成歌曲 | 🎵 | Google Lyria 自动歌曲生成 |

---

## 技术栈

| 层级 | 技术 |
|------|------|
| 前端 | Vue 3 + TypeScript + Vite + Tailwind CSS + Pinia |
| 后端 | FastAPI + Python 3.12 + SQLAlchemy (async) |
| 数据库 | SQLite（开发）/ MySQL / PostgreSQL（生产） |
| AI 服务 | Dashscope (Qwen) + Google GenAI (Gemini / Lyria) |
| 实时通信 | Socket.io (Python-SocketIO + ASGI) |
| 代理 | Caddy（静态文件 + API 反向代理 + 自动 HTTPS） |
| 容器 | Docker + Docker Compose |

---

## 项目结构

```
.
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI 入口 + lifespan + Socket.io ASGI 包装
│   │   ├── routers/             # API 路由
│   │   │   ├── auth.py          # 登录/注册/当前用户
│   │   │   ├── templates.py     # 模板 CRUD
│   │   │   ├── tasks.py         # 任务 CRUD + 发布广播
│   │   │   ├── zones.py         # 分区 CRUD
│   │   │   ├── submissions.py   # 提交记录 CRUD + 文件移动 + 字段同步
│   │   │   ├── upload.py        # 文件上传
│   │   │   ├── logs.py          # 接收前端日志批量上报
│   │   │   ├── ai.py            # Qwen AI 生成
│   │   │   ├── gemini.py        # Gemini AI 生成
│   │   │   ├── lyria.py         # Lyria 音乐生成
│   │   │   ├── stats.py         # 数据看板统计
│   │   │   └── users.py         # 人员管理
│   │   ├── models/models.py     # SQLAlchemy ORM 模型（User/Template/Zone/Task/Submission/File/FieldValue/AuditLog）
│   │   ├── schemas/             # Pydantic 请求/响应模型
│   │   │   ├── schemas.py       # 主 schema 集合
│   │   │   └── log.py           # 日志上报 schema
│   │   ├── core/
│   │   │   ├── config.py        # 应用配置（Pydantic Settings，自动读取 .env）
│   │   │   ├── database.py      # SQLAlchemy async engine + session
│   │   │   ├── security.py      # JWT + bcrypt 密码哈希
│   │   │   ├── socket.py        # Socket.io 实例 + 广播封装
│   │   │   └── logging.py       # 多路日志（彩色控制台 + 按天滚动文件）
│   │   ├── services/
│   │   │   ├── ai_service.py    # AI 任务状态管理 + Qwen/Gemini 调用封装
│   │   │   ├── ai_queue.py      # AI 生成排队系统（asyncio Queue + Semaphore）
│   │   │   └── submission_service.py  # 文件移动归档 + 视频处理 + 字段值同步
│   │   ├── lyria3/              # Google Lyria 音乐生成模块
│   │   ├── dependencies/auth.py # JWT 依赖 + 角色校验
│   │   └── utils/
│   │       ├── seed.py          # 数据库种子数据（默认账号）
│   │       └── video.py         # FFmpeg 视频处理（裁剪/合并/压缩/音频滤镜）
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── views/
│   │   │   ├── admin/           # 管理后台（模板/任务/结果/人员/分区）
│   │   │   │   ├── LayoutView.vue
│   │   │   │   ├── TemplatesView.vue
│   │   │   │   ├── TemplateEditView.vue
│   │   │   │   ├── TasksView.vue
│   │   │   │   ├── SubmissionsView.vue
│   │   │   │   ├── AllSubmissionsView.vue
│   │   │   │   ├── UsersView.vue
│   │   │   │   └── ZonesView.vue
│   │   │   ├── dashboard/       # 测试端（看板/任务大厅/测试页）
│   │   │   │   ├── LayoutView.vue
│   │   │   │   ├── DashboardView.vue
│   │   │   │   ├── TasksView.vue
│   │   │   │   └── TestView.vue
│   │   │   └── LoginView.vue
│   │   ├── components/
│   │   │   └── forms/
│   │   │       ├── fields/      # 14 种独立字段组件
│   │   │       ├── DynamicForm.vue   # 动态表单渲染器
│   │   │       └── FormDesigner.vue  # 可视化表单设计器
│   │   ├── api/
│   │   │   ├── client.ts        # Axios 实例（拦截器自动附加 JWT）
│   │   │   └── index.ts         # API 方法封装
│   │   ├── stores/              # Pinia Store
│   │   │   ├── auth.ts          # 认证状态 + 用户信息
│   │   │   ├── task.ts          # 任务数据
│   │   │   ├── template.ts      # 模板数据
│   │   │   ├── submission.ts    # 提交数据
│   │   │   └── zone.ts          # 分区数据
│   │   ├── shared/
│   │   │   ├── utils/logger.ts  # WebLogger（console + 内存缓冲 + 后端上报）
│   │   │   └── components/LogPanel.vue  # 实时日志面板
│   │   ├── composables/
│   │   │   ├── useAIChat.ts     # AI 对话状态管理
│   │   │   ├── useSocket.ts     # Socket.io 封装
│   │   │   ├── useTheme.ts      # 主题切换
│   │   │   └── useToast.ts      # Toast 通知
│   │   ├── router/index.ts      # 路由配置 + 导航守卫
│   │   └── types/index.ts       # TypeScript 类型定义
│   ├── package.json
│   └── Dockerfile
├── tests/                       # 测试文件
│   └── gemini-video/
│       ├── test_gemini_video.py
│       ├── test_e2e_upload_detection.py
│       └── test_queue_system.py
├── docker-compose.yml           # Docker Compose 配置
├── Caddyfile                    # Caddy 代理配置
├── Dockerfile.caddy             # Caddy 构建（含前端构建产物）
├── start_backend.py             # 后端启动脚本
├── .env.example                 # 环境变量模板
└── readme.md                    # 本文档
```

---

## 本地开发

### 环境要求

- Python 3.12+
- Node.js 18+
- Conda（推荐）

### 1. 配置环境变量

```bash
# 后端
cp .env.example backend/.env
```

编辑 `backend/.env`，填入必要的 API Key：

```bash
SECRET_KEY=your-secret-key
QWEN_API_KEY=sk-xxx
GEMINI_API_KEY=xxx
LYRIA_API_KEY=xxx
```

### 2. 启动后端

使用 Conda 环境（推荐）：

```bash
conda activate UWU
cd backend
pip install -r requirements.txt
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

后端运行在 `http://localhost:8000`，API 文档在 `http://localhost:8000/docs`。

启动时会自动：
- 创建数据库表（`SQLAlchemy metadata.create_all`）
- 插入种子用户（`seed_users`，见下方默认账号）
- 启动 AI Worker 协程（`start_all_workers`）

### 3. 启动前端

```bash
cd frontend
npm install
npm run dev
```

前端运行在 `http://localhost:5173`，已通过 Vite 代理自动转发 `/api` 和 `/uploads` 到后端。

### 4. 访问地址

| 场景 | 地址 |
|------|------|
| 前端 | `http://localhost:5173` |
| 后端 API | `http://localhost:8000` |
| API 文档 | `http://localhost:8000/docs` |
| 管理后台 | `http://localhost:5173/admin/templates` |
| 测试端 | `http://localhost:5173/dashboard` |

**默认账号：**

| 角色 | 邮箱 | 密码 |
|------|------|------|
| 管理员 | `admin@example.com` | `admin123` |
| 测试员 | `tester@example.com` | `tester123` |
| 观察员 | `viewer@example.com` | `viewer123` |

---

## Docker Compose 部署

### 1. 配置环境变量

```bash
cp .env.example .env
```

编辑 `.env`：

```bash
# 数据库（生产环境推荐 MySQL）
DATABASE_URL=mysql+asyncmy://user:password@host/dbname?charset=utf8mb4

# JWT 密钥（必须随机生成）
SECRET_KEY=$(openssl rand -hex 32)

# 跨域来源
CORS_ORIGINS=https://your-domain.com

# AI 服务（可选）
QWEN_API_KEY=sk-xxx
QWEN_ENABLE=true
GEMINI_API_KEY=xxx
GEMINI_ENABLE=true
LYRIA_API_KEY=xxx
LYRIA_ENABLE=true
```

### 2. 启动服务

```bash
docker compose up --build -d
```

### 3. 访问

- 主入口：`http://your-domain.com`
- 无证书入口：`http://your-domain.com:8443`（无 HTTPS 证书警告）

### 常用运维命令

```bash
# 更新全部
docker compose down && docker compose up --build -d

# 只更新后端
docker compose up --build -d backend

# 查看日志
docker compose logs -f backend
docker compose logs -f caddy

# 重启服务
docker compose restart backend
```

---

## 环境变量说明

| 变量 | 必填 | 默认值 | 说明 |
|------|------|--------|------|
| `DATABASE_URL` | 是 | `sqlite+aiosqlite:///./dev.db` | 数据库连接字符串 |
| `SECRET_KEY` | 是 | `your-secret-key-change-in-production` | JWT 签名密钥，生产环境必须随机生成 |
| `CORS_ORIGINS` | 否 | `http://localhost:5173` | 允许的跨域来源，逗号分隔 |
| `UPLOAD_DIR` | 否 | `backend/uploads` | 上传文件存储目录（自动转为绝对路径） |
| `MAX_FILE_SIZE` | 否 | `314572800` | 最大上传大小（字节），默认 300MB |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | 否 | `10080` | JWT Token 有效期（分钟），默认 7 天 |
| `QWEN_API_KEY` | 否 | — | 阿里云 Dashscope API Key |
| `QWEN_ENABLE` | 否 | `false` | 是否启用 Qwen |
| `QWEN_MODEL` | 否 | `qwen-vl-plus` | Qwen 模型名称 |
| `QWEN_MAX_TOKENS` | 否 | `1500` | Qwen 最大生成 token 数 |
| `GEMINI_API_KEY` | 否 | — | Google Gemini API Key |
| `GEMINI_ENABLE` | 否 | `false` | 是否启用 Gemini |
| `GEMINI_MODEL` | 否 | `gemini-2.0-flash` | Gemini 模型名称 |
| `LYRIA_API_KEY` | 否 | — | Google AI Studio API Key |
| `LYRIA_ENABLE` | 否 | `false` | 是否启用 Lyria |

### 数据库连接字符串示例

| 数据库 | 连接字符串 |
|--------|-----------|
| SQLite | `sqlite+aiosqlite:///./dev.db` |
| MySQL | `mysql+asyncmy://user:pass@host/db?charset=utf8mb4` |
| PostgreSQL | `postgresql+asyncpg://user:pass@host/db` |

---

## 核心运行机制

### 1. FastAPI 生命周期（lifespan）

```python
startup:
  1. init_db()          → 创建所有数据库表
  2. seed_users()       → 插入默认种子用户（admin/tester/viewer）
  3. start_all_workers() → 启动 AI Worker 协程（gemini/qwen/lyria）

shutdown:
  1. stop_all_workers() → 优雅停止所有 AI Worker（超时 30s）
```

### 2. AI 排队系统

每个 AI Provider 拥有独立的 `asyncio.Queue` 和 `asyncio.Semaphore`：

- **并发控制**：每个 Provider 同时只处理 1 个任务（避免 API 限流）
- **队列类型**：FIFO（先进先出）
- **任务状态**：`pending` → `queued` → `processing` → `completed`/`failed`
- **存储方式**：内存字典 `_jobs`（生产环境建议替换为 Redis）

### 3. 文件上传与存储

#### 存储结构

文件按**用途**和**媒体类型**分层存储：

```
backend/uploads/
├── uploads/                   # 原始上传文件（用户首次上传）
│   ├── video/{user_id}/
│   ├── audio/{user_id}/
│   ├── image/{user_id}/
│   └── other/{user_id}/
├── drafts/                    # 草稿阶段文件
│   └── {media_type}/{zone_dir}/{submission_id}/
└── results/                   # 正式提交结果
    ├── video/{zone_dir}/{submission_id}/
    │   └── edited/            # 视频剪辑处理后的文件（edited.mp4）
    ├── audio/{zone_dir}/{submission_id}/
    ├── image/{zone_dir}/{submission_id}/
    └── other/{zone_dir}/{submission_id}/
```

#### 文件归档流程

1. 用户上传 → `uploads/{media_type}/{user_id}/{filename}`
2. 保存草稿 → `submission_service.move_files_to_submission_dir()` 移动到 `drafts/`
3. 提交表单 → 移动到 `results/`
4. 触发 `process_video_editor_fields()` → FFmpeg 处理视频剪辑字段

### 4. 视频剪辑处理流程

```
用户上传视频
    ↓
保存草稿/提交时归档到 submission 目录
    ↓
process_video_editor()
    ├── trim_segment()   → 按 segments 裁剪片段（H.264/AAC 编码）
    ├── concat_segments() → 合并多个片段（FFmpeg concat demuxer）
    ├── apply_audio_filter() → 音频处理（keep/mute/video_black）
    └── 输出 → {purpose}/video/{zone}/{submission_id}/edited/edited.mp4
```

### 5. 多模态 AI 调用

**Qwen**：直接通过 Dashscope `MultiModalConversation.call()` 调用，附件转为 base64 data URI。

**Gemini**：
1. 支持可选关联同表单中的 Prompt 规则字段（多个 Prompt 时可手动选择关联哪一个，也可选择不关联）
2. 每个 Gemini 字段独立保存关联选择，不同 Gemini 可关联不同 Prompt
3. 视频附件先经 FFmpeg 压缩（480p/2fps/单声道）
4. 通过 `client.files.upload()` 上传到 Google 服务端
5. 等待服务端处理完成（轮询，最多 120 秒）
6. 调用 `generate_content()` 获取结果，关联的 Prompt 作为 `system_prompt` 传入

**Lyria**：调用 `generate_music()` 生成歌曲，输出保存到上传目录。

### 6. Socket.io 实时事件

| 事件 | 方向 | 触发条件 | 前端响应 |
|------|------|----------|----------|
| `task:published` | 服务端 → 客户端 | 任务状态从 draft 变为 published | Toast 通知："新任务发布：xxx" |
| `submission:updated` | 服务端 → 客户端 | 提交状态变为 submitted | Toast 通知："收到新提交（任务 #xxx）" |

### 7. 权限与导航守卫

```
router.beforeEach:
  1. 页面刷新后自动恢复登录状态（localStorage token → /api/auth/me）
  2. 未登录用户拦截到 /login
  3. 根路由 / 按角色智能跳转（admin → /admin/templates, 其他 → /dashboard）
  4. 角色校验：无权限重定向到 /dashboard

后端依赖：
  - get_current_user    → 解析 JWT，获取当前用户
  - require_role("admin") → 校验角色，返回 403
```

### 8. 草稿与提交机制

- 每个用户每个任务只有**一份草稿**（status = draft）
- 表单修改后 **2 秒防抖自动保存**
- 不可重复任务：阻止同一用户的多次 `submitted` 状态提交
- 已提交（submitted）记录不能再修改（除非改回 draft）
- 提交时通过 Socket.io 广播通知所有在线管理员

---

## API 接口概览

| 路径 | 方法 | 说明 | 权限 |
|------|------|------|------|
| `/api/auth/login` | POST | 登录，返回 JWT | 公开 |
| `/api/auth/register` | POST | 注册，默认角色 tester | 公开 |
| `/api/auth/me` | GET | 当前用户信息 | 登录用户 |
| `/api/templates` | GET/POST | 模板列表 / 创建模板 | 登录 / Admin |
| `/api/templates/{id}` | GET/PUT/DELETE | 模板详情 / 更新 / 删除 | 登录 / Admin |
| `/api/tasks` | GET/POST | 任务列表 / 创建任务 | 登录 / Admin |
| `/api/tasks/{id}` | GET/PUT/DELETE | 任务详情 / 更新 / 删除 | 登录 / Admin |
| `/api/zones` | GET/POST/PUT/DELETE | 分区 CRUD | Admin |
| `/api/zones/{id}/tasks` | GET | 分区下的任务列表 | 登录用户 |
| `/api/submissions` | GET/POST | 提交列表 / 创建提交 | 登录用户 |
| `/api/submissions/{id}` | PUT/DELETE | 更新提交 / 删除提交 | 本人 / Admin |
| `/api/submissions/task/{id}/mine` | GET | 获取当前用户在指定任务的草稿 | 登录用户 |
| `/api/upload` | POST | 文件上传（音频/视频/图片） | 登录用户 |
| `/api/ai/generate` | POST | Qwen AI 生成（进入排队） | 登录用户 |
| `/api/ai/status/{job_id}` | GET | 查询 Qwen 生成状态 | 登录用户 |
| `/api/gemini/generate` | POST | Gemini AI 生成（进入排队） | 登录用户 |
| `/api/gemini/status/{job_id}` | GET | 查询 Gemini 生成状态 | 登录用户 |
| `/api/lyria/generate` | POST | Lyria 音乐生成（进入排队） | 登录用户 |
| `/api/lyria/status/{job_id}` | GET | 查询 Lyria 生成状态 | 登录用户 |
| `/api/stats/dashboard` | GET | 数据看板统计 | 登录用户 |
| `/api/users` | GET/POST | 人员列表 / 创建 | Admin |
| `/api/users/{id}` | DELETE | 删除用户 | 仅超级管理员（ID=1） |
| `/api/logs/batch` | POST | 接收前端日志批量上报 | 登录用户 |

---

## 表单字段数据格式

### AI 对话字段（手动）

```json
[
  { "user": "问题1", "ai": "回答1" },
  { "user": "问题2", "ai": "回答2" }
]
```

### Prompt 规则字段

```json
"管理员预设的 Prompt 内容（测试员可编辑修改）"
```

每个 Gemini / Qwen 字段在 `formData` 中额外保存关联选择：`formData[{fieldKey}_prompt]` = 关联的 Prompt 字段 key（空字符串表示不关联）。

### Gemini / Qwen 字段

```json
{
  "prompt": "用户输入的问题",
  "response": "AI 回复内容",
  "model": "gemini-2.0-flash"
}
```

### Lyria 生成字段

```json
{
  "song_name": "歌曲名",
  "model": "lyria-3-pro",
  "output_format": "MP3",
  "prompt": "生成提示词"
}
```

### 视频剪辑字段

```json
{
  "video": {
    "url": "/uploads/results/video/default/123/xxx.mp4",
    "filename": "xxx.mp4",
    "type": "video/mp4"
  },
  "segments": [
    { "start": 0, "end": 15.5 },
    { "start": 30, "end": 45 }
  ],
  "audio_mode": "keep"
}
```

---

## 常见问题

### 如何局域网访问？

1. 后端启动时加 `--host 0.0.0.0`
2. 将局域网 IP 加入 `backend/.env` 的 `CORS_ORIGINS`：
   ```bash
   CORS_ORIGINS=http://localhost:5173,http://192.168.x.x:5173
   ```
3. 前端通过 `http://192.168.x.x:5173` 访问

### 数据库表结构变更后报错？

开发环境最简单的方法是删除旧数据库让 SQLAlchemy 自动重建：

```bash
rm backend/dev.db
# 重启后端即可自动重建表结构和 seed 数据
```

生产环境应使用 Alembic 迁移。

### 上传文件存储路径迁移

如需将 `uploads/` 迁移到更大磁盘：

```bash
mkdir -p /www/shawfee-uploads
mv backend/uploads/* /www/shawfee-uploads/
ln -s /www/shawfee-uploads backend/uploads
```

### AI Worker 卡住或任务长时间不执行？

检查后端日志中 AI Worker 是否正常启动。重启后端会重新初始化所有 Worker：

```bash
# 本地
Ctrl+C 后重新运行 uvicorn

# Docker
docker compose restart backend
```

---

## License

MIT
