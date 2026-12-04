---
name: cloudflare-free-fullstack-deploy
description: 用 Pages、Workers、D1 将全栈应用免费部署到 Cloudflare。用于无信用卡部署、FastAPI/SQLite 迁移、Secrets 配置和上线排障，不用于改选其他云平台。
---

# Cloudflare 免费全栈部署

把“无信用卡、长期免费、无需自有服务器、公开展示”作为验收条件，而不是只把代码写完。沿用已验证的 Cloudflare 方案，不在执行中反复更换平台。

## 总体方法

按以下顺序推进，每一层验证通过后再进入下一层：

**需求约束 → 运行模型映射 → API 契约 → 本地并行改造 → 数据与密钥 → Worker 上线 → Pages 上线 → 浏览器验收 → 保留可维护性**

不要先部署再发现运行时、数据库或密钥不适用。

## 1. 先锁定不可妥协的需求

确认并记录：

- 是否绝对不能绑定信用卡或产生自动扣费。
- 是否需要长期稳定展示，而非短期演示。
- 是否有 24 小时常开的自有设备。
- 前端、后端、数据库、AI、文件存储分别是什么运行模型。
- 哪些功能必须保持原行为，哪些可以替换实现。
- 外部 AI API 的既有费用是否与云平台免费额度分开说明。

出现信用卡或 1 美元验证要求时，停止当前入口。不要把身份预授权当作“完全免费且无需卡”。

## 2. 用运行模型而不是原框架名称做架构映射

| 原组件 | Cloudflare 目标 | 处理方法 |
|---|---|---|
| Vue、React 等静态构建前端 | Pages | 保留框架，配置构建目录和公开 API 地址 |
| FastAPI 等 Python 动态后端 | Workers | 用 JavaScript Fetch API 重写 HTTP 接口，不尝试直接运行 Python |
| SQLite 文件数据库 | D1 | 迁移表结构、索引、约束和种子数据 |
| DeepSeek 等外部 AI | Worker fetch + Secret | 服务端转发，密钥不得进入前端 |
| 浏览器 speechSynthesis | 保持不变 | 不为简单 TTS 引入付费服务 |
| 匿名设备收藏 | D1 + 请求头 | 保留 device_id 隔离和唯一约束 |

保留原 FastAPI/SQLite 作为本地开发路径，新增并行 `workers/` 部署路径。不要为了云端改造破坏已可用的本地系统。

## 3. 先写接口契约，再迁移代码

从原后端逐一提取：

- 方法、路径、查询参数、请求体和响应字段。
- 成功状态码及重复创建、删除、未实现等特殊状态码。
- 输入长度、枚举值、空值和错误响应格式。
- 日期时区、排序、轮换算法和分页边界。
- 匿名身份请求头、数据隔离规则和并发唯一约束。
- AI 系统提示词、输出 JSON 校验、重试、超时和上游错误映射。

Workers 中保持统一错误结构，例如 `{"detail":"中文错误"}`。前端无需因为后端换成 JavaScript 而重写业务页面。

## 4. 用最少组件实现 Workers 与 D1

优先使用原生 `fetch`、`Response` 和 D1 prepared statements。除非确有需求，不引入 Express、ORM、Durable Objects、KV、R2 或第三方数据库。

数据库必须包含业务约束，而不只包含字段：

- 收藏使用 `(device_id, en)` 唯一索引。
- 删除同时匹配收藏 ID 和 device_id，防止跨设备删除。
- 种子需要幂等导入时，为业务自然键增加唯一索引。
- 种子使用 `INSERT OR IGNORE` 或等价机制，避免重复执行产生副本。
- 保留原记录顺序；追加数据时避免无意改变既有 ID 和轮换顺序。

每日、分类等确定性数据应预置在 D1，不要在每次请求时调用 AI 生成。

## 5. 正确处理限流、密钥和 CORS

### 限流

使用 Workers 原生 Rate Limiting binding，按 `CF-Connecting-IP` 限制 AI 接口。理解它是按节点、最终一致的近似限流，不要宣称是全球严格额度。不要使用会被 isolate 重启清除的内存 Map 冒充可靠限流。

