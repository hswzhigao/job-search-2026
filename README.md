# 2026 求职与技术研修

面向 Java 后端、AI 应用开发和工程交付的学习站。以工程案例串起原理学习、可复现实验、闭卷验收和模拟面试。

## 目录

- [在线学习](#在线学习)
- [技术栈与 OCR](#技术栈与-ocr)
- [系统架构](#系统架构)
- [账号与登录流程](#账号与登录流程)
- [学习流程](#学习流程)
- [模拟面试架构](#模拟面试架构)
- [多用户与简历架构规划](#多用户与简历架构规划)
- [仓库目录](#仓库目录)
- [本地运行](#本地运行)
- [作品与求职资料](#作品与求职资料)

## 在线学习

[打开学习首页](https://jobsearch.hhao1121.cn/) · [本站账号注册与登录](https://jobsearch.hhao1121.cn/account/)

| 入口 | 怎么学 | 在线页面 |
| --- | --- | --- |
| 高级 Agent 七天训练 | 从招聘工具接入出发，逐天练工具契约、混合检索、长任务恢复、上下文与权限、评估、灰度及设计评审 | [Agent 七天训练](https://jobsearch.hhao1121.cn/ai-agent-sprint/) |
| Java 后端研修 | 12 课覆盖 Java 机制、JVM、并发、Spring、MySQL、Redis、Kafka、交付和模型集成。每课有故障例、实验与闭卷自测 | [Java 后端研修](https://jobsearch.hhao1121.cn/java-learning/) |
| 题库与听学 | 自测 186 题，含 32 道定向题。Java 专题另有复习题库和沿原录音分章的听学内容 | [Java 题库](https://jobsearch.hhao1121.cn/java-ai-review/) · [Java 播客](https://jobsearch.hhao1121.cn/java-podcast/) |
| 模拟面试 | 教学陪练、真实模拟、问题助手。支持语音转写、截图与 PDF 导入，模型可结合本场材料和已有问答 | [模拟面试](https://jobsearch.hhao1121.cn/mock-interview/) |
| 岗位冲刺 | 先练岗位相关题，再回到可复核的项目证据和技术讲解 | [达观数据二面](https://jobsearch.hhao1121.cn/daguan-second-round/) · [FDE 复习](https://jobsearch.hhao1121.cn/fde-review/) |

工作台汇总当前账号可用的模块和近期面试。课程进度按账号保存在当前浏览器。账号版面试、提取材料、模型和语音通过本站会话访问，旧资料入口沿用归档权限。

## 技术栈与 OCR

| 层 | 技术 | 负责的工作 |
| --- | --- | --- |
| 前端 | Vue 3、Composition API、Vite | 登录、个人工作台、模拟面试及附件编辑。课程和播客由静态网页提供 |
| 网关 | Nginx、HTTPS | 页面会话校验、静态资源和 API 反向代理 |
| API 与存储 | Python、FastAPI、Pydantic、SQLAlchemy、MySQL | 账号资料、会话所有权、输入校验和版本冲突检测 |
| 登录 | Argon2id、Google OpenID Connect、会话 Cookie | 本站密码与图片验证码登录，Google 首次授权自动建站内账号 |
| 模型 | HTTPX、OpenAI 兼容 Chat Completions、DeepSeek | 处理面试提问、点评、复盘和结构化参考回答。模型凭据由服务端管理 |
| 附件识别 | Tesseract 5.3.4（简体中文与英文）、Poppler 24.02 | 截图 OCR、PDF 文本层读取和扫描页转图 |
| 语音 | 浏览器 Web Speech API、edge-tts、HTML Audio | 浏览器转写成可编辑文字，服务端合成朗读音频；合成失败时可回退到浏览器朗读 |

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
    F <-->|"授权码与身份资料"| G["Google OIDC"]
    F --> D[("MySQL · 用户资料、身份绑定、会话与面试归属")]
    F --> L["模型 · 出题、答题与复盘"]
    F --> A["edge-tts · 音频"]
    F --> O["Poppler · PDF 解析"]
    O -->|"扫描页"| T["Tesseract · OCR"]
    F -->|"图片"| T
```

线上部署与本地运行见 [网页说明](web/README.md) 和 [后端说明](server/README.md)。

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
    Home["学习首页"] --> Choose{"选择准备方向"}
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

会话由后端编排并保存到 `interview_session`，`interview_ownership` 保存账号归属。请求先按会话归属读取当前版本和材料，再调用模型并校验结构化结果，最后用版本条件写入。多个标签页同时更新时，较晚的旧版本写入会收到冲突响应，由前端重新读取会话。问题助手直接组织同场上下文；达观二面备考页另有基于手册段落的检索问答。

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

## 多用户与简历架构规划

本站账号、Google 登录、登录后工作台和面试归属已实现。下一阶段计划上线个人简历库和首页模型配置。简历库拟支持独立上传、编辑、版本保存、删除及面试上传同步，每个账号默认 20 份独立简历。

规划中的专用简历 Agent 根据原简历、HR 指南、用户要求和模板生成改写草稿、差异与排版预览，由用户确认后保存版本。Redis 加速个人列表与任务状态读取。跨 Agent 协作先从「用确认过的简历版本练面试」开始。

[查看完整架构、MCP 选型、A2A 拆分及分期验收](docs/architecture/accounts-resumes-agents.md)

## 仓库目录

| 路径 | 用途 |
| --- | --- |
| [docs/architecture/](docs/architecture/) | 账号、简历、模型与 Agent 协作设计 |
| [web/account/](web/account/) | Vue 3 登录、账号资料和工作台 |
| [web/](web/) | 课程、专题和静态交互 |
| [web/java-ai-review/](web/java-ai-review/) · [web/java-podcast/](web/java-podcast/) | Java 题库、术语、播客和讲义 |
| [web/mock-interview/](web/mock-interview/) · [server/](server/) | 模拟面试界面、模型接口、数据存储和测试 |
| [self-test/](self-test/) · [interview/](interview/) | 原始题库、项目口述和岗位复盘 |
| [resume/](resume/) · [简历升级/](简历升级/) | 按方向归档的简历和修改依据 |
| [roles/](roles/) · [assessment/](assessment/) · [plan/](plan/) | 目标岗位、自评、投递跟进和工作方式评估 |

## 本地运行

在仓库根目录启动静态服务。

```bash
python3 -m http.server 8080 --directory web
```

打开 [本地首页](http://localhost:8080/) 浏览仓库中的题库与资料。高级 Agent 和 Java 研修课程从上方在线入口进入。Java 的独立实验基于 JDK 17+，下载后可用 `java 文件名.java` 运行。修改自测题源文件后，按 [网页构建说明](web/README.md) 重新生成首页。在线服务有独立发布流程。

需要运行登录与工作台时，先按后端说明启动服务，再在 `web/account/` 运行 `npm ci` 和 `npm run dev`。已有账号数据库升级时先执行资料字段迁移。模型密钥和 OAuth 凭据由部署环境提供。[后端说明](server/README.md)

## 作品与求职资料

- **简历检索作品**：以合成数据演示 RAG 混合检索、LangGraph 编排和 MCP。小样本结果用于验证过程和观察坏案例。[代码](https://github.com/hswzhigao/resume-agent-demo) · [在线演示](https://hhao1121.cn/demo/)
- **定向准备**：先练岗位必考和项目问答，再按面试反馈更新自评和投递策略。[32 道定向题](self-test/08-定向求职必练.md) · [准备与投递](interview/2026-11-15/7天面试准备与投递.md) · [技能自评矩阵](assessment/技能自评矩阵.md)
- **求职跟进**：结合岗位差距选简历方向，用投递表记录进度。[岗位与差距](roles/) · [简历入口](resume/README.md) · [投递追踪](plan/投递追踪.md)
