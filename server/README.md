# selftest-server · 多轮自测系统后端

FastAPI + MySQL + LLM 的自测后端。配套前端是 `web/build.py` 生成的单文件页，
线上地址：https://jobsearch.hhao1121.cn/（静态页有 basic auth，API 用 X-Token）。

## 功能

- **题库同步**：启动时和 `POST /api/admin/sync` 时把 `self-test/*.md` 增量导入 MySQL（按内容 hash 判变更；md 里删掉的题只标记停用，不物理删除；页面新增的自定义题不受影响）
- **轮次记录**：每道题的自评（能讲清/模糊/不会 → clear/fuzzy/unknown）按轮次落库，可开第 2、3 轮对比
- **AI 点评**：题卡里粘入口述要点 → LLM 对照参考要点打分（1-5）+ 列遗漏 + 给建议；作答先落库，LLM 失败不丢数据
- **轮次总结**：LLM 汇总本轮全部记录 → 薄弱知识点 / 下轮重点 / 与上一轮对比
- **推荐抽题**：按最近一轮结果加权（不会=5、模糊=3、未做=4、能讲清=1，命中上轮重点再 +3）返回 Top N
- **自然人声朗读**：`POST /api/tts` 用 edge-tts（微软 neural 人声，免费免 key）合成 MP3，支持 4 个中文音色（云希/云健/晓晓/云扬）和语速参数；按 (音色,语速,文本) 哈希落盘缓存（`TTS_CACHE_DIR`，默认 `./tts-cache`），重复播放秒回。接口失败前端自动回退浏览器语音

## 2026-11-15 题库更新

新增定向题库 targeted，原七套题的 code 和题号保留。详细讲解、口语回答和追问从题目后四级标题读取，合并进参考答案参与内容 hash；更新不清空轮次与作答。无需新增数据库字段。

网页构建同时读取 `server/app/question_content.py`。发布时必须同步 server、self-test 和新生成的网页，不能只更新 HTML 后期待旧后端认识新增题。

验证：`server/venv/bin/python -m pytest server/tests web/test_build.py -q`。

## 本地开发

```bash
cd server
uv venv --python 3.12 venv          # 需要 Python 3.10+（代码用了 X | None 语法）
uv pip install --python venv/bin/python -r requirements.txt
./venv/bin/python -m pytest -q      # sqlite 内存库，不需要 MySQL

# 本地起服务（同步真实题库）
DATABASE_URL="sqlite:////tmp/selftest.db" APP_TOKEN=dev-token \
  SYNC_DIR="$(pwd)/../self-test" ./venv/bin/uvicorn app.main:app --port 8501
```

环境变量（见 `.env.example`）：

| 变量 | 说明 |
| --- | --- |
| `DATABASE_URL` | 生产 `mysql+pymysql://prep_app:密码@127.0.0.1:3306/interview_prep?charset=utf8mb4`；本地可不设（默认 sqlite） |
| `APP_TOKEN` | API 访问令牌，前端「轮次与AI」页填的就是它 |
| `SYNC_DIR` | `self-test/*.md` 所在目录；留空则启动不同步 |
| `LLM_PROVIDERS` | 紧凑 JSON 数组（**不要带空格**，systemd EnvironmentFile 兼容），如 `[{"name":"deepseek","base_url":"https://api.deepseek.com/v1","api_key":"sk-xxx","model":"deepseek-chat"}]`；可配多个，前端下拉选择 |

## 部署（服务器 hhao1121.cn）

- 代码：`/opt/selftest-server/server`，题库：`/opt/selftest-server/self-test`，配置：`/opt/selftest-server/.env`（600 权限）
- 服务：systemd `selftest.service`，uvicorn 127.0.0.1:8501，`sudo systemctl restart selftest`
- nginx：`jobsearch.hhao1121.cn` 站点——静态走 auth_basic（`/etc/nginx/.htpasswd`），`/api/` 反代 8501（auth_basic off，靠 X-Token）
- MySQL：库 `interview_prep`，用户 `prep_app@localhost`

更新流程：

