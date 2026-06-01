# Shawfee

AI 驱动的测试任务管理平台。管理员设计表单模板并发布任务，测试员填写提交，支持 AI 对话（Qwen）和音乐生成（Lyria）字段。

---

## 功能特性

- **可视化表单设计器**：拖拽字段，实时预览
- **多角色权限**：管理员 / 测试员 / 观察员
- **分区管理**：任务按分区归类，便于分组管理
- **可重复提交**：任务支持单次或多次提交模式
- **Gemini AI 字段**：基于 Google Gemini 的多模态对话（支持图片/视频分析），保存完整对话记录
- **Qwen AI 字段**：基于阿里通义千问的多模态对话，保存完整对话记录
- **AI 对话字段**：手动填写多轮问答（用户 + AI），支持动态添加对话组
- **prompt 预览字段**：管理员预设固定 Prompt，测试员只读可复制
- **Lyria 音乐生成**：基于 Google AI 的自动歌曲生成，支持歌名/模型/格式/提示词配置
- **看板布局**：测试结果按分区横向看板展示
- **草稿唯一**：每个用户每个任务始终只有一份草稿
- **实时通知**：Socket.io 推送新任务/新提交
- **文件上传**：音频/视频/图片，按分区自动归类存储
- **预置媒体**：管理员上传参考媒体，测试员仅播放
- **结果管理**：管理员可删除单条或全部测试结果

---

## 技术栈

| 层级 | 技术 |
|------|------|
| 前端 | Vue 3 + TypeScript + Vite + Tailwind CSS + Pinia |
| 后端 | FastAPI + Python 3.11 + SQLAlchemy (async) |
| 数据库 | MySQL / MariaDB（生产），SQLite（开发） |
| 代理 | Caddy（静态文件 + API 反向代理 + 自动 HTTPS） |
| 容器 | Docker + Docker Compose |

---

## 项目结构

```
.
├── backend/
│   ├── app/
│   │   ├── main.py           # FastAPI 入口
│   │   ├── routers/          # API 路由（auth, tasks, templates, zones, ai, gemini, lyria...）
│   │   ├── models/models.py  # SQLAlchemy ORM
│   │   ├── schemas/schemas.py # Pydantic 模型
│   │   ├── core/             # 配置、数据库、安全、Socket.io
│   │   ├── lyria3/           # Google Lyria 音乐生成模块
│   │   └── utils/            # 工具函数
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── views/            # 页面（登录、Dashboard、Admin）
│   │   │   ├── admin/        # 管理后台
│   │   │   │   ├── TemplatesView.vue      # 模板列表
│   │   │   │   ├── TemplateEditView.vue   # 模板编辑/新建
│   │   │   │   ├── TasksView.vue          # 任务管理
│   │   │   │   ├── SubmissionsView.vue    # 单任务结果
│   │   │   │   ├── AllSubmissionsView.vue # 全部结果
│   │   │   │   ├── UsersView.vue          # 人员管理
│   │   │   │   ├── ZonesView.vue          # 分区管理
│   │   │   │   └── LayoutView.vue         # 后台布局
│   │   │   └── dashboard/    # 测试端
│   │   │       ├── DashboardView.vue      # 看板
│   │   │       ├── TasksView.vue          # 任务大厅
│   │   │       ├── TestView.vue           # 测试页面
│   │   │       └── LayoutView.vue         # 前台布局
│   │   ├── components/forms/ # 表单字段组件
│   │   ├── api/              # Axios API 封装
│   │   └── stores/           # Pinia 状态管理
│   ├── package.json
│   └── Dockerfile
├── docker-compose.yml        # Docker Compose 配置
├── Caddyfile                 # Caddy 代理配置
├── Dockerfile.caddy          # Caddy 构建（含前端构建）
├── .env.example              # 环境变量模板
└── readme.md
```

---

## 本地开发

### 环境要求

- Python 3.11+
- Node.js 18+
- SQLite（开发用，无需额外安装）

### 1. 启动后端

```bash
cd backend
pip install -r requirements.txt
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

后端默认运行在 `http://localhost:8000`，API 文档在 `http://localhost:8000/docs`。

**局域网访问**：加 `--host 0.0.0.0` 后，同一网络内的其他设备可通过你的局域网 IP 访问后端。

### 2. 启动前端

```bash
cd frontend
npm install
npm run dev
```

