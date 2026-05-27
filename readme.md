
---

## 项目结构

```
├── backend/                      # FastAPI 后端服务
│   ├── app/
│   │   ├── main.py               # FastAPI 入口 + Socket.io ASGI 包装
│   │   ├── core/
│   │   │   ├── config.py         # Pydantic Settings 配置管理
│   │   │   ├── database.py       # SQLAlchemy 异步引擎 + Base
│   │   │   ├── security.py       # JWT 签发与校验（python-jose）+ 密码哈希（bcrypt）
│   │   │   └── socket.py         # Socket.io 服务端单例
│   │   ├── routers/              # REST API 路由
│   │   │   ├── auth.py           # 认证 API（登录 / 注册 / 获取当前用户）
│   │   │   ├── users.py          # 用户管理 API（列表 / 创建，仅管理员）
│   │   │   ├── templates.py      # 模板 CRUD API
│   │   │   ├── tasks.py          # 任务 CRUD + 发布/关闭 API
│   │   │   ├── submissions.py    # 提交记录 API
│   │   │   ├── upload.py         # 文件上传 API
│   │   │   ├── ai.py             # AI 生成接口（Qwen/通义千问）
│   │   │   ├── lyria.py          # Lyria 音乐生成接口
│   │   │   └── stats.py          # 数据统计 API
│   │   ├── lyria3/               # Google Lyria 音乐生成模块
│   │   │   ├── __init__.py
│   │   │   ├── generate.py       # Lyria 音乐生成
│   │   │   └── analyze.py        # Gemini 音频分析
│   │   ├── models/
│   │   │   └── models.py         # SQLAlchemy ORM 模型
│   │   ├── schemas/
│   │   │   └── schemas.py        # Pydantic 请求/响应模型
│   │   ├── dependencies/
│   │   │   └── auth.py           # FastAPI Depends 认证依赖
│   │   └── utils/
│   │       └── seed.py           # 默认用户种子数据
│   ├── dev.db                    # SQLite 数据库文件
│   ├── requirements.txt          # Python 依赖
│   └── Dockerfile                # 后端容器镜像
│
├── frontend/                     # Vue 3 前端
│   ├── src/
│   │   ├── main.ts               # Vue 应用入口（Pinia + Router）
│   │   ├── App.vue               # 根组件
│   │   ├── vite-env.d.ts         # Vue 单文件组件类型声明
│   │   ├── router/
│   │   │   └── index.ts          # Vue Router + 导航守卫
│   │   ├── views/
│   │   │   ├── LoginView.vue     # 登录页
│   │   │   ├── dashboard/        # 测试员/Viewer 前台
│   │   │   │   ├── LayoutView.vue
│   │   │   │   ├── DashboardView.vue
│   │   │   │   ├── TasksView.vue
│   │   │   │   └── TestView.vue
│   │   │   └── admin/            # 管理员后台
│   │   │       ├── LayoutView.vue
│   │   │       ├── TemplatesView.vue
│   │   │       ├── TemplateEditView.vue
│   │   │       ├── TasksView.vue
│   │   │       ├── SubmissionsView.vue
│   │   │       ├── AllSubmissionsView.vue
│   │   │       └── UsersView.vue           # 人员管理（新增/查看/删除用户）
│   │   ├── components/
│   │   │   ├── ui/
│   │   │   │   └── ToastContainer.vue  # Toast 通知列表
│   │   │   └── forms/
│   │   │       ├── DynamicForm.vue       # JSON Schema → Vue 表单渲染器
│   │   │       ├── FormDesigner.vue      # 可视化模板设计器
│   │   │       └── fields/
│   │   │           ├── FileUploadField.vue
│   │   │           ├── PresetMediaField.vue    # 预置媒体字段（管理员上传，测试员直接播放）
│   │   │           ├── PromptPreviewField.vue
│   │   │           ├── ChatField.vue           # AI 对话字段（多轮问答）
│   │   │           ├── FileUploadField.vue
│   │   │           ├── LyriaField.vue          # Lyria 音乐生成字段
│   │   │           ├── PresetMediaField.vue    # 预置媒体字段（管理员上传，测试员直接播放）
│   │   │           ├── PromptPreviewField.vue
│   │   │           ├── QwenField.vue           # Qwen 字段
│   │   │           ├── RatingField.vue
│   │   │           ├── SelectField.vue
│   │   │           ├── TextField.vue
│   │   │           ├── TextareaField.vue
│   │   │           └── TimelineField.vue
│   │   ├── api/
│   │   │   ├── client.ts         # Axios 实例（baseURL + Token 拦截器）
│   │   │   └── index.ts          # 各模块 API 封装
│   │   ├── stores/
│   │   │   └── auth.ts           # Pinia 认证状态管理
│   │   ├── socket/
│   │   │   └── index.ts          # Socket.io 客户端单例
│   │   ├── composables/
│   │   │   ├── useSocket.ts      # Socket.io Vue Composable
│   │   │   ├── useToast.ts       # Toast 状态管理
│   │   │   └── useTheme.ts       # 主题切换（4套配色）
│   │   ├── types/
│   │   │   └── index.ts          # TypeScript 类型定义
│   │   └── utils/
│   │       └── format.ts         # 工具函数：formatDate / formatFileSize / exportToCSV
│   ├── vite.config.ts            # Vite 配置（代理 / 别名 / 构建）
│   └── tailwind.config.js        # Tailwind 配色配置
│
├── start_backend.py            # 后端启动诊断脚本（预检查 + 自动启动）
├── .env.example                  # 环境变量模板
├── .gitignore                    # 排除规则
├── docker-compose.yml            # Docker Compose：backend + Caddy
├── Caddyfile                     # Caddy 反向代理 + 静态文件配置
├── Dockerfile.caddy              # Caddy 容器镜像
└── readme.md                     # 本文件
```

