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

## 技术名词笔记（2026-11-17）

页面 `/tech-notes/`，接口 `GET /api/tech-notes?include_deleted=true`、`GET/PUT /api/tech-notes/{UUID}`。PUT 传 `revision`、`title`、`body`、`deleted`；`revision=0` 创建，其余修改要求当前版本相符。冲突返回 409 和当前记录。删除为软删除，恢复也走版本检查。

新增 `tech_note` 表，MySQL 正文为 MEDIUMTEXT，支持多行与 emoji；UTC 时间、版本与软删除一同保存。接口继续校验 X-Token、拒绝跨站 Origin，响应不缓存。通过 `nginx-tech-notes.conf.example` 中的专用 Basic Auth 代理，浏览器沿用站点登录，不需要填第二个令牌。代理覆盖客户端的 X-Token，并从 root-only snippet 注入后端令牌；轮换 APP_TOKEN 时须同步 snippet 并 reload nginx。原 `/api/` 的认证规则保持原样。

笔记为该私人站点的共享数据，并非按 Basic 用户隔离。上线时重启 selftest 自动创建新表；建议先备份后端文件与 Nginx 配置，`nginx -t` 成功后 reload，再验证真实 MySQL 写入与读回。笔记不会写入题库、作答、轮次等原有表。

## 全站后台听学（2026-11-19）

`/api/listen/tracks` 接受标题、音色与章节正文，立即返回异步任务；`GET /api/listen/tracks/{id}` 查询进度；`GET/HEAD /api/listen/tracks/{id}/file` 返回完整 `audio/mpeg` 文件，支持 Range 206 和下载。动态题库、名词本、评估与看板使用 `web/shared/background-audio.js`；面试专题沿用已生成的连续 MP3。

浏览器需要先完成生成并手动播放，再切后台。播放依赖原生音频，不依赖逐句 JS 回调或 Web Speech。MediaSession 用于锁屏控制；可用时声明 AudioSession playback，不作为后台播放的唯一依赖。真实手机系统策略仍需在对应设备验证，不承诺所有应用内浏览器无条件持续运行。

部署需要系统 ffmpeg/ffprobe 与现有 edge-tts。`LISTEN_CACHE_DIR` 默认 `./listening-cache`，位于站点静态目录之外；目录 0700、请求与音频 0600。缓存包含待合成文本、章节与音频，运维备份与清理应按私人数据处理，不得映射为公开静态目录。当前内容哈希复用缓存，一次构建、最多六个排队任务、三个合成并发；章节分段不超过 900 字，完整内容总上限 250000 字，超限拒绝而不静默截断。失败可重试，服务重启后轮询恢复未完成任务。

Nginx 为 `/api/listen` 配置与 `/api/tech-notes` 同样的 Basic Auth，覆盖客户端 X-Token，从现有 root-only `tech-notes-token.conf` 注入后端令牌。显式转发协议并允许 2m 请求；未登录不得访问任务和音频，原 `/api/` 认证不变。新增路由不改数据库。

验证包含完整输入不被截断、任务缓存、失败重试、重启恢复、鉴权、跨站拒绝、真实音频 Range/HEAD/416、浏览器脚本暂停时跨章节持续播放、SPA 导航不打断、名词本与手机布局。
