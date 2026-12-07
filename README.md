# 求职研习｜Java 程序员转 AI Agent 开发与 FDE

**Job Search Studio** 是一套面向求职者的 AI 求职工作台，适合准备 **Java 后端转 AI 应用开发、AI Agent 开发或 FDE** 的工程师。用 AI 简历优化和 JD 匹配找出能复用的后端经验与需要补足的项目证据，再通过技术学习、闭卷自测和 AI 模拟面试验证准备效果。

[在线体验](https://jobsearch.hhao1121.cn/) · [简历管理](https://jobsearch.hhao1121.cn/?view=resumes) · [JD 匹配分析](https://jobsearch.hhao1121.cn/?view=match) · [AI 模拟面试](https://jobsearch.hhao1121.cn/mock-interview/)

进入工作台和课程前需要登录。

## 目录

- [转岗路线](#转岗路线)
- [从上传简历到模拟面试](#从上传简历到模拟面试)
- [面试题与技术学习](#面试题与技术学习)
- [技术栈与 OCR](#技术栈与-ocr)
- [系统架构](#系统架构)
- [RAG 架构](#rag-架构)
- [账号与登录流程](#账号与登录流程)
- [学习流程](#学习流程)
- [模拟面试架构](#模拟面试架构)
- [个人模型、简历与听学](#个人模型简历与听学)
- [多用户与简历架构规划](#多用户与简历架构规划)
- [仓库目录](#仓库目录)
- [本地运行](#本地运行)
- [关联项目与检索评测](#关联项目与检索评测)

## 转岗路线

先用一份目标 JD 对照简历，找出能讲清的真实案例和最需要补的技能。如果 Spring、数据库或并发仍是面试失分项，可先用 Java 后端研修做基线自测。[分析目标 JD](https://jobsearch.hhao1121.cn/?view=match) · [Java 后端研修](https://jobsearch.hhao1121.cn/java-learning/)

### Java 后端转 AI Agent 开发

把 API 设计、状态管理、超时和幂等经验用到 Agent 的工具调用与工作流上，重点补 RAG、上下文管理和效果评估。挑一个熟悉的业务场景，实现一个能检索、调用工具并在失败时结束或转人工的 Demo。面试前用一组样例对比检索结果，并演示一次工具超时后的处理过程。[开始 Agent 七天训练](https://jobsearch.hhao1121.cn/ai-agent-sprint/)

### Java 后端转 FDE

FDE（Forward Deployed Engineer，前线部署工程师）通常围绕客户的实际场景做需求澄清、原型验证、系统集成与上线交付。选一个企业知识库或业务系统集成场景，写下验收标准，做一个可演示的 PoC，再演练接口联调、异常排查和上线验收。面试时用真实项目讲清客户需求、自己的责任、交付取舍和验收结果。[对照 FDE 岗位 JD](https://jobsearch.hhao1121.cn/?view=match) · [练习交付追问](https://jobsearch.hhao1121.cn/mock-interview/)

## 从上传简历到模拟面试

### AI 简历优化与 PDF 导出

一次最多导入 5 份 PDF 简历，支持断点续传、原件预览和历史版本。简历改写结合 HR 建议、目标岗位和参考模板，生成可编辑草稿。确认后可以导出 PDF 投递版。[打开简历管理](https://jobsearch.hhao1121.cn/?view=resumes)

### JD 与简历匹配度分析

选择简历，粘贴招聘 JD 文字或截图，也可上传岗位 PDF。核对 OCR 识别结果后，查看职责、技能和项目证据的参考分。系统用 BGE 向量与关键词混合召回选中简历的片段，报告中的证据可定位到原文，便于核对缺口和优先修改项。[分析 JD 匹配度](https://jobsearch.hhao1121.cn/?view=match)

### AI 模拟面试与复盘

从匹配结果带着简历和 JD 开始面试。支持教学陪练、真实模拟和问题助手，提供多轮追问、作答点评与待复练知识点。可以用麦克风转写问题，也可以播放参考答案。[开始模拟面试](https://jobsearch.hhao1121.cn/mock-interview/)

## 面试题与技术学习

做一次基线自测，根据面试失分点选课，做实验并闭卷复答，再用陌生题检查能否迁移。

- **Java 后端面试学习**覆盖 JVM、并发、Spring、MySQL、Redis、Kafka 和模型集成，包含可运行实验、闭卷题和逐题朗读。[Java 后端研修](https://jobsearch.hhao1121.cn/java-learning/)
- **AI 应用和 Agent 面试训练**覆盖工具调用契约、混合检索、上下文、权限、长任务恢复、评估和灰度发布。[Agent 七天训练](https://jobsearch.hhao1121.cn/ai-agent-sprint/)
- **PDF 知识库与 RAG 问答**支持上传文字或扫描 PDF，按账号保存资料。选择某份 PDF 或搜索全部资料，问答结果可跳到原件对应页。[PDF 学习资料库](https://jobsearch.hhao1121.cn/?view=library)

## 技术栈与 OCR

| 层 | 技术 | 负责的工作 |
| --- | --- | --- |
| 前端 | Vue 3、Composition API、Vite | 登录、个人工作台、模拟面试及附件编辑。课程和播客由静态网页提供 |
| 网关 | Nginx、HTTPS | 页面会话校验、静态资源和 API 反向代理 |
| API 与存储 | Python、FastAPI、Pydantic、SQLAlchemy、MySQL | 账号资料、会话所有权、输入校验和版本冲突检测 |
| 登录 | Argon2id、Google OpenID Connect、会话 Cookie | 本站密码与图片验证码登录，Google 首次授权自动建站内账号 |
| 检索与编排 | BGE、FastEmbed、Qdrant、RRF、LangGraph | PDF 问答引用原件页码，JD 匹配按简历版本检索并核对引用 |
| 模型 | HTTPX、OpenAI 兼容 Chat Completions | 处理面试提问、点评、复盘和结构化参考回答。个人 API Key 由服务端使用 Fernet 加密保存 |
| PDF 与附件 | ReportLab、Tesseract、Poppler | 原件预览、版本导出、截图 OCR、PDF 文本层与扫描页转图 |
| 语音 | Web Speech API、Edge TTS、FFmpeg、HTML Audio | 浏览器转写成可编辑文字，服务端合成并合并连续 MP3；合成失败时可回退到浏览器朗读 |

### 附件识别链路

- **截图**使用本机 Tesseract，语言为 `chi_sim+eng`，支持 PNG、JPEG 和 WebP。图片原文件不发送给回答模型。
- **PDF**先用 Poppler 的 `pdfinfo` 检查页数，再用 `pdftotext -layout` 提取文本层。对文本很少的页，用 `pdftoppm` 转成 PNG 后再调用 Tesseract。一个 PDF 可以同时含有文字页和扫描页。
- **会话材料**返回可编辑文本。提交后可随会话保存在数据库，模型收到的是确认后的文字。单个附件限制为 10 MB，PDF 最多 8 页；临时附件随提取结束清理。复杂双栏、扫描模糊、数字或中英文混排时需要核对识别结果。

## 系统架构

```mermaid
flowchart LR
    B["用户浏览器"] --> N["Nginx · HTTPS"]
    N -->|"会话校验"| F["FastAPI"]
    N --> V["Vue 3 · 登录、个人工作台、模拟面试"]
    N --> W["静态课程 · Agent / Java"]
    W --> P[("本地课程进度 · 按账号")]
    V -->|"同源账号 API"| F
    V --> P2["简历管理 · JD 匹配 · 个人模型"]
    F <-->|"授权码与身份资料"| G["Google OIDC"]
    F --> D[("MySQL · 用户、会话、面试、模型配置与简历版本")]
    F --> L["模型 · 出题、答题与复盘"]
    F --> A["edge-tts · 音频"]
    F --> G2["BGE · PDF 与简历片段向量化"]
    G2 --> Q[("Qdrant · 账号隔离的 PDF 学习索引")]
    G2 --> R["RRF · JD 简历证据融合"]
    R --> M["LangGraph · 评分与引用校验"]
    F --> E["ReportLab · 简历 PDF 导出"]
    F --> O["Poppler · PDF 解析"]
    O -->|"扫描页"| T["Tesseract · OCR"]
    F -->|"图片"| T
```

线上部署与本地运行见 [网页说明](web/README.md) 和 [后端说明](server/README.md)。

## RAG 架构

### PDF 知识库问答

上传 PDF 后按页提取文字并分块，扫描页通过 Tesseract OCR 识别。提问时按当前账号和所选文档范围从 Qdrant 召回片段。模型使用这些片段生成答案，用户可以打开原件对应页核对来源。模型未配置或生成失败时，仍可查看命中的原文片段。

```mermaid
flowchart LR
    Pdf["上传学习 PDF"] --> Extract["Poppler 提取文字 · 扫描页用 Tesseract"]
    Pdf --> Mysql[("MySQL · PDF 原件与账号归属")]
    Extract --> Chunk["按页分块 · 保留页码"] --> Embed["BGE 向量化"]
    Embed --> Qdrant[("Qdrant · 向量、片段与页码")]
    Ask["提问 · 可选择单份 PDF"] --> Query["BGE 问题向量"] --> Search["按账号和授权文档过滤检索"]
    Mysql --> Search
    Qdrant --> Search
    Search --> Sources["命中片段与页码"]
    Search -->|"无匹配片段"| NoMatch["返回无匹配"]
    Sources --> Generate["模型基于片段回答"] --> Response["答案与来源"]
    Sources -->|"未配置模型或生成失败"| Response2["仅显示原文来源"]
```

### JD 匹配的简历证据检索

每次仅对当前账号选中简历的最新版本做召回。关键词和 BGE 语义两路结果用 RRF（倒数排名融合）合并。LangGraph 串联检索、模型评分和引用校验。校验时会剔除无法在召回片段中找到原文的匹配项。BGE 不可用时回退到关键词召回。

```mermaid
flowchart LR
    Input["JD 与当前账号的选中简历"] --> Version["读取简历最新版本并分块"]
    subgraph Graph["LangGraph 工作流"]
        Keywords["关键词召回"] --> Rrf["RRF 融合"]
        Semantic["BGE 语义召回"] --> Rrf
        Rrf --> Score["模型按 JD 和证据片段评分"]
        Score --> Verify["逐条校验匹配引用原文"]
    end
    Version --> Keywords
    Version --> Semantic
    Verify --> Report["评分、简历版本、证据和修改建议"]
```

实现见 [PDF 知识库](server/app/learning_library.py)、[混合召回与 RRF](server/app/evidence_retrieval.py) 和 [JD 匹配工作流](server/app/resume_match.py)。

## 账号与登录流程

```mermaid
flowchart TD
    Visit["访问工作台或受保护模块"] --> Session{"本站会话有效？"}
    Session -->|是| Home["首页 · 可用模块与个人面试"]
    Session -->|否| Login["站内登录页"]
    Login -->|"用户名、密码和图形验证码"| Password["校验凭据或注册本站账号"]
    Login -->|"使用 Google"| OAuth["Google 授权并返回授权码"]
    OAuth --> Verify["验证授权状态与身份声明"]
    Verify --> Lookup["以 issuer + sub 查找绑定账号"]
    Lookup --> Profile["创建或更新用户资料 · 保持内部用户 ID"]
    Password --> Cookie["签发本站会话 Cookie"]
    Profile --> Cookie
    Cookie --> Home
```

Google 登录优先用已验证邮箱的 `@` 前缀生成站内用户名。重名时添加后缀，邮箱前缀不可用时生成兜底用户名。姓名或昵称、邮箱和邮箱验证状态保存在用户表，登录后可在账号设置查看。面试数据继续关联内部用户 ID。Google 账号用签发方和 `sub` 识别，邮箱变更后的登录仍关联同一账号。[Google OpenID Connect](https://developers.google.com/identity/openid-connect/openid-connect)

## 学习流程

```mermaid
flowchart TD
    Home["求职工作台"] --> CV["导入并完善简历"]
    CV --> Match["分析 JD 与简历匹配度"]
    Match -->|"回到简历补足证据"| CV
    Match -->|"进入面试准备"| Choose{"选择准备方向"}
    Choose --> Agent["Agent 七天训练"]
    Choose --> Java["Java 后端研修"]
    Agent --> Learn["学习机制与案例"]
    Java --> Learn
    Learn --> Lab["工程推演或实验"]
    Lab --> Check["闭卷作答与证据"]
    Check --> Done{"验收通过？"}
    Done -->|是| Interview["做题或模拟面试"]
    Done -->|需补练| Learn
    Interview --> Review["按失分点回课复练"]
    Review --> Home
```

Agent 课程使用首尾同题复测和陌生场景评审。Java 课程按机制、实验、自测推进。训练结果结合具体用例、代码或日志复核。

## 模拟面试架构

| 模式 | 会话行为 |
| --- | --- |
| 教学陪练 | 模型出题，作答后返回评分、解释和下一题策略 |
| 真实模拟 | 先完成问答，结束后集中展示讲解和复盘 |
| 问题助手 | 用户输入或语音转写问题，模型结合本场 JD、简历、补充说明和最近 8 轮问答生成回答，更早轮次保留题目片段 |

会话由后端编排并保存到 `interview_session`，`interview_ownership` 保存账号归属。请求先按会话归属读取当前版本和材料，再调用模型并校验结构化结果，最后用版本条件写入。多个标签页同时更新时，较晚的旧版本写入会收到冲突响应，由前端重新读取会话。问题助手从当前会话组织 JD、简历和问答上下文。

模拟面试的 Vue 3 前端由会话与 API 状态、材料输入组件、面试会话组件、语音 composable 组成。麦克风识别依赖浏览器能力，识别文本经用户检查后再提交给后端。

```mermaid
sequenceDiagram
    participant B as 浏览器
    participant A as FastAPI
    participant D as 会话存储
    participant L as 模型服务
    opt 导入截图或 PDF
        B->>A: 上传材料
        A-->>B: 返回可编辑提取文本
    end
    B->>B: 可选麦克风转写，核对问题
    B->>A: 提交问题、追加材料与会话版本
    A->>D: 按账号归属读取同场材料与历史
    A->>L: 发送当前问题和相关会话上下文
    L-->>A: 口述回答与技术讲解
    A->>D: 按版本提交新轮次
    A-->>B: 返回回答，可请求朗读
```

## 个人模型、简历与听学

- [个人模型与额度](https://jobsearch.hhao1121.cn/?view=model)支持 OpenAI 兼容的公网 HTTPS 地址、模型名称和加密保存的 API Key。个人模型默认排在本人模拟面试与简历改写的模型列表首位。连接测试只发测试文字。
- [简历管理](https://jobsearch.hhao1121.cn/?view=resumes)支持 PDF、图片和文本，保留原始上传文件与可编辑的文字版本。新账号默认存 20 份，可以在首页设置。模拟面试可以选用或保存简历正文。AI 改写依据 HR 指南、用户要求和参考模板生成草稿，确认并保存后可下载版本 PDF。中断后在 24 小时内重选同一份 PDF 可接着上传。
- Agent、Java 课程支持选音色、生成连续音频、调节倍速和后台收听。Java 课程的知识点和自测题可以逐项播放。

## 多用户与简历架构规划

后续规划包括 Redis 读缓存、自定义模板排版、MCP 外部文档和 A2A 跨 Agent 任务。当前个人模型、简历、版本及面试的数据归属由 MySQL 和账号 API 管理。

[查看完整架构、MCP 选型、A2A 拆分及分期验收](docs/architecture/accounts-resumes-agents.md)

## 仓库目录

| 路径 | 用途 |
| --- | --- |
| [docs/architecture/](docs/architecture/) | 账号、简历、模型与 Agent 协作设计 |
| [web/account/](web/account/) | Vue 3 登录、账号资料和工作台 |
| [web/](web/) | 课程、专题和静态交互 |
| [web/java-ai-review/](web/java-ai-review/) · [web/java-podcast/](web/java-podcast/) | Java 题库、术语、播客和讲义 |
| [web/mock-interview/](web/mock-interview/) · [server/](server/) | 模拟面试界面、模型接口、数据存储和测试 |
| `self-test/` | 课程题库与逐题讲解 |

## 本地运行

在仓库根目录启动静态服务。

```bash
python3 -m http.server 8080 --directory web
```

打开 [本地首页](http://localhost:8080/) 浏览仓库中的题库与资料。高级 Agent 和 Java 研修课程从上方在线入口进入。Java 的独立实验基于 JDK 17+，下载后可用 `java 文件名.java` 运行。修改自测题源文件后，按 [网页构建说明](web/README.md) 重新生成首页。在线服务有独立发布流程。

需要运行登录与工作台时，先按后端说明启动服务，再在 `web/account/` 运行 `npm ci` 和 `npm run dev`。已有账号数据库升级时先执行资料字段迁移。模型密钥和 OAuth 凭据由部署环境提供。[后端说明](server/README.md)

## 关联项目与检索评测

- **PDF 知识库**复用按页切分、BGE 检索与 Qdrant 的路径。原件和索引按账号管理，文本抽取增加扫描页 OCR。[ChigoTechStation](https://github.com/hswzhigao/chigoTechStation)
- **简历证据检索**复用向量与关键词混合召回、RRF 和 LangGraph 流程。检索范围为本次选中的简历版本，输出的证据逐条校验是否出现在引用片段里。[Resume Agent Demo](https://github.com/hswzhigao/resume-agent-demo)

从 `server/` 运行 `python -m scripts.evaluate_resume_retrieval -k 3` 可复跑合成简历检索，查看 Hit@3、MRR@3 和各题排名。PDF 知识库索引和 BGE 模型部署说明见 [后端文档](server/README.md)。