---

## 数据库模型说明

```
User (1) ───< TestTemplate (N)   谁创建了哪个模板
User (1) ───< TestTask (N)       谁发布了哪个任务
User (1) ───< Submission (N)     谁提交了哪份结果
TestTask (1) ───< Submission (N) 一个任务下有多少份提交
Submission (1) ───< SubmissionFile (N) 一份提交附带了哪些文件
```

| 表 | 做什么 |
|----|--------|
| `users` | 用户账号，role 字段区分 admin/tester/viewer |
| `test_templates` | 测试表单模板。`schema`（JSON）存表单结构，`ui_schema`（JSON）存渲染方式。支持版本管理（修改后自动创建新版本） |
| `test_tasks` | 测试任务实例。关联一个模板，记录发布状态、指派范围、`repeatable`（是否可重复提交）、截止时间 |
| `submissions` | 测试员的提交记录。`data`（JSON）存动态表单数据，`status` 区分 draft/submitted |
| `submission_files` | 上传的文件。`url` 是访问路径，`type` 是 MIME 类型 |
| `audit_logs` | 审计日志。记录模板创建、任务发布、AI 生成请求等关键操作 |

---

## 权限模型

| 功能 | Admin | Tester | Viewer |
|------|-------|--------|--------|
| 创建/编辑模板 | ✅ | ❌ | ❌ |
| 发布/关闭任务 | ✅ | ❌ | ❌ |
| 执行测试任务 | ✅ | ✅ | ❌ |
| 查看所有提交 | ✅ | ❌ | ✅ |
| 导出 CSV | ✅ | ❌ | ✅ |
| 查看数据看板 | ✅ | ❌ | ✅ |

权限检查在三层实现：
- **路由层**：Vue Router 导航守卫拦截页面访问。`/admin/*` 仅 Admin 可进（Viewer 可进 submissions）
- **后端 API 层**：FastAPI `Depends(get_current_user)` 拦截所有 API 请求，即使绕过前端直接请求后端 API，也会鉴权失败
- **前端组件层**：Layout 组件通过 `useAuthStore()` 在客户端校验角色权限，未授权自动跳转

---

## 配色方案

清新天青 + 薄荷绿主题，支持 4 套主题色一键切换：

| 用途 | 色值 |
|------|------|
| 页面背景 | `#F8FAFC`（极浅灰蓝） |
| 卡片背景 | `#FFFFFF` |
| 主色调 | `#0EA5E9`（天青） |
| 强调色 | `#34D399`（薄荷绿） |
| 点缀色 | `#FB923C`（暖橙，仅重要按钮） |
| 主文字 | `#1E293B` |
| 次要文字 | `#64748B` |

**主题切换**：管理后台左下角提供 4 色主题切换（天蓝 / 翠绿 / 紫罗兰 / 暖橙），通过 CSS 变量实时切换，偏好保存在 localStorage。