```bash
rsync -a --delete --exclude venv --exclude __pycache__ --exclude .pytest_cache \
  -e "ssh -i ~/.ssh/mingren_lighthouse_ed25519" server/ ubuntu@hhao1121.cn:/opt/selftest-server/server/
rsync -a -e "ssh -i ~/.ssh/mingren_lighthouse_ed25519" self-test/*.md ubuntu@hhao1121.cn:/opt/selftest-server/self-test/
python3 web/build.py && rsync -a -e "ssh -i ~/.ssh/mingren_lighthouse_ed25519" web/index.html ubuntu@hhao1121.cn:/tmp/ \
  && ssh -i ~/.ssh/mingren_lighthouse_ed25519 ubuntu@hhao1121.cn 'sudo cp /tmp/index.html /var/www/jobsearch/index.html && sudo chown www-data:www-data /var/www/jobsearch/index.html'
ssh -i ~/.ssh/mingren_lighthouse_ed25519 ubuntu@hhao1121.cn 'sudo systemctl restart selftest'
```

改了 md 题库只需重跑上面的 rsync + restart（启动时会自动增量同步）。

## 换模型 / 加 key

编辑服务器 `/opt/selftest-server/.env` 的 `LLM_PROVIDERS`（保持一行、无空格），然后
`sudo systemctl restart selftest`。前端刷新后模型下拉自动更新。key 只存在服务器上，不进 git、不下发给浏览器。

## AI 模拟面试

页面 `/mock-interview/` 复用 API 令牌、`GET /api/providers` 和服务端 `LLM_PROVIDERS`。会话和历史走 `/api/interviews`，作答、换题、结束和生成报告分别走会话下的 `answer`、`skip`、`finish` 和 `report`。服务启动时自动创建 `interview_session` 表，兼容 SQLite 与 MySQL。会话版本号防止重试或多个页面覆盖进度。

在现有站点静态目录部署 `web/mock-interview/`，继续沿用站点 Basic Auth。会话数据在该私人站点的 API 令牌使用者之间共享。JD、简历和作答存入数据库，面试上下文由所选 LLM 处理。面试朗读复用 `/api/tts`，使用 `cache: false` 直接返回音频。

## 工作台学习笔记

`/tech-notes/` 使用登录会话访问 `/api/workspace/notes/{account_id}`。正文写入 `account_note`，按账号和笔记 ID 隔离，修改时检查版本号。附件接口校验当前账号、笔记归属及附件 ID。移入回收站后仍可查看和下载附件，恢复后才能增删。

单个附件上限为 100 MB。超过 4 MB 的新附件分块存入 `account_note_attachment_part`，下载时按顺序返回。部署时按 [Nginx 示例](nginx-workspace.conf.example) 单独配置附件上传路径的请求体上限。[笔记模块说明](../web/tech-notes/README.md) 介绍了图片引用、预览组件和备份范围。

## 旧版共享笔记接口（2026-11-17）

旧版接口 `GET /api/tech-notes?include_deleted=true`、`GET/PUT /api/tech-notes/{UUID}`。PUT 传 `revision`、`title`、`body`、`deleted`；`revision=0` 创建，其余修改要求当前版本相符。冲突返回 409 和当前记录。删除为软删除，恢复也走版本检查。

新增 `tech_note` 表，MySQL 正文为 MEDIUMTEXT，支持多行与 emoji；UTC 时间、版本与软删除一同保存。接口继续校验 X-Token、拒绝跨站 Origin，响应不缓存。通过 `nginx-tech-notes.conf.example` 中的专用 Basic Auth 代理，浏览器沿用站点登录，不需要填第二个令牌。代理覆盖客户端的 X-Token，并从 root-only snippet 注入后端令牌；轮换 APP_TOKEN 时须同步 snippet 并 reload nginx。原 `/api/` 的认证规则保持原样。

笔记为该私人站点的共享数据，并非按 Basic 用户隔离。上线时重启 selftest 自动创建新表；建议先备份后端文件与 Nginx 配置，`nginx -t` 成功后 reload，再验证真实 MySQL 写入与读回。笔记不会写入题库、作答、轮次等原有表。

## 全站后台听学（2026-11-19）