前端开发服务器默认运行在 `http://localhost:5173`，已配置自动代理：

| 路径 | 代理目标 | 说明 |
|------|---------|------|
| `/api/*` | `http://localhost:8000` | API 请求 |
| `/uploads/*` | `http://localhost:8000` | 文件访问 |
| `/socket.io/*` | `http://localhost:8000` | WebSocket 实时通知 |

### 3. 访问地址

| 场景 | 地址 |
|------|------|
| 本机访问前端 | `http://localhost:5173` |
| 局域网访问前端 | `http://<本机IP>:5173`（例：`http://192.168.10.96:5173`） |
| 本机访问后端 API | `http://localhost:8000` |
| API 文档 | `http://localhost:8000/docs` |

查看本机局域网 IP：
```bash
# Windows
ipconfig | findstr "IPv4"
# macOS/Linux
ipconfig getifaddr en0  # 或 ifconfig / ip addr
```

### 4. 局域网访问的 CORS 配置

其他设备通过 IP 访问时，需要把该地址加入 `backend/.env` 的 `CORS_ORIGINS`：

```bash
# 将 192.168.10.96 替换为你的实际局域网 IP
CORS_ORIGINS=http://localhost:5173,http://192.168.10.96:5173
```

多个来源用逗号分隔，**修改后需重启后端**。

---

## 快速开始（Docker Compose）

### 1. 克隆项目

```bash
cd /root/Sofi/UWU
```

### 2. 配置环境变量

```bash
cp .env.example .env
```

编辑 `.env`：

```bash
# 数据库（MySQL / MariaDB）
DATABASE_URL=mysql+asyncmy://user:password@host/dbname?charset=utf8mb4

# JWT 密钥
SECRET_KEY=$(openssl rand -hex 32)

# 跨域来源（公网 IP 或域名）
CORS_ORIGINS=http://43.98.169.201

# AI 服务（可选）
QWEN_API_KEY=sk-xxx
QWEN_ENABLE=true
LYRIA_API_KEY=xxx
LYRIA_ENABLE=true

# Gemini AI 配置（可选）
GEMINI_API_KEY=xxx
GEMINI_MODEL=gemini-2.0-flash
GEMINI_ENABLE=true
```

### 3. 启动服务

```bash
docker compose up --build -d
```

### 4. 访问

```
http://43.98.169.201        # 主入口（80端口）
http://43.98.169.201:8443   # 对外分享入口（无证书警告）
```

---

## 环境变量说明

| 变量 | 必填 | 说明 |
|------|------|------|
| `DATABASE_URL` | 是 | 数据库连接字符串 |
| `SECRET_KEY` | 是 | JWT 密钥，生产环境必须随机生成 |
| `CORS_ORIGINS` | 是 | 允许的跨域来源，逗号分隔 |
| `UPLOAD_DIR` | 否 | 上传文件目录，默认 `uploads` |
| `MAX_FILE_SIZE` | 否 | 最大上传大小，默认 100MB |
| `QWEN_API_KEY` | 否 | 阿里云 Dashscope API Key |
| `QWEN_ENABLE` | 否 | 是否启用 Qwen，默认 `false` |
| `LYRIA_API_KEY` | 否 | Google AI Studio API Key |
| `LYRIA_ENABLE` | 否 | 是否启用 Lyria，默认 `false` |
| `GEMINI_API_KEY` | 否 | Google Gemini API Key |
| `GEMINI_MODEL` | 否 | Gemini 模型名称，默认 `gemini-2.0-flash` |
| `GEMINI_ENABLE` | 否 | 是否启用 Gemini，默认 `false` |

### 数据库连接字符串示例

| 数据库 | 连接字符串 |
|--------|-----------|
| SQLite | `sqlite+aiosqlite:///./dev.db` |
| MySQL | `mysql+asyncmy://user:pass@host/db?charset=utf8mb4` |
| PostgreSQL | `postgresql+asyncpg://user:pass@host/db` |

---

## 文件上传说明

### 存储路径（按用途 + 媒体类型 + 分区组织）

| 部署方式 | 宿主机路径 | 容器内路径 |
|----------|-----------|-----------|
| Docker Compose | `/root/Sofi/UWU/backend/uploads/` | `/app/uploads/` |

文件按**用途**和**媒体类型**分层存储：

