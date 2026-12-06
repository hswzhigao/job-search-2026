# 2026 求职与技术研修

面向 Java 后端、AI 应用开发和工程交付的学习站。以工程案例串起原理学习、可复现实验、闭卷验收和模拟面试。

## 目录

- [在线学习](#在线学习)
- [系统架构](#系统架构)
- [学习流程](#学习流程)
- [AI 追问流程](#ai-追问流程)
- [仓库目录](#仓库目录)
- [本地运行](#本地运行)
- [作品与求职资料](#作品与求职资料)

## 在线学习

[打开学习首页](https://jobsearch.hhao1121.cn/)

| 入口 | 怎么学 | 在线页面 |
| --- | --- | --- |
| 高级 Agent 七天训练 | 从招聘工具接入出发，逐天练工具契约、混合检索、长任务恢复、上下文与权限、评估、灰度及设计评审 | [Agent 七天训练](https://jobsearch.hhao1121.cn/ai-agent-sprint/) |
| Java 后端研修 | 12 课覆盖 Java 机制、JVM、并发、Spring、MySQL、Redis、Kafka、交付和模型集成。每课有故障例、实验与闭卷自测 | [Java 后端研修](https://jobsearch.hhao1121.cn/java-learning/) |
| 题库与听学 | 自测 186 题，含 32 道定向题。Java 专题另有复习题库和沿原录音分章的听学内容 | [Java 题库](https://jobsearch.hhao1121.cn/java-ai-review/) · [Java 播客](https://jobsearch.hhao1121.cn/java-podcast/) |
| 模拟面试 | 教学陪练、真实模拟、问题助手。支持语音转写、截图与 PDF 导入，模型可结合本场材料和已有问答 | [模拟面试](https://jobsearch.hhao1121.cn/mock-interview/) |
| 岗位冲刺 | 先练岗位相关题，再回到可复核的项目证据和技术讲解 | [达观数据二面](https://jobsearch.hhao1121.cn/daguan-second-round/) · [FDE 复习](https://jobsearch.hhao1121.cn/fde-review/) |

课程和自评支持本地记录。学习首页从当前浏览器读取两条学习路径的进度。需要保存面试会话、复盘或调用 AI 时使用服务端 API。线上私人页面使用站点登录，模型和语音等相关 API 使用单独的访问令牌。

## 系统架构

```mermaid
flowchart LR
    U["用户浏览器"] --> N["Nginx / HTTPS"]
    N --> W["静态学习站"]
    W --> H["首页 · Agent · Java · 题库和播客"]
    H --> B[("浏览器存储 · 课程进度")]
    N --> F["FastAPI · API 鉴权"]
    F --> D[("MySQL · 会话、自测、笔记")]
    F --> L["模型服务 · 点评、追问和总结"]
    F --> A["语音生成 · TTS"]
    F --> O["PDF 提取与截图 OCR"]
    M["Markdown / JSON / 音频"] --> W
```

Java 课程的实验与自测可在静态页面中学习；需要实时模型、服务端语音和附件识别时再连接后端。线上部署结构和依赖见 [网页说明](web/README.md) 与 [后端说明](server/README.md)。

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

## AI 追问流程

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
    A->>D: 读取同场材料与历史
    A->>L: 发送当前问题和相关会话上下文
    L-->>A: 口述回答与技术讲解
    A->>D: 按版本提交新轮次
    A-->>B: 返回回答，可请求朗读
```

## 仓库目录

| 路径 | 用途 |
| --- | --- |
| [web/](web/) | 学习首页、专题和静态交互 |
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

需要会话 API、模型、语音和附件提取时，按 [后端说明](server/README.md) 配置。API 令牌和模型密钥由部署环境提供。

## 作品与求职资料

- **简历检索作品**：以合成数据演示 RAG 混合检索、LangGraph 编排和 MCP。小样本结果用于验证过程和观察坏案例。[代码](https://github.com/hswzhigao/resume-agent-demo) · [在线演示](https://hhao1121.cn/demo/)
- **定向准备**：先练岗位必考和项目问答，再按面试反馈更新自评和投递策略。[32 道定向题](self-test/08-定向求职必练.md) · [准备与投递](interview/2026-11-15/7天面试准备与投递.md) · [技能自评矩阵](assessment/技能自评矩阵.md)
- **求职跟进**：结合岗位差距选简历方向，用投递表记录进度。[岗位与差距](roles/) · [简历入口](resume/README.md) · [投递追踪](plan/投递追踪.md)