`/api/listen/tracks` 接受标题、音色与章节正文，立即返回异步任务；`GET /api/listen/tracks/{id}` 查询进度；`GET/HEAD /api/listen/tracks/{id}/file` 返回完整 `audio/mpeg` 文件，支持 Range 206 和下载。动态题库、名词本、评估与看板使用 `web/shared/background-audio.js`；面试专题沿用已生成的连续 MP3。

浏览器需要先完成生成并手动播放，再切后台。播放依赖原生音频，不依赖逐句 JS 回调或 Web Speech。MediaSession 用于锁屏控制；可用时声明 AudioSession playback，不作为后台播放的唯一依赖。真实手机系统策略仍需在对应设备验证，不承诺所有应用内浏览器无条件持续运行。

部署需要系统 ffmpeg/ffprobe 与现有 edge-tts。`LISTEN_CACHE_DIR` 默认 `./listening-cache`，位于站点静态目录之外；目录 0700、请求与音频 0600。缓存包含待合成文本、章节与音频，运维备份与清理应按私人数据处理，不得映射为公开静态目录。当前内容哈希复用缓存，一次构建、最多六个排队任务、三个合成并发；章节分段不超过 900 字，完整内容总上限 250000 字，超限拒绝而不静默截断。失败可重试，服务重启后轮询恢复未完成任务。

Nginx 为 `/api/listen` 配置与 `/api/tech-notes` 同样的 Basic Auth，覆盖客户端 X-Token，从现有 root-only `tech-notes-token.conf` 注入后端令牌。显式转发协议并允许 2m 请求；未登录不得访问任务和音频，原 `/api/` 认证不变。新增路由不改数据库。

验证包含完整输入不被截断、任务缓存、失败重试、重启恢复、鉴权、跨站拒绝、真实音频 Range/HEAD/416、浏览器脚本暂停时跨章节持续播放、SPA 导航不打断、名词本与手机布局。

「问题助手」沿用当前面试会话。旧版 API 通过访问令牌鉴权，工作台版通过账号会话鉴权。语音由浏览器转写，确认后把题目文字提交给会话的 `ask` 接口。会话中的补充材料随下一问提交，并在该轮成功后写入会话。模型收到本场 JD、简历、补充说明、最近 8 轮问答及更早的题目摘要。PDF 和截图可通过 `POST /api/interviews/materials/extract` 提取文字，服务器依赖 `poppler-utils`、`tesseract-ocr` 和 `tesseract-ocr-chi-sim`，每个附件最多 10 MiB，PDF 最多 8 页。原附件只在临时目录提取，保存的是用户确认后随会话提交的文字。

## 本站账号

`/account/` 使用 Vue 3，前端构建入口见 `web/account/`。本地启动 FastAPI 后，在该目录运行 `npm ci` 和 `npm run dev`。生产运行 `npm run build`，将 `dist` 目录发布到 Nginx 的 `/account/`。账号 API 位于 `/api/account/`，在同源 HTTPS 代理下转发 `Host` 和 `X-Forwarded-Proto`，并开启入口限流。此路由创建独立的本站会话。旧面试及私人资料入口沿用各自的鉴权方式。

用户名为 3–32 位英文、数字、短横线或下划线，按小写归一化。密码至少 6 字符，数据库只保存 Argon2id 哈希。会话只保存随机令牌摘要，Cookie 默认在一周后过期。退出同时吊销会话。新增 `user_account`、`user_login_session` 和 `account_captcha` 表由服务启动创建。注册和登录请求携带一次性图片验证码，验证码有效期 3 分钟，错误提交也消耗该验证码。

### 登录后的工作台

将 [工作台 Nginx 配置](nginx-workspace.conf.example) 放入站点的 HTTPS server block。首页和课程、模拟面试入口通过 `auth_request` 检查本站会话。登录或注册成功后进入 `/`，账号资料入口为 `/account/?view=profile`。工作台从 `/api/workspace/home` 读取功能入口和当前账号的面试概况。同一个浏览器内的课程进度按账号分别保存。

模拟面试使用 `/api/workspace/interviews`。新面试在创建事务中记录账号所有权，后端按账号过滤列表、详情和操作。旧面试和私人资料保留在原有鉴权保护的归档入口，在线迁移时须先把原首页和模拟面试页面分别归档到 `/legacy-home.html` 和 `/legacy-mock-interview/`。

