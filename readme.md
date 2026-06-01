# Shawfee

AI 驱动的测试任务管理平台。管理员通过可视化表单设计器创建模板并发布任务，测试员在前台填写提交，支持多模态 AI 对话（Gemini / Qwen）、音乐生成（Lyria）和视频剪辑等高级字段。

---

## 功能特性

- **可视化表单设计器**：拖拽字段，实时预览，支持 13 种字段类型
- **多角色权限系统**：管理员 / 测试员 / 观察员，路由级权限拦截
- **分区管理**：任务按分区归类，支持按分区筛选和看板展示
- **可重复提交**：任务支持单次或多次提交模式
- **草稿机制**：每个用户每个任务始终只有一份草稿，自动保存
- **实时通知**：Socket.io 推送新任务发布和新提交更新
- **文件上传与自动归类**：音频/视频/图片按分区自动归档到 drafts / results

### 支持的字段类型

| 字段 | 图标 | 说明 |
|------|------|------|
| 单行文本 | 📝 | 普通文本输入 |
| 多行文本 | 📄 | 长文本输入 |
| 数字评分 | ⭐ | 1-10 星级评分 |
| 下拉选择 | 📋 | 单选下拉框 |
| 音频上传 | 🎵 | 音频文件上传 + 播放 |
| 视频上传 | 🎬 | 视频文件上传 + 播放 |
| 视频剪辑 | ✂️ | 视频裁剪、合并片段、音频滤镜（mute/黑屏） |
| 时间轴标记 | ⏱️ | 视频时间点标记 |
| AI 对话 | 💬 | 手动填写多轮问答（用户 + AI） |
| Qwen | 🤖 | 阿里通义千问多模态 AI 对话（支持图片/视频附件） |
| Gemini | ✨ | Google Gemini 多模态 AI 对话（支持图片/视频附件） |
| Prompt 预览 | 📝 | 管理员预设 Prompt，测试员只读可复制 |
| 预置媒体 | 🎯 | 管理员上传参考媒体，测试员仅播放 |
| Lyria 生成歌曲 | 🎵 | Google Lyria 自动歌曲生成 |

---

## 技术栈

| 层级 | 技术 |
|------|------|
| 前端 | Vue 3 + TypeScript + Vite + Tailwind CSS + Pinia |
| 后端 | FastAPI + Python 3.12 + SQLAlchemy (async) + Alembic |
| 数据库 | SQLite（开发）/ MySQL / PostgreSQL（生产） |
| AI 服务 | Dashscope (Qwen) + Google GenAI (Gemini / Lyria) |
| 代理 | Caddy（静态文件 + API 反向代理 + 自动 HTTPS） |
| 容器 | Docker + Docker Compose |

---

## 项目结构

