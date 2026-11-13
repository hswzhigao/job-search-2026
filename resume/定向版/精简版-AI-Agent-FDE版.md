# 廖志高

男 ｜ 12 年后端开发经验 ｜ 本科 · 软件工程

电话：13611643209 ｜ 邮箱：ccuzhigao@163.com ｜ GitHub：https://github.com/hswzhigao

求职意向：AI Agent 应用工程师 / FDE（AI 应用方向） ｜ 上海 ｜ 25-35K

## 个人优势

- **大模型应用落地**：主导招聘系统的 AI 简历-JD 匹配评分（异步初评、多轮追问、分数解读）；用 Go 自建大模型 API 开放平台（LLM 网关、渠道路由、Token 计费、限流），从 0 到 1 上线。
- **Agent 工程与安全治理**：开发 Hire CLI 供 Codex / DimCode Agent 通过 Skill 操作招聘流程，写操作支持 dry-run、输出自动过滤薪酬敏感数据；开源 resume-agent-demo 项目（RAG 检索 + LangGraph 编排 + MCP 工具，含 hit@k/MRR 评测基线与 Langfuse 可观测）。
- **ToB 交付与 AI Coding**：广电客户现场实施、多租户 SaaS 按客户定制上线；以 Claude / Codex / DimAgent 多 Agent 为主力工具，约 7 周提交 650+ 次完成开放平台交付；愿意走近客户现场，对 Agent 能否稳定解决实际问题负责。

## 专业技能

- **大模型应用**：RAG 全流程（文档解析 → 切分 → 向量化 → 混合召回 → 重排 → 引用生成）、Prompt 与结构化输出、Agent 工具调用、LangGraph、MCP、模型评测（hit@k / MRR）与可观测（Langfuse）
- **Python 工程**：FastAPI、SQLAlchemy、pytest；Java 12 年（主力）、Go
- **后端**：Spring Boot / Security、MyBatis Plus；MySQL、PostgreSQL（pgvector）、Redis、Kafka
- **交付**：Docker、Kubernetes、CI/CD；Kibana 日志分析与线上排查

## 工作经历

**上海法至科技有限公司 ｜ 全栈开发工程师（AI 应用） ｜ 2025.04 - 2026.11**

负责多租户智能招聘系统「一选」和大模型 API 开放平台的开发与上线，以 AI Coding 方式独立完成前后端交付；面向客户完成上线支持与使用推广。

**上海连尚网络科技有限公司（WiFi 万能钥匙） ｜ Java 开发工程师 ｜ 2018.08 - 2025.04**

2018 - 2020 负责房产平台后端核心模块；2020 - 2025 在效率工程部负责企业协同平台 NextIM 的视频会议、消息推送及问卷系统后端，曾带 2 人小组。

**上海视畅信息科技有限公司 ｜ Java 开发工程师 ｜ 2015.01 - 2018.05**

为东方有线、河北有线、河北 IPTV 做数据对接、微信小程序与视频推荐开发，参与客户现场实施。

**更早经历**：上海图趣信息科技（2018.05 - 2018.08）；上海德邦物流（2014.01 - 2015.01）。

## 项目经历

### resume-agent-demo · 开源项目（在线演示：https://hhao1121.cn/demo/ ） ｜ 2026.11

JD 语义检索与候选人匹配工具，RAG + 混合召回工程化参考实现。

- PostgreSQL + pgvector 向量召回，pg_trgm 关键词召回（扩展缺失自动降级），RRF 融合，可选 rerank
- LangGraph 四节点编排（查询改写 → 检索 → 评分 → 引用解释），无 LLM Key 时确定性启发式降级
- 评测闭环：12 条评测集 hit@3 = 100%、MRR = 0.958；Langfuse trace（env 门控）
- MCP stdio server 暴露 search_resumes / explain_match 供 Agent 调用；输出默认 PII 打码
- 测试：纯函数单测 + 真实 pgvector 集成测试，ruff + CI

### 大模型 API 开放平台（国内版 + 海外版 OctRouter） ｜ 法至科技 ｜ 2026.09 - 2026.11

基于开源 TokenHub（Go）二次开发，兼容 OpenAI 协议、按 Token 计费，对接 DeepSeek、GLM、火山方舟等渠道。平台负责人，约 7 周提交 650+ 次（AI Coding）。

- 商业化模块：短信 / 邮箱验证码与 OAuth 登录，支付宝 / 微信支付充值、订单、发票、厘级计费
- 团队与权限：组织钱包、模型白名单；迁移 CLI 迁移旧平台用户与 API Key
- 上线运维：蓝绿发布、每日备份、outbox 可靠投递告警；独立拆分海外版

### 一选 · 多租户 AI 招聘系统 ｜ 法至科技 ｜ 2025.08 - 2026.11

SaaS 招聘系统，服务连尚、语生科学等企业；2026 年关键业务操作 23.8 万次。

- **AI 简历匹配**：三层动态评估（简历初筛分 + 面试评估 + 推进风险），异步初评与多轮追问
- **简历解析与背调**：Tika / PDFBox / OCR 解析多格式简历；背调结果 AI 摘要
- **Agent 工具**：Hire CLI——写操作 dry-run、输出过滤薪酬敏感字段、报错信息面向模型可自纠
- **多租户**：租户上下文透传与数据隔离；OA 审批、邮件、短信、AI 配置按租户路由
- **运行分析**：Kibana 看板定位邮箱收简历故障（占全年错误 95%）

## 教育与证书

- 长春大学 ｜ 软件工程 ｜ 本科 ｜ 2010 - 2014
- 上海市中级职称：工程师（计算机应用与智能技术），2024.11

开源与在线演示：github.com/hswzhigao/resume-agent-demo ｜ hhao1121.cn/demo
