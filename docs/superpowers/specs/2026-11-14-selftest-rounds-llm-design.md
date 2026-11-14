# 设计：多轮自测系统（题库 + 轮次记录 + LLM 点评/总结）

日期：2026-11-14
状态：待用户确认（用户未及时回复澄清问题，以下标注「假设」的均为推荐方案，可推翻）

## 1. 背景与目标

现状：`self-test/*.md` 是题库，`web/build.py` 生成单文件静态页，自测标记存
localStorage（换设备不同步），结果手动填进 `assessment/技能自评矩阵.md`，没有
「轮次」概念，也没有 AI 参与。

目标：升级为一个部署在自己服务器（hhao1121.cn）上的小型自测系统：

1. 每道题的自测结果落到 MySQL，按**轮次**记录（第 1 轮、第 2 轮……可对比进步/退步）
2. 接入 LLM（OpenAI 兼容协议，可配 DeepSeek / GLM / 通义等任意模型）：
   - 点评答案（对照题目要点，给分 + 指出遗漏）
   - 每轮结束生成**学习方向总结**（薄弱知识点、下轮重点、与上轮对比）
   - 根据薄弱点**推荐下轮抽题**（v1 用规则加权，不生成新题）
3. 保持现有使用习惯：题库仍以 `self-test/*.md` 为准，页面新增的题作为「自定义题」只存库

## 2. 关键决策（假设，待确认）

| 决策点 | 采用方案（我的推荐） | 理由 |
| --- | --- | --- |
| 答题方式 | 三档自评为主（能讲清/模糊/不会），可选把口述/打字的要点粘进「AI 点评」框 | 多轮自测要能坚持，逐题打字成本太高；AI 点评是增强不是门槛 |
| LLM 职责 | v1：点评 + 轮次总结 + 规则抽题推荐；生成变体追问放 v2 | 先闭环，避免一期过大 |
| 后端技术栈 | Python FastAPI | 开发最快；与服务器上现有 demo 技术栈一致，部署经验可复用；LLM 生态成熟。若想作为 Java 作品集可换 Spring Boot，说一声即可 |
| 题库来源 | md 为主 + 页面可补充自定义题（存库，不写回 md） | 兼顾现有 md 维护习惯和线上灵活性 |
| LLM 配置 | 放服务器 `.env`（多 provider 数组），API key 不入库、不进前端 | 安全；前端只拿到 provider 名称和模型名 |

## 3. 备选方案对比

- **方案 A（采用）：FastAPI 单体 + MySQL + 现有单文件前端改造**
  一个 Python 服务（API + 静态托管），前端沿用 build.py 的单文件思路加同步与 AI 面板。
  优点：最快落地、运维最简单（一个 systemd/docker 服务 + nginx）。缺点：Java 作品集价值有限。
- **方案 B：Spring Boot 单体（同构）**。优点：对口 Java 面试、可进作品集；缺点：开发周期长，
  自用工具迭代慢，服务器内存占用更高。
- **方案 C：无后端（localStorage + 导出 JSON + 本地脚本调 LLM）**。优点：零部署；缺点：
  不同步、无轮次管理，不满足核心诉求。排除。

## 4. 架构

```
浏览器（单文件 index.html 升级版，token 登录）
   │  HTTPS
nginx（auth_basic + 反代 /api/ → 127.0.0.1:8500，静态托管前端）
   │
FastAPI（server/）
   ├─ 题库同步：解析 self-test/*.md → upsert MySQL（hash 判断变更）
   ├─ 轮次/自评 API
   ├─ LLM 代理：OpenAI 兼容 /chat/completions（httpx，重试 1 次）
   └─ 总结/抽题推荐
   │
MySQL（服务器现有实例，库 interview_prep）
```

代码放本仓库 `server/` 子目录；`.env` 进 `.gitignore`。

前端：继续走 `web/build.py`（改 `template.html`）生成单文件页，新增「轮次选择、结果同步、
AI 点评面板、轮次总结页」；`template.html` 里未登录/离线时保留现有的纯本地模式。

## 5. 数据模型（MySQL 8 / utf8mb4）

- `question_set`：id, code(java/middleware/…), name, source_file
- `question`：id, set_id, section, order_no, title, points_md（要点）, is_custom(0/1),
  content_hash, created_at, updated_at
  - md 同步按 content_hash upsert；is_custom=1 的题不受同步影响
- `round`：id, no（第几轮）, started_at, finished_at, note
- `attempt`：id, round_id, question_id, self_grade(enum: clear/fuzzy/unknown/NULL),
  answer_text（用户粘的要点，可空）, ai_score(1-5, 可空), ai_feedback_md(可空),
  model(可空), answered_at
  - 每轮每题最多一条（round_id+question_id 唯一），重复作答为更新
- `round_summary`：id, round_id, weak_points_md, focus_next_md, compare_prev_md,
  model, created_at
- `llm_call_log`（可选，排查用）：id, purpose, model, ok, latency_ms, error, created_at

## 6. API（前缀 /api，全部要求 X-Token）

- `POST /rounds` 开新轮次；`GET /rounds` 列表（含每轮完成度）
- `GET /questions?set=&recommended=1` 题目列表；推荐模式按第 5 节规则返回加权题集
- `PUT /rounds/{rid}/attempts/{qid}` 记录/更新自评与答案
- `POST /review` AI 点评：入参 question_id, round_id, answer_text, provider；
  出参 {score, missed[], suggestions_md}；LLM 失败不影响自评记录
- `POST /rounds/{rid}/summary` 生成轮次总结（存 round_summary）
- `GET /rounds/{rid}/summary` 读取总结
- `POST /admin/sync` 从 md 同步题库；`GET /providers` 返回可用的模型列表（不含 key）

## 7. LLM 集成细节

- `.env`：`LLM_PROVIDERS=[{"name":"deepseek","base_url":"https://api.deepseek.com/v1","api_key":"sk-..","model":"deepseek-chat"}, …]`
- 协议统一 OpenAI 兼容；点评要求输出严格 JSON（解析失败重试 1 次，仍失败则报错给前端）
- 点评 prompt：角色=面试官，输入=题面+参考要点+用户作答，输出=score(1-5)/missed[]/suggestions
- 总结 prompt：输入=本轮全部 attempt + 上一轮 summary，输出=薄弱点/下轮重点/对比（markdown）
- 抽题规则（不用 LLM）：权重 unknown=5、fuzzy=3、clear=1、未测过=4（取最近一轮），
  再对上一轮总结 focus 中命中的题目加权；返回 Top N（默认 20）

## 8. 错误处理与安全

- LLM 失败：前端提示，自评数据不丢；点评可随时重试
- DB 连不上：启动失败退出（systemd/docker 自动重启）
- md 同步冲突：只按 hash 增量更新；删除的 md 题目不物理删除，标记停用
- 安全：题库含个人信息 → nginx auth_basic + 应用 X-Token 双层；API key 仅存服务端
  `.env`；日志不打印 key 与答案全文

## 9. 测试

- pytest：md 解析同步（新增/修改/删除/自定义题不受影响）、API 契约（sqlite 内存库跑）、
  prompt 组装与 JSON 解析（mock LLM）
- 真实冒烟：用 DeepSeek key 在测试库跑 1 轮（2-3 题）

## 10. 部署

- 服务器：venv + systemd（或 docker-compose，app 单容器 + 复用现有 MySQL）
- nginx：`location /prep/`，auth_basic，反代 `/api/`
- 首次上线步骤：建库 interview_prep → 配 `.env` → `POST /admin/sync` 导入题库 → 打开页面开第 1 轮