### 密钥

- `LLM_API_KEY` 只通过 `wrangler secret put` 或 Dashboard Secrets 配置。
- 读取现有本地密钥时采用不打印内容的管道，不把密钥写入命令参数、日志或聊天。
- `VITE_*` 变量会进入公开 JavaScript，只能存放 API URL 等公开配置。
- 提交前检查 `.env`、`.dev.vars`、`.wrangler/`、本地数据库和依赖目录均被忽略。

### CORS

- 使用实际分配的 Pages 域名；Cloudflare 可能附加随机后缀。
- 同时支持生产域名和本项目预览域名。
- 允许 `Content-Type` 与实际匿名身份头，例如 `X-Device-Id`。
- OPTIONS、成功、4xx、429、501、502 和 204 都经过同一 CORS 封装。
- 无 Cookie 时不要启用 `Access-Control-Allow-Credentials`。
- 修改 Pages 域名后必须重新部署 Worker。

## 6. 按可验证顺序部署

### Workers 与 D1

1. 安装 Wrangler，使用不低于所选 binding 要求的稳定版本。
2. `compatibility_date` 使用 Cloudflare 已支持的日期，不因本地时区日期较新而填写未来日期。
3. 优先执行 `npx wrangler login`。遇到 OAuth CSRF 或本地回调问题时，改用官方设备码流程 `npx wrangler login --device`。
4. 只申请部署所需权限，例如 account、user、Workers、D1、Pages；不要为免费部署补开 billing 权限。
5. 创建 D1，把真实 database_id 写入 Wrangler 配置。
6. 先在本地 D1 应用 migration 和种子并测试，再初始化远端 D1。
7. 部署 Worker。若缺少 workers.dev 子域名，注册免费子域名后再部署。
8. 配置生产 Secret，再验证 health 中 AI 状态正确。
9. 先完成远端 API 测试，再开始前端部署。

### Pages

连接 GitHub 仓库时使用以下配置模式，并按项目实际目录调整：

| 配置 | 示例 |
|---|---|
| Production branch | `main` |
| Root directory | `frontend` |
| Framework preset | `Vue` 或 `Vite` |
| Build command | `npm run build` |
| Build output directory | `dist` |
| NODE_VERSION | `20` |
| VITE_API_BASE_URL | 实际 Worker URL 加 `/api` |

设置 Root directory 后，输出目录相对于该目录填写。环境变量名不能带空格、制表符或换行。

Pages 项目名和最终 pages.dev 域名可能不同，以部署结果中的实际 URL 为准。

### 同域 /api 是硬约束

`*.workers.dev` 在部分网络会被 DNS 污染，表现为页面能打开但内容空白。前端不得直连 Worker，必须走同域代理：

- 前端接口地址固定为相对路径 `/api`，不依赖 `VITE_API_BASE_URL`。
- 本地由 Vite `server.proxy` 转发到后端。
- 线上由 Pages Functions 转发，例如 `frontend/functions/api/[[path]].js`，把请求代理到 Worker 并把客户端 IP 通过自定义头透传，避免限流按边缘 IP 合并。
- 发布后用冒烟脚本检查产物中不含 `workers.dev`。

冒烟测试：

```bash
node .trae/skills/cloudflare-free-fullstack-deploy/scripts/smoke-test.mjs https://<pages 域名>
```

脚本覆盖首页、health、每日、分类、句子列表、收藏接口和"产物不含 workers.dev"，任一失败返回非零退出码。

换域名时必须同步三处：Worker 的 `ALLOWED_ORIGINS`、代理中的 `API_ORIGIN`、Pages 项目设置。

## 7. 用故障证据排障，不盲目重复部署