---

## 架构说明

本项目采用**前后端分离**架构：

### 前端（Frontend）
- **技术栈**：Vue 3 + TypeScript + Vite + Tailwind CSS
- **职责**：页面渲染、UI 组件、路由、状态管理
- **数据获取**：通过 Axios (`frontend/src/api/`) 调用后端 REST API
- **认证**：JWT Token 存储在 localStorage，Axios 拦截器自动附加 Authorization 头

### 后端（Backend）
- **技术栈**：FastAPI + Python 3.11 + SQLAlchemy (async) + SQLite
- **职责**：REST API、数据库操作、文件上传、认证、Socket.io 实时推送
- **API 地址**：`http://localhost:8000`

```
┌─────────────┐      HTTP/REST API      ┌─────────────┐
│   前端      │  ←──────────────────→  │   后端      │
│   Vue 3     │    (Axios / Socket.io) │   FastAPI   │
│  Vite dev   │                         │  Uvicorn    │
│   :5173     │                         │   :8000     │
└─────────────┘                         └─────────────┘
                                               │
                                               ▼
                                        ┌─────────────┐
│   SQLite    │
│ (aiosqlite) │
└─────────────┘
```

**生产部署**（Docker）：
```
用户 → Caddy (:80/:443) → /api/* → FastAPI (:8000)
                          → /*    → 前端静态文件
```

---

## 变更日志

### 2026-05-27 — Lyria 音乐生成 + AI 对话 + 结果展示优化

**Lyria 音乐生成（🎵 Google AI Music）**：
- 后端新建 `lyria3/` 模块：封装 `google-genai` 调用 `lyria-3-pro-preview` 模型
- 后端新增 `lyria.py` 路由：`POST /api/lyria/generate` + `GET /api/lyria/status/{job_id}`，异步任务模式
- 前端新建 `LyriaField.vue`：复合字段组件，包含歌名、模型选择、输出格式、提示词输入
- 前端表单中直接嵌入「开始生成」按钮，调用后端 API 生成音乐，轮询获取结果
- 生成完成后可直接播放音频、下载 MP3、查看歌词/描述文本
- FormDesigner 字段库新增「🎵 Lyria 生成歌曲」快捷入口，一键添加完整表单

**AI 对话字段（💬 多轮问答）**：
- 前端新建 `ChatField.vue`：两行一组（用户 + AI），支持动态添加/删除对话组
- FormDesigner 字段库新增「💬 AI 对话」入口
- 数据格式：`[{ user: "问题", ai: "回答" }]`

**结果展示页全面优化**：
- `AllSubmissionsView.vue` 重写详情弹窗，所有字段按类型友好展示：
  - Lyria → 歌名/模型/格式/提示词卡片 + 音频播放器
  - AI 对话 → 对话卡片（用户 + AI）
  - AI 分析（Qwen）→ AI 分析标签 + 模型 + response 摘要
  - 评分 → 星级 ★★★☆☆
  - 普通对象 → 键值对卡片（不再显示 JSON）
  - 文件 → 播放器/图片/下载链接

**Qwen 字段优化**：
- `QwenField.vue` 不再保存完整的 `prompt/response/model` 原始数据到数据库
- 提交时只保存 `{ done: true }` 标记，避免结果页冗长
- 界面仍保留对话气泡展示，不影响使用体验

**路由与认证优化**：
- `router/index.ts`：根路由 `/` 按角色智能跳转（管理员 → `/admin/templates`，测试员 → `/dashboard`）
- `auth.ts`：登出时调用 `localStorage.clear()` 彻底清理缓存

---

### 2026-05-26 — UI 改版与功能增强

**网站更名**：
- 项目名从"AI Music Test Platform"统一更名为"Shawfee"
- 涉及 `index.html`、`LoginView.vue`、`dashboard/LayoutView.vue`、`main.py`、`start_backend.py`、`.env.example`

**登录页改版**：
- `LoginView.vue` 全新浅蓝渐变登录界面：白浅蓝渐变背景 + 10 个浮动方块动画（从底部升起旋转）+ 毛玻璃卡片 + 浮动标签输入框 + 天蓝色登录按钮

**主题切换**：
- `tailwind.config.js` / `style.css`：`primary` 颜色改用 CSS 变量，支持 4 套主题（蓝/绿/紫/橙）
- `useTheme.ts`：主题状态管理，localStorage 持久化
- `admin/LayoutView.vue` 左下角添加主题切换圆点