```
.
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI 入口 + Socket.io ASGI 包装
│   │   ├── routers/             # API 路由（auth, tasks, templates, zones, submissions, upload, ai, gemini, lyria, stats, users）
│   │   ├── models/models.py     # SQLAlchemy ORM 模型
│   │   ├── schemas/schemas.py   # Pydantic 请求/响应模型
│   │   ├── core/                # 配置(config.py)、数据库(database.py)、安全(security.py)、Socket.io(socket.py)
│   │   ├── services/            # 业务服务层（ai_service.py, submission_service.py）
│   │   ├── lyria3/              # Google Lyria 音乐生成模块（analyze.py, generate.py）
│   │   └── utils/               # 工具函数（seed.py, video.py）
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── views/
│   │   │   ├── admin/           # 管理后台（模板/任务/结果/人员/分区）
│   │   │   └── dashboard/       # 测试端（看板/任务大厅/测试页）
│   │   ├── components/forms/    # 表单字段组件（14 种）
│   │   │   ├── fields/          # 独立字段组件
│   │   │   ├── DynamicForm.vue  # 动态表单渲染器
│   │   │   └── FormDesigner.vue # 可视化表单设计器
│   │   ├── api/                 # Axios 封装（client.ts + index.ts）
│   │   ├── stores/              # Pinia Store（auth, task, template, submission, zone）
│   │   ├── composables/         # 组合式函数（useAIChat.ts, useSocket.ts, useTheme.ts）
│   │   └── types/index.ts       # TypeScript 类型定义
│   ├── package.json
│   └── Dockerfile
├── docker-compose.yml           # Docker Compose 配置
├── Caddyfile                    # Caddy 代理配置
├── Dockerfile.caddy             # Caddy 构建（含前端构建产物）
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

# 前端（开发环境默认值即可，通常无需修改）
cp .env.example frontend/.env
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
| `DATABASE_URL` | 是 | — | 数据库连接字符串 |
| `SECRET_KEY` | 是 | — | JWT 签名密钥，生产环境必须随机生成 |
| `CORS_ORIGINS` | 是 | — | 允许的跨域来源，逗号分隔 |
| `UPLOAD_DIR` | 否 | `uploads` | 上传文件存储目录 |
| `MAX_FILE_SIZE` | 否 | `104857600` | 最大上传大小（字节），默认 100MB |
| `QWEN_API_KEY` | 否 | — | 阿里云 Dashscope API Key |
| `QWEN_ENABLE` | 否 | `false` | 是否启用 Qwen |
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

## 文件上传与存储

### 存储结构

文件按**用途**和**媒体类型**分层存储：

```
backend/uploads/
├── uploads/                   # 原始上传文件
│   ├── video/{user_id}/
│   ├── audio/{user_id}/
│   ├── image/{user_id}/
│   └── other/{user_id}/
├── drafts/                    # 草稿阶段文件
│   └── {media_type}/{zone}/{submission_id}/
└── results/                   # 正式提交结果
    ├── video/{zone}/{submission_id}/
    │   └── edited/            # 视频剪辑处理后的文件
    ├── audio/{zone}/{submission_id}/
    ├── image/{zone}/{submission_id}/
    └── other/{zone}/{submission_id}/
```

### 视频剪辑处理流程

1. 用户上传视频 → `uploads/video/{user_id}/`
2. 保存草稿时 → 移动到 `drafts/video/{zone}/{submission_id}/`
3. 提交表单时 → 移动到 `results/video/{zone}/{submission_id}/`
4. 后端处理 `video_editor` 字段：
   - 按片段裁剪（FFmpeg `trim_segment`）
   - 合并多个片段（FFmpeg `concat`）
   - 音频滤镜（mute / video_black）
   - 输出到 `results/video/{zone}/{submission_id}/edited/edited.mp4`

### 文件访问

所有文件通过 `/uploads/*` 静态路由访问：

| 阶段 | 访问 URL |
|------|---------|
| 原始上传 | `/uploads/uploads/{media_type}/{user_id}/{filename}` |
| 草稿 | `/uploads/drafts/{media_type}/{zone}/{submission_id}/{filename}` |
| 正式提交 | `/uploads/results/{media_type}/{zone}/{submission_id}/{filename}` |
| 视频剪辑后 | `/uploads/results/video/{zone}/{submission_id}/edited/edited.mp4` |

---

## API 接口概览

| 路径 | 方法 | 说明 | 权限 |
|------|------|------|------|
| `/api/auth/login` | POST | 登录 | 公开 |
| `/api/auth/register` | POST | 注册 | 公开 |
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
| `/api/upload` | POST | 文件上传 | 登录用户 |
| `/api/ai/generate` | POST | Qwen AI 生成 | 登录用户 |
| `/api/ai/status/{job_id}` | GET | 查询 Qwen 生成状态 | 登录用户 |
| `/api/gemini/generate` | POST | Gemini AI 生成 | 登录用户 |
| `/api/gemini/status/{job_id}` | GET | 查询 Gemini 生成状态 | 登录用户 |
| `/api/lyria/generate` | POST | Lyria 音乐生成 | 登录用户 |
| `/api/lyria/status/{job_id}` | GET | 查询 Lyria 生成状态 | 登录用户 |
| `/api/stats/dashboard` | GET | 数据看板统计 | 登录用户 |
| `/api/users` | GET/POST/DELETE | 人员管理 | Admin / 超级管理员 |

---

## 表单字段数据格式

### AI 对话字段（手动）

```json
[
  { "user": "问题1", "ai": "回答1" },
  { "user": "问题2", "ai": "回答2" }
]
```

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

---

## License

MIT
