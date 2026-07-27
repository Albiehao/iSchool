# iSchool

自托管的个人学习平台：管理课程与视频、制定每日任务、记录学习进度，并通过 WebDAV/AList 连接自己的媒体库。

![iSchool 系统架构](docs/assets/architecture.svg)

![iSchool 学习首页](docs/assets/home.png)

![iSchool 每日任务](docs/assets/tasks.png)

## 功能

- 课程、章节、课程组与学习进度
- HLS/本地视频播放、断点续播和学习记录
- 每日任务、专注计时、作息、教材与复习统计
- 原生 iOS 科目计时器、学习数据看板与离线自动同步
- 笔记、单词、长期计划和考前冲刺
- AList/WebDAV 与本地目录挂载
- 可扩展的课程源插件框架，内置支持启航教育与学丞教育
- 用户、权限、TOTP、系统日志和插件源管理
- API Key、CLI、OpenAPI 与 MCP 接入

## 插件源与统一编址

![iSchool 添加插件源](docs/assets/plugins.jpg)

iSchool 提供统一的课程源插件框架。开发者继承 `CoursePlugin`、声明 `PluginMetadata`，再实现登录、课程目录同步和媒体解析，即可把新的网课平台接入系统；框架负责凭据加密、会话缓存与自动重登、动态配置表单、错误处理和持久化。当前内置真实课程源：

- **启航教育**：同步“我的课程”并解析课程视频
- **学丞教育**：同步网课及图书配套视频

插件注册后会自动出现在“添加插件源”界面。完整接口和示例可查看登录后的插件开发文档 `/docs/plugin`，内置实现位于 `backend/app/plugins/builtin/`。

不同存储和课程平台会被统一映射为 `/<别名>/<子路径>`：

```text
/local/考研数学/高数.mp4
/alist/百度网盘/英语课程
/启航教育/2027考研政治/第一章
/学丞教育/图书配套课/阅读理解
```

课程组绑定、目录浏览和媒体播放只依赖这套统一路径，不需要感知底层来自本地目录、AList/WebDAV 还是第三方插件。插件完成同步后，其课程目录可以像普通文件夹一样浏览；以后替换存储或新增课程平台，也不必改动上层课程管理逻辑。

## 技术栈

| 层 | 技术 |
| --- | --- |
| Web | Vue 3、TypeScript、Vite、Element Plus |
| API | FastAPI、SQLAlchemy、Pydantic |
| 数据库 | PostgreSQL 16 |
| 媒体 | Nginx、FFmpeg、rclone、HLS.js、Artplayer |
| 部署 | Docker Compose |

## 快速启动

要求：Docker Engine 24+ 与 Docker Compose v2。

```bash
git clone https://github.com/Albiehao/iSchool.git ischool
cd ischool
cp .env.example .env
```

编辑 `.env`，至少更换管理员密码、数据库密码和两个随机密钥：

```bash
openssl rand -hex 32
```

启动：

```bash
docker compose up -d --build postgres backend frontend
```

打开 `http://localhost:8080`。查看状态和日志：

```bash
docker compose ps
docker compose logs -f backend
```

停止服务：

```bash
docker compose down
```

## 存储

运行数据都位于 `data/`，不会进入 Git：

```text
data/
├── pgdata/       PostgreSQL 数据
├── thumbnails/  缩略图
├── screenshots/ 学习截图
└── transcoded/  转码缓存
```

WebDAV/AList 在登录后的“存储管理”页面配置。账号、密码和 Token 保存在本地数据库中，不应写进源码或提交到仓库。

如需挂载宿主机媒体目录，在 `docker-compose.yml` 的 `backend.volumes` 中添加只读映射，例如：

```yaml
volumes:
  - /volume1/videos:/mnt/videos:ro
```

## 本地开发

后端：

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

前端：

```bash
cd frontend
npm install
npm run dev
```

常用验证：

```bash
docker compose exec -T backend python -m unittest discover -s tests -p "test_*.py" -v
docker compose run --rm frontend npm run build
```

## 项目结构

```text
backend/
  app/api/v1/    API 路由
  app/models/    数据模型
  app/services/  业务与媒体服务
  app/plugins/   第三方课程插件
  tests/         后端测试
frontend/
  src/api/       API 客户端
  src/views/     页面
  src/components/组件
ios/             SwiftUI iOS 计时器
docs/assets/     README 图片
docker-compose.yml
```

## 安全提示

- 首次部署必须修改 `.env` 中的默认值。
- 不要提交 `.env`、`certs/*.key`、`data/`、数据库备份或媒体文件。
- 项目默认面向可信局域网；公网部署前请配置可信 HTTPS、反向代理、访问控制和备份。
- FastAPI 文档默认位于 `/docs`，生产环境可按需要限制访问。

## API

- 健康检查：`GET /health`
- 业务接口：`/api/v1/*`
- Swagger：`/docs`
- Agent OpenAPI：`/api/v1/public/openapi.json`

## License

本项目采用 [MIT License](LICENSE)。