**人员管理**：
- 后端新增 `users.py`：管理员可列出全部用户、创建新用户（测试员/观察员/管理员）、删除用户
- 前端新增 `UsersView.vue`：用户列表表格 + 新增弹窗 + 删除操作
- `LayoutView.vue` 导航"测试者管理"改名为"人员管理"
- **删除权限**：仅超级管理员（ID=4 / 筱绯QWQ）可删除人员，后端 `require_super_admin` 校验，前端按钮按用户 ID 显隐

**预置媒体（字段级）**：
- `FormDesigner.vue` 字段库新增"🎯 预置媒体"字段类型，可拖到画布任意位置
- `PresetMediaField.vue` 新建组件：管理员在设计时上传音频/视频，测试员端直接播放（不可上传）
- 画布内点击预置媒体字段即可上传/移除文件，属性面板也支持上传管理

**测试结果优化**：
- "全部提交"改名为"测试结果"，弹窗支持直接预览视频/音频/图片
- `AllSubmissionsView.vue` 详情弹窗遍历表单 data，文件字段直接渲染播放器，文本直接显示

**Qwen 多模态对话（🤖 AI 字段大改版）**：
- `QwenField.vue` 全新对话气泡 UI：用户消息在右（蓝色气泡），AI 回复在左（灰色气泡 + 🤖 头像）
- **同表单文件引用**：Qwen 字段自动检测表单中已上传的视频/图片/预置媒体，以勾选框形式展示在对话框上方，勾选后文件会作为附件一起传给模型
- **手动附件上传**：输入框左侧回形针按钮，可额外上传图片/视频作为附件
- 后端 `ai.py` 改用 `MultiModalConversation`，支持图片/视频 base64 传参，模型切换为 `qwen-vl-plus`
- `upload.py` 增加图片类型支持（jpeg/png/gif/webp/bmp）

**交互优化**：
- `FileUploadField.vue`：音频改用原生 `<audio>` 控件，视频增加 `max-h-96` 尺寸限制
- `TestView.vue`：保存草稿按钮添加"保存成功~"绿色反馈动画（持续 3 秒）
- 退出登录后自动跳转回登录页（`dashboard/LayoutView.vue` + `admin/LayoutView.vue`）
- 数据看板隐藏"模板数"卡片（非 admin 角色）
- 提交状态显示中文（草稿 / 已提交）
- `submit()` 流程修复：草稿保存失败时不再静默跳过，会提示"保存失败，无法提交"

---

### 2026-05-25 — 功能完善与修复（P0/P1）

**新增功能**：
- **发布任务弹窗**：`admin/TasksView.vue` 增加对话框，支持选择模板、填写标题/描述，一键发布任务
- **任务完成方式**：发布任务时可选择"单次完成"（每人只能提交一次）或"可重复完成"（允许多次提交）
- **任务大厅提交状态**：`dashboard/TasksView.vue` 显示"已完成"/"待完成"标签，已提交任务按钮变为"查看结果"或"再次测试"
- **Toast 实时通知**：新建 `useToast.ts` + `ToastContainer.vue`，Admin/Dashboard 布局监听 Socket.io 事件，收到新任务/新提交时自动弹出通知
- **模板/任务删除**：`TemplatesView.vue` / `TasksView.vue` 操作列增加删除按钮，带确认对话框
- **Viewer 权限修复**：`/admin/submissions` 路由允许 admin + viewer 访问，Dashboard 导航增加"全部提交"入口
- **Dashboard 对接 Stats API**：前端调用 `/api/stats/dashboard` 获取聚合统计数据，替代前端自行组装
- **Qwen 字段**：新建 `QwenField.vue`，在表单设计器中添加"🤖 Qwen"字段，支持输入 Prompt 调用通义千问并显示结果
- **音频波形预览**：`FileUploadField.vue` 用 wavesurfer.js 替换原生 `<audio>`，显示波形 + 播放控制 + 时间
- **真实上传进度条**：`api/index.ts` 添加 Axios `onUploadProgress`，前端显示真实上传百分比
- **后端异步文件写入**：`upload.py` 用 `asyncio.to_thread()` 执行文件写入，避免阻塞 FastAPI 事件循环
- **启动诊断脚本**：新建 `start_backend.py`，启动前自动检查依赖/数据库/环境变量，有错误直接给出修复命令