```
backend/uploads/
├── uploads/              # 用户上传的原始文件
│   ├── video/{user_id}/
│   ├── audio/{user_id}/
│   ├── image/{user_id}/
│   └── other/{user_id}/
├── drafts/               # 草稿阶段的文件
│   ├── video/{zone}/{submission_id}/
│   ├── audio/{zone}/{submission_id}/
│   ├── image/{zone}/{submission_id}/
│   └── other/{zone}/{submission_id}/
└── results/              # 正式提交结果
    ├── video/{zone}/{submission_id}/
    │   └── edited/       # 视频剪辑处理后的文件
    ├── audio/{zone}/{submission_id}/
    ├── image/{zone}/{submission_id}/
    └── other/{zone}/{submission_id}/
```

| 阶段 | 磁盘路径 | 访问 URL |
|------|---------|---------|
| 上传后 | `uploads/{media_type}/{user_id}/{filename}` | `/uploads/uploads/{media_type}/{user_id}/{filename}` |
| 保存草稿 | `drafts/{media_type}/{zone}/{submission_id}/{filename}` | `/uploads/drafts/{media_type}/{zone}/{submission_id}/{filename}` |
| 正式提交 | `results/{media_type}/{zone}/{submission_id}/{filename}` | `/uploads/results/{media_type}/{zone}/{submission_id}/{filename}` |
| 视频剪辑后 | `results/video/{zone}/{submission_id}/edited/{filename}` | `/uploads/results/video/{zone}/{submission_id}/edited/{filename}` |

### 上传逻辑

- **接口**：`POST /api/upload`
- **大小限制**：默认 100MB（`MAX_FILE_SIZE` 配置）
- **文件类型**：音频（wav/mp3/flac/ogg/aac）、视频（mp4/mov/webm/avi）、图片（jpg/png/gif/webp/bmp）
- **文件名**：`uuid.uuid4().hex + 原始扩展名`
- **存储流程**：
  1. 上传：存入 `uploads/{media_type}/{user_id}/`
  2. 保存草稿：移动到 `drafts/{media_type}/{zone}/{submission_id}/`
  3. 正式提交：移动到 `results/{media_type}/{zone}/{submission_id}/`
  4. 视频剪辑：处理后的视频输出到 `results/video/{zone}/{submission_id}/edited/`
- **写入方式**：`asyncio.to_thread()` 在线程池中执行，避免阻塞事件循环
- **前端进度**：Axios `onUploadProgress` 提供真实上传百分比

### 文件访问链路

```
用户浏览器 → Caddy (:80) → /uploads/* → 后端 (:8000) → 读取 backend/uploads/*
```

### 数据库记录

上传的文件在 `submission_files` 表中记录：

| 字段 | 说明 |
|------|------|
| `url` | 访问路径，如 `/uploads/results/video/default/123/xxx.mp4` |
| `type` | MIME 类型 |
| `filename` | 原始文件名 |
| `submission_id` | 关联的提交记录 ID |

### 持久化

Docker Compose 通过 `volumes: ./backend/uploads:/app/uploads` 将宿主机目录挂载到容器。**删除容器不会丢失已上传文件**。

---

## 部署更新指南

### Docker Compose

**更新全部**
```bash
docker compose down
docker compose up --build -d
```

**只更新后端**
```bash
docker compose up --build -d backend
```

**只更新前端**
```bash
docker compose up --build -d caddy
```

**重启服务**
```bash
docker compose restart backend    # 只重启后端
docker compose restart caddy      # 只重启前端
docker compose restart            # 重启全部
```

**查看日志**
```bash
docker compose logs -f backend
docker compose logs -f caddy
```

### 手动部署