### 访问统计

- 在服务端配置 `WORKSPACE_SUPERADMIN_ID` 为经核对的一个 `user_account.id`，重启服务。留空即关闭，修改注册名和联系邮箱不授予权限。不要在源码中保存管理员个人信息。
- 管理员从账号菜单进入 `/?view=admin`。只读接口 `GET /api/workspace/admin/activity` 校验本站会话和管理员 ID，按北京时间统计。注册后自动登录只记录注册，新增账号数按用户表统计。注册账号页展示账号名、登录方式、注册时间和最近活动，不含邮箱及用户正文。
- 由页面初始化请求发送 `X-Workspace-Page` 标记。服务端只记录预设页面类别、会话账号、时间、IP、粗略设备类型；页面标记和浏览器特征只作统计。访客关闭脚本、重复刷新和自动请求都会影响计数。独立 IP 不等于人数，不按 IP 反推身份。
- 本机 Nginx 直连 Uvicorn 时，在 `/api/account/`、`/auth/google/`、`/api/workspace/` 均设置 `proxy_set_header X-Forwarded-For $remote_addr;`，由代理覆盖外部同名头。应用仅监听回环，保持 Uvicorn 只信任回环代理。上游另有 CDN 时需按其可信来源校正地址。
- 明细表 `site_activity` 在启动时创建。在与服务相同的环境下从 `server/` 每日调度下列命令，清理 30 天前的记录。Nginx 独立日志按其轮转配置保留。

```bash
python -c 'from app.db import SessionLocal; from app.accounts import UserAccount; from app.activity import purge; purge(SessionLocal())'
```

### Google 登录

升级已有账号数据库时，在发布新代码前从 `server/` 使用生产环境数据库配置运行以下迁移。迁移补齐资料字段，将邮箱去除首尾空格并转小写，空值转为 NULL，建立唯一索引。发现重复时中止，需核对归属后再运行。新库由服务启动时创建。

```bash
python -m app.account_profile_migration
```

本地注册要求联系邮箱。账号资料可以修改或清空联系邮箱，手动填写的邮箱为未验证，不作为登录凭据。首次 Google 登录与已有邮箱冲突会提示改用原账号，不按邮箱自动合并。已绑定的 Google 身份如遇新邮箱冲突，保留原联系方式。Google 已验证邮箱的前缀归一化为站内用户名，冲突追加后缀。既有 Google 账号下次授权会补齐资料，并可将早期自动分配的用户名替换为该前缀。后续邮箱变更只更新邮箱资料，既有站内用户名和账号 ID 保持稳定。`GET /api/account/me` 通过会话返回本人的邮箱与验证状态。