**修复**：
- **数据库 eager load 修复**：`tasks.py` / `stats.py` 查询添加 `selectinload`，修复 SQLAlchemy 异步懒加载异常导致的 500 错误
- **提交路由修复**：`submissions.py` 根据任务 `repeatable` 字段决定是否阻止重复提交；`get_my_submission` 返回最新提交
- **编译修复**：补全 `DashboardStats` 类型导入，新增 `vite-env.d.ts` 声明 Vue 组件类型
- **布尔开关移除**：从表单设计器移除"布尔开关"字段类型

**工程化**：
- **pycache 清理**：删除所有 `__pycache__` 和 `.pyc`，`Dockerfile` 添加 `PYTHONDONTWRITEBYTECODE=1`
- **env 合并**：前端 `.env.development` + `.env.production` 合并为单个 `.env`
- **新增 `.env.example`**：前后端所有环境变量模板，带注释说明
- **新增 `.gitignore`**：排除 `__pycache__`、`.env`、`node_modules`、`uploads` 等
- **依赖调整**：移除已停止维护的 `passlib`，改用原生 `bcrypt`（兼容性修复）
- **requirements.txt**：新增 `dashscope>=1.20.0`（Qwen API 调用）

### 2026-05-25 — 全面技术栈重构（Vue + FastAPI）

**架构变更**：从 Next.js + Express.js 全栈拆分为 Vue 3 前端 + FastAPI 后端。

**前端（Vue 3 + Vite）**：
- 新建 `frontend/` 目录，Vue 3 + Vite + TypeScript + Tailwind CSS
- `frontend/src/views/` —— 页面级 Vue 组件（替代 Next.js App Router）
- `frontend/src/router/index.ts` —— Vue Router + 导航守卫（替代 Next.js 路由 + middleware.ts）
- `frontend/src/stores/auth.ts` —— Pinia 状态管理（替代 React Context / localStorage 直接操作）
- `frontend/src/api/` —— Axios 客户端（替代 fetch / lib/api.ts）
- `frontend/src/composables/useSocket.ts` —— Vue Composable（替代 React Hook）
- `frontend/src/components/forms/*.vue` —— Vue 表单组件（替代 React 组件）