**后端**
```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

**前端**
```bash
cd frontend
npm install
npm run build
```

构建产物在 `frontend/dist/`，用 Caddy 或 Nginx 托管。

---

## 默认账号

服务启动后自动创建：

| 角色 | 邮箱 | 密码 |
|------|------|------|
| 管理员 | `admin@example.com` | `admin123` |
| 测试员 | `tester@example.com` | `tester123` |
| 观察员 | `viewer@example.com` | `viewer123` |

---

## API 接口概览

| 路径 | 方法 | 说明 |
|------|------|------|
| `/api/auth/login` | POST | 登录 |
| `/api/auth/register` | POST | 注册 |
| `/api/auth/me` | GET | 当前用户信息 |
| `/api/templates` | CRUD | 测试模板管理 |
| `/api/tasks` | CRUD | 任务管理（发布/关闭/删除） |
| `/api/zones` | CRUD | 分区管理 |
| `/api/zones/{id}/tasks` | GET | 获取分区下的任务列表 |
| `/api/submissions` | GET/POST | 提交列表 / 创建提交 |
| `/api/submissions/{id}` | PUT/DELETE | 更新提交 / 删除提交（仅管理员） |
| `/api/submissions/task/{id}/mine` | GET | 获取当前用户在指定任务的提交 |
| `/api/upload` | POST | 文件上传 |
| `/api/ai/generate` | POST | AI 生成（Qwen） |
| `/api/ai/status/{job_id}` | GET | 查询 AI 生成状态 |
| `/api/gemini/generate` | POST | Gemini AI 生成 |
| `/api/gemini/status/{job_id}` | GET | 查询 Gemini 生成状态 |
| `/api/lyria/generate` | POST | Lyria 音乐生成 |
| `/api/stats/dashboard` | GET | 数据看板统计 |
| `/api/users` | GET/POST/DELETE | 人员管理（仅管理员） |

---

## 表单字段说明

### AI 对话字段数据格式

**Gemini / Qwen 字段**

提交后保存完整对话数据：

```json
{
  "prompt": "用户输入的问题",
  "response": "AI 回复内容",
  "model": "gemini-2.0-flash"
}
```

**AI 对话字段（手动多轮问答）**

```json
[
  { "user": "问题1", "ai": "回答1" },
  { "user": "问题2", "ai": "回答2" }
]
```

**Lyria 生成字段**

```json
{
  "song_name": "歌曲名",
  "model": "lyria-3-pro",
  "output_format": "MP3",
  "prompt": "生成提示词"
}
```

### 字段库列表

| 字段 | 图标 | 说明 |
|------|------|------|
| 单行文本 | 📝 | 普通文本输入 |
| 多行文本 | 📄 | 长文本输入 |
| 数字评分 | ⭐ | 1-10 星级评分 |
| 下拉选择 | 📋 | 单选下拉框 |
| 音频上传 | 🎵 | 音频文件上传 + 播放 |
| 视频上传 | 🎬 | 视频文件上传 + 播放 |
| 时间轴标记 | ⏱️ | 视频时间点标记 |
| Qwen | 🤖 | 阿里通义千问 AI 对话 |
| Gemini | ✨ | Google Gemini AI 对话 |
| AI Prompt 预览 | ✨ | 管理员预设 Prompt |
| 预置媒体 | 🎯 | 管理员上传，测试员仅播放 |
| Lyria 生成歌曲 | 🎵 | Google Lyria 音乐生成 |
| AI 对话 | 💬 | 手动填写多轮问答 |

---

## 常见问题

### 访问显示"不安全"

- 使用**公网 IP** 访问：`http://43.98.169.201`
- `172.16.195.248` 是内网 IP，外网无法直接访问
- 如需 HTTPS，配置域名并修改 `Caddyfile`
- 如需分享给他人且无域名，可使用 `:8443` 端口（HTTP，无证书警告）

### 分享给他人访问

项目默认监听 `:80`。如需对外分享且无域名，可通过 `:8443` 端口访问：

```bash
# Caddyfile 中已配置 :8443
http://43.98.169.201:8443
```

如需添加密码保护，在 `Caddyfile` 的 `:8443` 块中加入 `basicauth`。

### 数据库迁移到更大的磁盘

当前数据库在 `/www/mysql/`（200G 磁盘）。如需迁移：

```bash
# 1. 备份
mysqldump --all-databases > backup.sql

# 2. 停止 MariaDB
systemctl stop mariadb

# 3. 复制数据
cp -a /var/lib/mysql/* /www/mysql/
chown -R mysql:mysql /www/mysql

# 4. 修改配置
sed -i 's|datadir=/var/lib/mysql|datadir=/www/mysql|g' /etc/my.cnf.d/mariadb-server.cnf

# 5. 启动
systemctl start mariadb
```

### 磁盘空间不足

根分区（40G）已用 80%。建议将 `uploads/` 迁移到 `/www`：

```bash
mkdir -p /www/shawfee-uploads
mv backend/uploads/* /www/shawfee-uploads/ 2>/dev/null
rmdir backend/uploads 2>/dev/null
ln -s /www/shawfee-uploads backend/uploads
```

---

## License

MIT
