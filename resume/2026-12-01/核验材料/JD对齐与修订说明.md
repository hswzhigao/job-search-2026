# JD 对齐与修订说明

本轮以用户提供的万声通讯实业有限公司 AI 工程师招聘截图为依据。用户确认近期已系统掌握 RAG 相关技术，要求去掉旧版“正在学习”。据此更新能力表述，同时以可展开的项目实现支撑。

## 补充 ChigoTechStation

用户补充 11/30 完成的 ChigoTechStation。GitHub 连接器返回 404 后，以 gh API 确认同名仓库为 private、main 分支，最后推送在 11/30；本地仓库 origin 一致、工作区干净，提交 ffcaa82。只读检查 README、backend/rag.py、backend/main.py、frontend/src/App.vue、package.json 和 compose.yaml，未运行服务或读取 .env。

主 RAG 项目改为 ChigoTechStation：文本 PDF 按页提取、LangChain RecursiveCharacterTextSplitter 分块、本地 FastEmbed BGE、Qdrant 本地持久化、内容哈希去重、文档范围筛选、余弦召回与技术词项加权、阈值过滤、页码引用、命中详情与耗时、可配置 OpenAI 兼容生成及失败时保留检索结果。默认是检索模式，简历使用“接入”“支持”描述生成能力，未宣称所有运行环境均已启用模型。

原 resume-agent-demo 移为补充项目，支持 pgvector / pg_trgm、RRF、可选重排、LangGraph、MCP 与检索评测的表述。这些能力不归入 ChigoTechStation。后者的词项加权不称 BM25 或交叉编码器重排，文档范围筛选不称多部门 ACL；单人、本地 Qdrant 的 PoC 不改写为企业高并发知识库。新项目未见自动化测试与系统评测文件，不宣称已完成其准确率评测。简历不写未经验证的上线网址，私有仓库需另备可访问展示资料。

| JD 筛选重点 | 新版呈现 |
| --- | --- |
| 企业 AI 应用、Prompt、结构化输出、结果校验 | 个人简介及一选项目：JD 匹配、初评复核、文档处理、信息提取、可复核摘要 |
| Python 与 FastAPI、React 全栈 | 技能单列，RAG 与模拟面试展示 Python / FastAPI，一选展示 React / TypeScript，API 平台展示 Next.js |
| RAG 全链路 | 第一重点项目展开解析、清洗分块、向量化、索引、混合检索、RRF、可选重排、来源及引用 |
| Agent、LangGraph、Function Calling、MCP | 机制掌握写入技能，固定工作流及 MCP 对应 RAG 项目，受控业务工具对应 Hire CLI |
| 数据库、消息及异步任务 | PostgreSQL / pgvector、MySQL、Redis、Kafka；异步字段更新、事务 outbox、失败重试 |
| 测试、日志、部署与安全 | 检索回归、可选 Langfuse、数据库集成测试、CI、Docker、蓝绿、日志、鉴权、租户隔离及脱敏 |

没有将通用知识改写为未发生的历史项目：医药行业交付、企业生产 RAG 的多部门 ACL、Milvus / LlamaIndex 使用、Prompt 注入防护已生产落地等均未添加。个人 RAG 保持项目归属，12 条合成查询不宣称生产准确率。Java / Go 企业经历没有改成 Python 实现。

只读参考：11/26 AI 应用与 Agent 版；此前完整简历及个人职责确认；本地 resume-agent-demo README、chunking.py、graph.py、retriever.py、api.py 和 clients.py 中的分块、来源信息、检索及超时等实现。截图中的岗位要求仅用于内容排序与关键词对齐，不当作本人已经交付这些业务的证据。

保留参考文件版式与其他包组件。最终 PDF 和 Word 全文逐段核对，所有页逐页检查。机器校验见导出校验 JSON。技能从“在学”改为掌握，不以复习状态替代能力展示，也不承诺筛选一定通过。