**后端（FastAPI + Python）**：
- 新建 `backend/` 目录，FastAPI + SQLAlchemy (async) + python-jose JWT
- `backend/app/routers/*.py` —— FastAPI Router（替代 Express routes/*.ts）
- `backend/app/models/models.py` —— SQLAlchemy ORM（替代 Prisma schema）
- `backend/app/schemas/schemas.py` —— Pydantic 模型（替代 TypeScript 类型）
- `backend/app/dependencies/auth.py` —— FastAPI Depends（替代 Express JWT 中间件）
- `backend/app/core/socket.py` —— python-socketio（替代 Socket.io JS 服务端）
- 数据库：Prisma → SQLAlchemy + aiosqlite，异步操作

**部署**：
- 新增 `docker-compose.yml` + `Caddyfile` + `Dockerfile.caddy`
- 生产环境：Caddy 反向代理（前端静态文件 + API 路由）
- 开发端口：前端 5173、后端 8000

### 2025-05-22 — 前后端分离重构（Next.js + Express）

**架构变更**：从 Next.js 全栈（Server Actions）拆分为前后端分离架构。

**后端（Express.js）**：
- 新建 `backend/` 目录，包含 Express 服务器 + Prisma + JWT 认证
- `backend/src/routes/{auth,templates,tasks,submissions,upload}.ts` —— REST API 路由
- `backend/src/middleware/auth.ts` —— JWT 认证中间件
- 数据库从根目录迁移至 `backend/prisma/`

**前端（Next.js）**：
- 移除 `server/actions/`、`lib/prisma.ts`、`lib/auth.ts`、`app/api/`
- 所有页面改为客户端组件（`"use client"`），通过 `lib/api.ts` HTTP 客户端调用后端
- 认证从 NextAuth.js 改为 JWT（localStorage + Cookie）
- `middleware.ts` 重写为 JWT Cookie 验证

### 2025-05-22 — 表单设计器稳定性修复

**问题**：字段库中的字段无法添加到画布，且存在 React 渲染期状态更新警告。

**修复内容**：
- `components/forms/FormDesigner.tsx`：重构 `addField` 逻辑，使用函数式 `setFields` 并在其回调内触发 `onChange`，消除对 `fields` 闭包变量的依赖，避免状态不同步
- `components/forms/FormDesigner.tsx` / `app/admin/templates/[id]/edit/page.tsx`：将 `crypto.randomUUID()` 替换为兼容回退的 `generateId()`，解决部分浏览器/环境下 ID 生成失败导致点击无响应的问题
- 移除导致无限循环和"渲染期更新"警告的 `useEffect` 同步逻辑；编辑页面通过 `isLoading` 保护确保 `FormDesigner` 仅在数据加载完成后挂载，`useState(initialFields)` 即可正确初始化

---

## 本地开发

### 前置依赖
- Node.js 20+
- Python 3.11+

### 1. 安装依赖

**前端**
```bash
cd frontend
npm install
```

**后端（venv）**
```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

**后端（conda）**
```bash
conda create -n uwu python=3.11
conda activate uwu
pip install -r backend/requirements.txt
```

### 2. 数据库初始化

数据库已包含在 `backend/dev.db`，首次启动会自动创建表并插入默认用户：

```bash
cd backend
uvicorn app.main:app --reload
```

默认账号：
- 管理员：`admin@example.com` / `admin123`
- 测试员：`tester@example.com` / `tester123`

### 3. 配置环境变量

**后端** `backend/.env`
```
DATABASE_URL=sqlite+aiosqlite:///./dev.db
SECRET_KEY=your-secret-key-change-in-production
CORS_ORIGINS=http://localhost:5173
UPLOAD_DIR=uploads

# Qwen AI 配置（可选，用于 AI 对话字段）
QWEN_ENABLE=false
QWEN_API_KEY=your-qwen-api-key
QWEN_MODEL=qwen-vl-plus
QWEN_MAX_TOKENS=1500

 # Lyria (Google AI Music) 配置
LYRIA_API_KEY=your-lyria-api-key-here
LYRIA_ENABLE=false
```

前端开发时通过 Vite 代理转发 API 请求，无需额外环境变量。

**Qwen/通义千问配置说明**

如需在表单中使用"Qwen"字段，需要：
1. 在 [阿里云 Dashscope](https://dashscope.aliyun.com/) 申请 API Key
2. 将 `QWEN_ENABLE` 设为 `true`，填入 `QWEN_API_KEY`
3. 后端必须能访问 `dashscope.aliyuncs.com`（若遇 SSL 错误，检查代理/VPN）

**支持的模型**：
- `qwen-vl-plus`（默认，支持图片理解）
- `qwen2-vl-instruct`（更强视觉能力）
- `qwen-turbo`（纯文本，不推荐使用）

**多模态功能**：
- Qwen 字段支持引用同表单中已上传的视频/图片/预置媒体（勾选框选择）
- 支持手动上传图片/视频作为附件
- 后端会自动将本地文件转为 base64 传给 Dashscope，无需公网 URL

**Lyria 配置说明**

如需在表单中使用"Lyria 生成歌曲"字段，需要：
1. 在 [Google AI Studio](https://aistudio.google.com/) 申请 API Key
2. 将 `LYRIA_ENABLE` 设为 `true`，填入 `LYRIA_API_KEY`
3. 后端必须能访问 Google API（若遇连接错误，检查代理/VPN）

**支持的模型**：
- `lyria-3-pro-preview`（默认，生成完整歌曲含人声）
- `lyria-3-clip-preview`（生成短片段）

如果不需要 AI 功能，保持 `QWEN_ENABLE=false` / `LYRIA_ENABLE=false` 即可，其他功能不受影响。

### 4. 启动开发服务器

**使用启动诊断脚本（推荐）**
```bash
python start_backend.py
```
脚本会自动检查依赖、数据库表结构、环境变量，发现问题直接给出修复命令，检查通过后自动启动 uvicorn。

**手动启动**
```bash
cd backend
uvicorn app.main:app --reload
```

**前端（端口 5173）**
```bash
cd frontend
npm run dev
```

**访问地址**
- 前端：`http://localhost:5173`
- 后端 API：`http://localhost:8000`
- 后端文档：`http://localhost:8000/docs`（FastAPI 自动生成的 Swagger UI）

### 5. 开发调试与重启

**修改代码后是否需要重启？**

| 修改位置 | 是否需要重启 | 说明 |
|----------|-------------|------|
| 前端 Vue/TS/CSS | 否 | Vite HMR 热更新，保存即生效 |
| 后端 Python 路由/模型/配置 | **是** | 终端按 `Ctrl+C` 停止 uvicorn，重新执行 `uvicorn app.main:app --reload` |
| 后端 `.env` 环境变量 | **是** | 环境变量在启动时加载，修改后必须重启 |
| 数据库 Schema（`models.py`） | **是** | 需重启后端，已有数据不会自动迁移 |

**快速重启后端**
```bash
cd backend
# 停止当前 uvicorn（Ctrl+C）后重新启动
uvicorn app.main:app --reload
```

**三角色测试流程**

系统预置三个测试账号，建议用三个浏览器标签页同时登录验证协作链路：

| 角色 | 账号 | 密码 | 能做什么 |
|------|------|------|----------|
| 管理员 | `admin@example.com` | `admin123` | 创建模板、发布任务、查看所有提交 |
| 测试员 | `tester@example.com` | `tester123` | 接收任务、填写表单、提交结果 |
| 观察员 | `viewer@example.com` | `viewer123` | 只看数据看板和提交汇总 |

**完整测试步骤**：
1. **Admin** 登录 → 模板管理 → 新建模板（拖拽字段）→ 保存
2. **Admin** → 任务管理 → 发布任务（选择刚建的模板）→ 点击"发布"
3. **Tester** 登录 → 任务大厅 → 看到新任务 → 点击"开始测试" → 填写表单 → 提交
4. **Admin** 保持页面打开 → 收到 Toast 通知"收到新提交"
5. **Viewer** 登录 → 数据看板 → 看到统计数字和最近提交

**Qwen 字段试用**（需配置 QWEN_API_KEY）：
1. **Admin** → 模板管理 → 新建模板 → 从字段库拖拽"🤖 Qwen"
2. 保存模板 → 发布任务
3. **Tester** → 任务大厅 → 开始测试 → 在 Qwen 对话框中输入内容 → 点击"发送"
4. 如表单中有视频/图片字段，可在对话框上方勾选引用，AI 会一并分析附件内容

**Lyria 字段试用**（需配置 LYRIA_API_KEY）：
1. **Admin** → 模板管理 → 新建模板 → 从字段库拖拽"🎵 Lyria 生成歌曲"
2. 保存模板 → 发布任务
3. **Tester** → 任务大厅 → 开始测试 → 填写歌名/选择模型/输入提示词 → 点击"开始生成"
4. 等待生成完成（轮询进度），播放生成的音频，可下载 MP3

**AI 对话字段试用**：
1. **Admin** → 模板管理 → 新建模板 → 从字段库拖拽"💬 AI 对话"
2. 保存模板 → 发布任务
3. **Tester** → 任务大厅 → 开始测试 → 逐组填写用户问题和 AI 回答 → 点击"+ 添加对话"继续叠加

### 6. 上传的文件去哪了

上传的音频/视频/图片文件保存在 `backend/uploads/` 目录下，通过 `/uploads/文件名` 访问。

---

## 部署

### Docker Compose 一键部署

```bash
docker-compose up --build -d
```

服务启动后：
- 前端 + Caddy 代理：`http://localhost`
- 后端 API：通过 Caddy 反向代理到 `http://localhost/api/`
- 上传文件：通过 Caddy 反向代理到 `http://localhost/uploads/`

环境变量通过 `.env` 文件或 `docker-compose.yml` 中的 `environment` 配置传入后端容器。

### 手动部署

**后端**
```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

环境变量：
```
DATABASE_URL=sqlite+aiosqlite:///./dev.db  # 生产环境建议使用 PostgreSQL
SECRET_KEY=your-production-secret
CORS_ORIGINS=https://your-domain.com
UPLOAD_DIR=uploads
```

**前端**
```bash
cd frontend
npm install
npm run build
```

构建产物在 `frontend/dist/`，用任意静态文件服务器（Nginx / Caddy / Vercel）托管即可。

### 推荐生产组合

- **前端静态文件**：Caddy / Nginx
- **后端**：Uvicorn + Gunicorn（或纯 Uvicorn）
- **数据库**：PostgreSQL（替换 SQLite，修改 `DATABASE_URL` 即可）
- **容器编排**：Docker Compose / Kubernetes

---

## License

MIT