| 现象 | 首先检查 | 正确处理 |
|---|---|---|
| 要求信用卡或支付 1 美元 | 是否进入其他平台或付费功能 | 停止该入口，不补卡、不升级 |
| Wrangler 提示缺少 billing scope | 当前操作是否真的涉及账单 | 免费部署忽略该通用警告 |
| OAuth `request_forbidden` 或缺少 CSRF Cookie | 浏览器会话与本地回调 | 改用设备码登录，不反复打开旧链接 |
| Trae 浏览器未登录而 Chrome 已登录 | 两个浏览器是否共享 Cookie | 在已登录浏览器完成 Dashboard 操作 |
| compatibility date 被判定为未来日期 | UTC 日期与 Worker 支持版本 | 改成已支持日期 |
| 部署时提示缺少 workers.dev 子域名 | 账户级子域名是否真正保存 | 通过官方页面或 API 注册并查询确认 |
| 本机访问 workers.dev 超时或 TLS 失败 | DNS 污染、直连和代理差异 | 用外部抓取与代理请求交叉验证，不等同于部署失败 |
| Pages 日志找不到仓库根目录 package.json | `root_dir` 是否为空 | 设置真正包含 package.json 的目录 |
| 环境变量存在却不生效 | 变量名是否带 `\t` 或空格 | 删除错误键，写入精确变量名 |
| 前端 API 被 CORS 拦截 | 是否仍使用预估 Pages 域名 | 改为实际域名并重新部署 Worker |
| 页面能打开但内容空白、接口全部失败 | 前端是否直连 workers.dev | 改为同域 `/api` 并由 Pages Functions 代理 |
| 本机正常但手机失败 | 本机是否走了代理 | 用手机流量或未配置代理的网络复测，不能以本机结果为准 |
| Wrangler 突然提示未登录 | OAuth 会话是否过期 | 用 `npx wrangler login --device` 重新授权，再确认部署结果 |
| Vite 只有 chunk size 警告 | 是否同时存在构建错误 | 警告不等于构建失败，不顺便做无关重构 |

同一写操作失败后先查询实际状态，避免创建重复数据库、项目或部署。

## 8. 验收必须覆盖真实用户链路

### 数据与 API

- 核对种子总数及每类数量。
- health 显示预期 AI provider，而非未配置状态。
- 收藏新增、重复新增、列表和删除的状态码正确。
- 换设备后不可见、不可删除其他设备收藏。
- AI 实际请求返回结构化结果，生产结果不是 mock。
- CORS 预检允许真实 Pages 域名。
- 运行冒烟脚本全部通过，且前端产物不含 `workers.dev`。
- 用未配置代理的真实手机网络复测一次，不只依赖本机结果。

### 前端

- 首页、每日页、分类详情和收藏页直接刷新不 404。
- 用真实浏览器输入中文并生成结果。
- 收藏生成结果，进入收藏页确认，再删除并确认空状态。
- 每日和分类页面展示真实 D1 数据。
- 需要时验证浏览器语音播放。

静态抓取只能证明 HTML 可访问，不能替代 Vue 动态数据和交互验收。

## 9. 保持范围、Git 和线上系统可控

- 未经用户明确授权，不创建 Git 提交或推送。
- 只暂存本次相关文件，不混入本地文档、密钥和临时产物。
- 推送 GitHub 后确认 Pages 自动部署确实被触发。
- 用户取消正在进行的改造时，立即停止；精确撤销未提交修改，不回滚已验证的线上版本。
- 撤销后用 Git diff 确认无残留，不借小需求顺便重构其他代码。
- 不提供未经验证的耗时承诺，以明确完成条件汇报进度。

## 完成标准

只有同时满足以下条件才报告完成：

1. Pages 和 Worker 的真实 URL 可访问。
2. D1 数据、AI、收藏隔离和 CORS 均通过远端验证。
3. 真实浏览器完成核心用户流程。
4. 未启用付费套餐、未绑定信用卡、未新增账单权限。
5. 密钥未进入前端、日志或仓库。
6. 本地原开发路径仍可用，云端配置已按授权同步到版本库。
7. 最终报告包含公开地址、验证结果和必要的网络访问提示。
8. 冒烟脚本通过，前端只走同域 `/api`。