在 Google Auth Platform 创建 **Web application** 客户端，登记精确回调 `https://jobsearch.hhao1121.cn/auth/google/callback`。服务端读取 `GOOGLE_CLIENT_ID`、`GOOGLE_CLIENT_SECRET` 与 `GOOGLE_REDIRECT_URI`，申请 `openid email profile`。测试模式需在 Google 控制台添加测试账号。Nginx 将 `/auth/google/` 代理给 FastAPI，并关闭这段路径的查询访问日志。[Google Web OAuth 指南](https://developers.google.com/identity/protocols/oauth2/web-server)

授权码流程使用 PKCE、一次性 `state`、浏览器绑定 Cookie 和 `nonce`。首次成功授权以 Google 的签发方与账号 `sub` 建立独立本站账号，重复授权找回同一个账号。客户端只得到本站会话，Google 访问令牌不保存或转发。

默认使用 Google 全局端点交换令牌并验证签名。设置 `GOOGLE_OIDC_CHANNEL=regional-direct` 时，服务端通过固定的 Google 区域 HTTPS 端点直接交换授权码，验证 TLS 服务器身份、签发方、受众、有效期、`nonce` 与 `sub`。该模式要求直接连接且禁止代理和重定向，浏览器只能提交授权码。标准模式可选用服务端配置的可信出站代理 `GOOGLE_OAUTH_PROXY`。[Google OIDC 文档](https://developers.google.com/identity/openid-connect/openid-connect) · [OpenID Connect Core 验证要求](https://openid.net/specs/openid-connect-core-1_0.html#IDTokenValidation)


### 个人模型、简历和连续语音

`GET/PUT/DELETE /api/workspace/model` 管理当前账号的 OpenAI 兼容模型，`POST /api/workspace/model/test` 只发送连接测试文字。部署时设置单独的 Fernet 密钥 `MODEL_PROFILE_ENCRYPTION_KEY`，同一部署的各实例使用同一密钥。迁移或恢复数据库时同时保留该密钥。地址使用公网 HTTPS 443，禁止重定向，按解析 IP 建连并按原始域名校验 TLS。

`/api/workspace/resumes` 管理当前账号的资料、原始文件和文字版本。`/api/workspace/resume-quota` 管理额度。选用简历时，模拟面试保存当时的文字快照。个人模型和简历新增表由服务启动创建。

`POST /api/workspace/resumes/{id}/rewrite` 传入 `review: true` 后返回 `edits` 和过滤数量 `skipped`。每条包含原文、替换文本、理由及在去除首尾空白的正文中的 Python 字符偏移。客户端按唯一原文定位。服务端过滤重复定位、重叠和部分数字变化，无法验证全部事实。空建议返回空列表，格式错误或全部建议校验失败返回 502。生成不写库，用户确认后沿用带 revision 的 PUT 保存。省略 review 时兼容旧客户端的全文草稿响应。

`/api/workspace/listen/tracks` 生成账号专属的连续 MP3。任务和音频读取均校验归属。Edge TTS、FFmpeg 和原生播放器组成播放链路。安装站点的 Nginx 工作台配置后，课程可加载共享播放器，旧的站主音频入口保持独立。


### 简历 PDF、分片上传与 JD 匹配

`POST /api/workspace/resume-pdf-uploads` 每次初始化 1 至 5 份 PDF，记录文件摘要和大小。上传端按服务器当前确认的偏移量发送最高 512 KiB 的分片。重传已提交分片时返回当前偏移；完成接口核对 SHA-256 并在事务中建简历，重复完成仍返回原记录。中断后在 24 小时内重选同名、同内容文件继续。单份文件上限 10 MB、8 页。

`GET /api/workspace/resumes/{id}/pdf` 预览已保存的版本，`original=true` 读取上传原件，`download=true` 强制下载。生产安装 `fonts-droid-fallback` 以嵌入中文字体，也可通过 `RESUME_PDF_FONT` 配置其他支持中文的 TTF。上传与 PDF 服务均检查账号归属。

`POST /api/workspace/jd-match` 先确认当前账号拥有该简历，再按可选的 `resume_revision` 正整数读取版本。省略时使用最新版，指定版本不存在返回 404。服务端将正文分块，对关键词和 BGE 的召回结果做 RRF 融合，再把命中的证据和 JD 发给所选模型。后端按岗位职责 40%、技术实践 35%、项目证据 25% 汇总模型分项，并返回简历证据、缺口和修改建议。


### PDF 学习资料库与简历证据检索

`/api/workspace/library/` 提供 PDF 入库、检索问答、删除与原件访问。文件按页提取文本，扫描页由 Tesseract 补充识别。MySQL 保存账号归属和原件，Qdrant 保存 BGE 向量、片段和页码。检索同时约束账号和已授权文档，原件读取独立验证账号。

生产将 Qdrant 数据目录置于静态站点之外。使用本地 Qdrant 时，同一目录对应一个服务进程。将 FastEmbed 兼容的 `BAAI/bge-small-zh-v1.5` ONNX 发布件及 tokenizer 文件放到 `RAG_BGE_DIR`，默认 `server/.rag/bge/`。模型文件应包含 `model_optimized.onnx`。BGE 文件缺失时，JD 匹配仍可跑关键词召回，PDF 库提示模型未安装。

JD 匹配通过 LangGraph 执行片段检索、评分和引用校验。使用 `python -m scripts.evaluate_resume_retrieval -k 3` 回归合成案例。评测集独立于账号和实际简历。
