# 求职研习｜Java 程序员转 AI Agent 开发与 FDE

**Job Search Studio** 是一套面向求职者的 AI 求职工作台，适合准备 **Java 后端转 AI 应用开发、AI Agent 开发或 FDE** 的工程师。用 AI 简历优化和 JD 匹配找出能复用的后端经验与需要补足的项目证据，再通过技术学习、闭卷自测和 AI 模拟面试验证准备效果。

[在线体验](https://jobsearch.hhao1121.cn/) · [简历管理](https://jobsearch.hhao1121.cn/?view=resumes) · [JD 匹配分析](https://jobsearch.hhao1121.cn/?view=match) · [AI 模拟面试](https://jobsearch.hhao1121.cn/mock-interview/)

[作者与项目经历](https://jobsearch.hhao1121.cn/about/) · [免登录交互演示](https://jobsearch.hhao1121.cn/demo/) · [技术架构与源码](https://jobsearch.hhao1121.cn/architecture/)

访客打开首页即可查看作品。演示使用虚构样本和预设分支，不请求模型或读取账号数据。登录后首页仍为工作台，个人简历、面试与课程需要登录。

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

把 API 设计、状态管理、超时和幂等经验用到 Agent 的工具调用与工作流上，重点补 RAG、上下文管理和效果评估。挑一个熟悉的业务场景，实现一个能检索、调用工具并在失败时结束或转人工的 Demo。面试前用一组样例对比检索结果，并演示一次工具超时后的处理过程。[开始 Java 转 AI · 21 天项目实战](https://jobsearch.hhao1121.cn/ai-agent-sprint/)

建议按 7 个专题推进，每个专题分 3 次练习。先预测两种输入的差异，再对照项目源码补 Python 函数，最后闭卷回答追问。可按个人节奏中断和恢复。[旧版七天训练和原记录](https://jobsearch.hhao1121.cn/ai-agent-sprint/advanced.html) 仍可访问。

| 阶段 | 项目练习 | 可演示成果 |
| --- | --- | --- |
| 第 1–6 天 | FastAPI 请求模型、递归切分 | 解释 422 与业务校验的区别，预测 420/421 字切分结果 |
| 第 7–15 天 | 词项交集、BGE、RRF、Qdrant 过滤 | 对比术语与改写查询，解释无命中和跨账号隔离 |
| 第 16–21 天 | LangGraph 引用校验、只读工具条件图 | 复现错误引用和超时，完成 FastAPI 端到端演示 |

### 每日练习与错题订正

每天 12 道单选题，21 天共 [252 道题、84 个考点](web/account/src/quiz-bank.json)。每个考点分别练基础辨析、代码与推演、场景排障。可以先做一组 4 题，点题号回看或切换组别。选择后显示答案、理由、解题提示和知识点，可听讲解或带着本题和自己的选项追问助教。基础解析无需配置模型。

当天错题可以单独重做。从第 2 天起，可从第 1 天到当天抽 12 题混练，优先抽各天未订正的题。每日练习、混练共用每题的首次作答记录和最新订正状态。成绩按账号保存在当前浏览器，独立于项目实操进度和最后的换题复测。

`POST /api/workspace/practice/run` 只接受预设专题和样例编号。服务器不运行学员输入的代码。网页提供本地练习文件，参考实现位于 [interview_lab.py](web/account/src/interview_lab.py)。本地测试登记只检查粘贴的 PASS 行。教学图使用模拟工具和固定候选，不能视为生产模型自主选工具。进度和复盘文字按账号留在当前浏览器，录音仅临时回听。主动请求点评时 `/api/workspace/practice/coach` 将本课事实和本轮文字交给所选模型。

### 卡住时在练习页提问

点「我卡住了」即可查看对应步骤的示范。实验、Python 实操、口述和项目题分别保留本页对话。配置模型后，可把脱敏报错或问题发给学习助教。请求由 `POST /api/workspace/practice/tutor` 处理，包含本步教材、用户输入和同一步最近三轮问答。切换专题不混用对话，刷新后对话清空。练习项目代码和完整测试仍在本地运行。

JD 缺口按关键词关联到预设项目题，复测错题也能进入补练。简历未体现的能力可能已经会了，可先试着独立演示。项目记录由学员填写，保存在本机浏览器。素材草稿不自动写入简历，不代表能力认证。

### Java 后端转 FDE

FDE（Forward Deployed Engineer，前线部署工程师）通常围绕客户的实际场景做需求澄清、原型验证、系统集成与上线交付。选一个企业知识库或业务系统集成场景，写下验收标准，做一个可演示的 PoC，再演练接口联调、异常排查和上线验收。面试时用真实项目讲清客户需求、自己的责任、交付取舍和验收结果。[对照 FDE 岗位 JD](https://jobsearch.hhao1121.cn/?view=match) · [练习交付追问](https://jobsearch.hhao1121.cn/mock-interview/)

## 从上传简历到模拟面试

### AI 简历优化与 PDF 导出

一次最多导入 5 份 PDF 简历，支持断点续传、原件预览和历史版本。在「AI 改写」选择综合优化、突出项目贡献、精简表达或匹配岗位。可带入体检建议、JD 匹配结果或参考写作风格。每轮最多 8 条建议，对照原文查看理由，取消勾选可保留原句，也可直接编辑改文。预览合并后的全文，再带回编辑区或另存新版本并导出 PDF。[打开简历管理](https://jobsearch.hhao1121.cn/?view=resumes)

### 简历体检和 PDF 预览

上传或打开简历后，浏览器按 9 项文本规则检查联系方式、岗位方向、栏目结构、经历时间、个人贡献、成果描述、量化证据、阅读负担和隐私风险。展开「查看建议」可核对分值。检查结果随编辑更新，本机记录当前账号的显示偏好。体检不调用模型，分数不代表录用概率。点击「带入 AI 改写」只填入修改要求，点击「生成修改建议」才会提交给所选模型。

预览按需加载本站 PDF.js，支持翻页和缩放。上传的 PDF 在 v1 默认展示原件，后续版本默认展示由 ReportLab 生成的已保存正文。切换后下载对应文件。原件保留上传时的版式，重新排版不复刻照片或分栏。

### JD 与简历匹配度分析

选择简历，粘贴招聘 JD 文字或截图，也可上传岗位 PDF。核对 OCR 识别结果后，查看职责、技能和项目证据的参考分。系统用 BGE 向量与关键词混合召回选中简历的片段，报告中的证据可定位到原文，便于核对缺口和优先修改项。[分析 JD 匹配度](https://jobsearch.hhao1121.cn/?view=match)

### AI 模拟面试与复盘

从匹配报告带入同一版简历、JD 和建议追问，核对后开始面试。支持教学陪练、真实模拟和问题助手，提供多轮追问、作答点评与待复练知识点。可以用麦克风转写问题，也可以播放参考答案。[开始模拟面试](https://jobsearch.hhao1121.cn/mock-interview/)

## 面试题与技术学习

做一次基线自测，根据面试失分点选课，做实验并闭卷复答，再用陌生题检查能否迁移。

- **Java 后端面试学习**覆盖 JVM、并发、Spring、MySQL、Redis、Kafka 和模型集成，包含可运行实验、闭卷题和逐题朗读。[Java 后端研修](https://jobsearch.hhao1121.cn/java-learning/)
- **AI 应用和 Agent 面试训练**覆盖项目对照实验、Python 编码、复盘追问与换题复测。[21 天项目实战](https://jobsearch.hhao1121.cn/ai-agent-sprint/)
- **PDF 知识库与 RAG 问答**支持上传文字或扫描 PDF，按账号保存资料。选择某份 PDF 或搜索全部资料，问答结果可跳到原件对应页。[PDF 学习资料库](https://jobsearch.hhao1121.cn/?view=library)

## 技术栈与 OCR

| 层 | 技术 | 负责的工作 |
| --- | --- | --- |
| 前端 | Vue 3、Composition API、Vite | 登录、工作台、模拟面试、附件编辑、Java 研修和 Agent 训练。播客和部分专题保留静态页面 |
| 网关 | Nginx、HTTPS | 页面会话校验、静态资源和 API 反向代理 |
| API 与存储 | Python、FastAPI、Pydantic、SQLAlchemy、MySQL | 账号资料、会话所有权、输入校验和版本冲突检测 |
| 登录 | Argon2id、Google OpenID Connect、会话 Cookie | 本站密码与图片验证码登录，Google 首次授权自动建站内账号 |
| 检索与编排 | BGE、FastEmbed、Qdrant、RRF、LangGraph | PDF 问答引用原件页码，JD 匹配按简历版本检索并核对引用 |
| 模型 | HTTPX、OpenAI 兼容 Chat Completions | 处理面试提问、点评、复盘和结构化参考回答。个人 API Key 由服务端使用 Fernet 加密保存 |
| PDF 与附件 | PDF.js、ReportLab、Tesseract、Poppler | 原件预览、版本导出、截图 OCR、PDF 文本层与扫描页转图 |
| [学习笔记](web/tech-notes/README.md) | Vue 3、CodeMirror 6、Web Worker、@mdgate/doc、@mdgate/docx、markdown-it | 在浏览器解析 Word 和 Markdown。图片以附件保存，正文只记录引用 |
| 语音 | Web Speech API、Edge TTS、FFmpeg、HTML Audio | 浏览器转写成可编辑文字，服务端合成并合并连续 MP3；合成失败时可回退到浏览器朗读 |

### 附件识别链路

- **截图**使用本机 Tesseract，语言为 `chi_sim+eng`，支持 PNG、JPEG 和 WebP。图片原文件不发送给回答模型。
- **PDF**先用 Poppler 的 `pdfinfo` 检查页数，再用 `pdftotext -layout` 提取文本层。对文本很少的页，用 `pdftoppm` 转成 PNG 后再调用 Tesseract。一个 PDF 可以同时含有文字页和扫描页。
- **会话材料**返回可编辑文本。提交后可随会话保存在数据库，模型收到的是确认后的文字。单个附件限制为 10 MB，PDF 最多 8 页；临时附件随提取结束清理。复杂双栏、扫描模糊、数字或中英文混排时需要核对识别结果。

## 系统架构

```mermaid
flowchart LR
    B["求职者"] --> N["Nginx · HTTPS 与受保护页面鉴权"]
    N --> A["Vue 3 工作台 · 简历、JD、资料库、账号与模型"]
    N --> I["Vue 3 模拟面试"]
    N --> W["Vue 3 · Java 研修与 Agent 训练"]
    N --> Notes["个人笔记"]
    Notes --> Nav
    W --> Courses["JSON 课文、实验和题库"]
    W --> Progress[("浏览器本地进度 · 按账号区分")]
    A --> Nav["共享导航与同源 API"]
    I --> Nav
    W --> Nav
    A <-->|"JD、分数、建议、追问"| Tab[("当前标签页 · 按账号和简历暂存")]
    Tab --> I
    Nav --> F["FastAPI · 会话校验与资源归属"]
    F <-->|"授权码与身份资料"| G["Google OIDC"]
    F --> D[("MySQL · 账号、模型配置、简历版本、面试与笔记")]
    F --> J["JD 匹配 · LangGraph"]
    J --> R["关键词与可选 BGE 召回、RRF 融合"]
    R --> S["模型评分与原文引用校验"]
    F --> P["PDF 资料库 · 按页分块"]
    P --> Q[("BGE 与 Qdrant · 按账号检索")]
    F --> L["模型 · 改写、面试、翻译与资料问答"]
    F --> E["ReportLab · PDF 导出"]
    F --> O["Poppler · 提取文字或转图"]
    O -->|"扫描页"| T["Tesseract · OCR"]
    F -->|"图片"| T
    F --> Audio["edge-tts · 音频"]
```

### 工作台与导航

- `web/account/src/Portal.vue` 解析既有页面地址，按需加载登录、简历、JD 匹配、模型设置和资料库。工作台根据近期面试和简历选择下一步操作。
- `web/account/src/Navigation.vue` 提供桌面导航和移动菜单。独立面试、课程和笔记页通过 `/account/navigation.js` 挂载同一组件，共用 `portal.css`。发布独立页面前先构建并部署完整的 `web/account/dist/`，包含动态分包与公共资源。
- `GET /api/workspace/navigation` 只提供身份摘要和授权模块。`GET /api/workspace/home` 另取最近 5 份简历摘要、最近 6 场面试和面试总数。各业务接口独立校验归属，课程进度按账号保存在当前浏览器。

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

匹配请求先校验简历归属，再按 `resume_revision` 读取选中的版本。旧客户端省略版本时默认读取最新版。指定版本不存在时返回 404。关键词和 BGE 语义两路结果用 RRF（倒数排名融合）合并。LangGraph 串联检索、模型评分和引用校验。校验时会剔除无法在召回片段中找到原文的匹配项。BGE 不可用时回退到关键词召回。

```mermaid
flowchart LR
    Input["JD 与当前账号的选中简历"] --> Version["校验归属、读取指定版本并分块"]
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
    Home --> Role{"内部 ID 是否为超级管理员？"}
    Role -->|是| Stats["只读访问统计 · 注册账号与登录记录"]
    Profile --> Cookie
    Cookie --> Home
```

Google 登录优先用已验证邮箱的 `@` 前缀生成站内用户名。重名时添加后缀，邮箱前缀不可用时生成兜底用户名。姓名或昵称、邮箱和邮箱验证状态保存在用户表，登录后可在账号设置查看。面试数据继续关联内部用户 ID。Google 账号用签发方和 `sub` 识别，邮箱变更后的登录仍关联同一账号。[Google OpenID Connect](https://developers.google.com/identity/openid-connect/openid-connect)

本地注册需填写邮箱，个人资料和 Google 登录使用相同的邮箱唯一约束。发生冲突时不会自动合并账号。超级管理员通过账号菜单进入“访问统计”，按北京时间查看访问、注册与成功登录记录。统计仅展示账号与访问元数据，简历、笔记和模拟面试仍按账号隔离。[配置与迁移](server/README.md#访问统计)

## 学习流程

### 从岗位要求到面试复盘

```mermaid
flowchart TD
    CV["选择已保存的简历版本"] --> JD["粘贴 JD 或核对附件识别结果"]
    JD --> Report["查看匹配分、原文证据与缺口"]
    Report -->|"按建议修改"| Edit["手动编辑或生成 AI 草稿"]
    Edit -->|"本人确认"| Save["保存为新版本"]
    Save -->|"带回原 JD"| Compare["重新分析 · 对比同一 JD 和模型选项下的分数"]
    Compare --> Report
    Report -->|"带入本次版本、JD 和追问"| Setup["核对材料并填写目标岗位"]
    Setup --> Practice["教学陪练或真实模拟"]
    Practice --> Summary["查看逐题得分和复盘要点"]
    Summary -->|"主动保存"| Note["个人笔记 · 补充反思或翻译"]
    Note -->|"回看逐题记录"| Summary
    Note --> Study["按薄弱点回课练习"]
```

[跨页材料传递](web/shared/match-brief.js)使用当前标签页的 `sessionStorage`。按账号和简历暂存最近一次分析的 JD、版本号、模型选项、分数、改写建议与追问。链接只携带标识和版本，正文从账号接口读取。材料失效时页面会提示手动补充。修改 JD、简历或模型会清除当前展示的旧结果。评分有波动，比较时请以具体证据为准。

复盘笔记使用面试会话 ID 作为当前账号下的笔记 ID，按 `revision=0` 创建。重复保存相同内容可直接返回原笔记。遇到手工编辑或删除后的版本冲突时保留原笔记。复盘正文包含得分、要点与回看链接，不附带原始材料全文。

### 课程与自测

```mermaid
flowchart TD
    Home["求职工作台"] --> Choose{"选择准备方向"}
    Choose --> Agent["Java 转 AI · 21 天实战"]
    Agent --> Experiment["固定样例对照实验"]
    Agent --> Help["我卡住了 · 分步示范"]
    Help -->|学员主动发送| Tutor["学习助教 · 当前步骤与最近三轮问答"]
    Gap["JD 缺口或复测错题"] --> Project["专项项目练习"]
    Project --> Proof["实测记录与面试追问"]
    Proof --> Material["个人项目素材 · 手动核实"]
    Experiment --> HandsOn["本地 Python 编码与测试"]
    HandsOn --> Recall["闭卷口述与换题复测"]
    Recall -->|可选文字点评| Coach["用户选择的模型"]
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

下图展示问题助手的请求过程。模拟面试的 Vue 3 前端由会话与 API 状态、材料输入组件、面试会话组件、语音 composable 组成。麦克风识别依赖浏览器能力，识别文本经用户检查后再提交给后端。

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

- [个人模型与额度](https://jobsearch.hhao1121.cn/?view=model)支持同一账号保存多个模型，预置 DeepSeek、OpenAI、OpenRouter，也可填写兼容 Chat Completions 的公网 HTTPS 基础地址。OpenRouter 填完整的厂商/模型 ID。个人列表与站点提供的模型分开展示，可逐条编辑、测试、删除及设为默认。密钥加密存储且不会回显，地址变化必须重新填写。测试只发送简短文字，可能产生费用。
- `/api/workspace/models` 管理本人的配置，`/api/workspace/providers` 向各业务模块提供可选项，个人默认模型排在首位。旧配置保留原有标识，新配置独立分配标识。切换默认值不影响历史面试，删除仍被引用的配置会使相关面试无法继续调用它。
- [学习笔记](https://jobsearch.hhao1121.cn/tech-notes/)支持在编辑时直接粘贴、查看和放大图片，可上传多个附件。在附件列表或预览窗口确认「删除原件」后，服务器会删除该附件及其全部分块。可在浏览器预览 PDF、Word 正文、TXT、Markdown 和图片。每份最多 100 MB，回收站保留附件。JSON 导出只备份笔记文字。
- [简历管理](https://jobsearch.hhao1121.cn/?view=resumes)支持 PDF、图片和文本，保留原始上传文件与可编辑的文字版本。新账号默认存 20 份，可以在首页设置。模拟面试可以选用或保存简历正文。AI 改写仅替换选中的原文片段，保存前请核对职责、技能和成果。正文变动后需要重新生成建议。中断后在 24 小时内重选同一份 PDF 可接着上传。
- Agent、Java 课程支持选音色、生成连续音频、调节倍速和后台收听。Java 课程的知识点和自测题可以逐项播放。

## 多用户与简历架构规划

后续规划包括 Redis 读缓存、自定义模板排版、MCP 外部文档和 A2A 跨 Agent 任务。当前个人模型、简历、版本及面试的数据归属由 MySQL 和账号 API 管理。

[查看完整架构、MCP 选型、A2A 拆分及分期验收](docs/architecture/accounts-resumes-agents.md)

## 仓库目录

| 路径 | 用途 |
| --- | --- |
| [docs/architecture/](docs/architecture/) | 账号、简历、模型与 Agent 协作设计 |
| [web/account/](web/account/) | Vue 3 登录、账号资料和工作台 |
| [web/account/src/courses/](web/account/src/courses/) | Java 后端研修、七天进阶训练的 Vue 组件、计时与验收 |
| [web/](web/) | 课程入口、专题、播客和静态交互 |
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
