# 求职研习前端

工作台使用站内会话，登录后访问 [工作台](https://jobsearch.hhao1121.cn/)。工作台和模拟面试分别打包，共用 `shared/workspace-api.js`、`shared/match-brief.js` 和导航。发布时先部署后端，再部署两套构建资源与个人笔记，最后切换页面入口。主流程和数据边界见[系统架构](../README.md#系统架构)。

在仓库根目录执行以下回归。前两步要求已安装对应项目依赖，浏览器测试需要可用的 Playwright 和 Chrome。脚本在浏览器内拦截请求，使用虚构的简历、评分和笔记，不调用真实模型。

```bash
npm --prefix web/account run build
npm --prefix web/mock-interview run build
node --test web/account/test-resume-check.mjs
node web/account/test-quiz.mjs
node web/test_access.cjs
node web/test_courses.cjs
node web/test_practice.cjs
node web/test_workspace_journey.cjs
```

预览依赖 `web/account/dist/pdfjs/` 的字体、CMap、解码器与许可文件。部署时保留该目录及 `assets/` 里的 PDF Worker。原件与生成版均通过同源账号接口读取，预览不依赖外部文档服务。

## Vue 课程与题库

| 页面 | Vue 入口 | 课程数据 |
| --- | --- | --- |
| Java 后端研修 | [JavaCourse.vue](account/src/courses/JavaCourse.vue) | [课程与学习路径](java-learning/courses.json) |
| 高级 Agent 七天训练 | [AgentCourse.vue](account/src/courses/AgentCourse.vue) | [训练计划](ai-agent-sprint/plan.json)、[讲义](ai-agent-sprint/guide.json)、[工程推演](ai-agent-sprint/engineering.json) |
| Java 转 AI · 21 天项目实战 | [Practice.vue](account/src/Practice.vue) | [实验](account/src/practice-lessons.json)、[每日题库](account/src/quiz-bank.json) |

前两页通过 [course.js](account/src/course.js) 按需加载当前课程。浏览器仍使用原来的课程地址、章节锚点和按账号区分的本地记录。每日题库按天分组，每天四个考点，每个考点依次为辨析、推演和排障。题目和课程的顺序关联历史答题记录，调整顺序时需迁移旧记录。

修改课程或 JSON 后，运行 `npm --prefix web/account run build`。先发布 `web/account/dist/` 到 `/account/`，保留 `assets/` 和 `course.js`、`navigation.js`、`practice.js`。再更新 `/java-learning/index.html` 和 `/ai-agent-sprint/advanced.html`，保留原样式、Java 实验文件和共享音频样式。无需单独请求 JSON。仅在 `web/` 开启静态服务时，需将 `/account/` 映射到构建目录才能使用课程。

## 归档题库与历史部署记录

2026-11-22：`/#overview` 为统一入口，关联四个面试／学习专题、技术笔记、工作方式评估、历史数据看板、最新完整简历、六份准备文档、AI 讲解与轮次工具，并保留八套题库进度。专题可直接在总览选择轨道播放已有完整 MP3；笔记、评估、看板与简历可生成后台音频。专题音频支持倍速、章节、下载与刷新后续听；打开独立页面使用新标签页，保留总览播放器。生成型音频准备完成并开始播放后再切后台，手机系统限制仍以设备表现为准。

把 `self-test/` 里的题目和讲解生成一个单文件网页，支持自测标记、进度统计和中文语音朗读。

2026-11-15：8 套 186 题，每题有详细讲解、口语回答和追问，可单独朗读回答。先看“定向求职必练”和“7天准备与投递”，原 7 套题号保留。答案直接维护在对应题目后，不再以独立的旧 AI 15 题文件作为数据源。

- 正式线上入口：[面试自测与求职准备](https://jobsearch.hhao1121.cn/)（需 HTTP Basic Auth 登录）
- 2026-11-15 更新内容：186 题、详细讲解与口语回答、定向面试准备、多轮自测与 AI 点评、服务器自然人声朗读
- 2026-11-16 连通性检查：站点返回 HTTP 401 登录认证，`/api/health` 返回 `{"ok":true}`；本地生成不会自动部署，发布步骤见 [后端 README](../server/README.md#部署服务器-hhao1121cn)
- 2026-11-17：[沪上阿姨面试后专项学习](https://jobsearch.hhao1121.cn/learning-agent-20261117/)（16 个专题、四个教学实验、七天计划与连续听学；独立于面试准备页）
- [学习笔记](https://jobsearch.hhao1121.cn/tech-notes/)支持粘贴截图、图文阅读和附件预览。单个附件最多 100 MB，正文按账号自动保存，断网草稿留在本机。[查看格式和部署说明](tech-notes/README.md)
- 2026-11-18 15:00：[特易资讯面试专题](https://jobsearch.hhao1121.cn/interview-topease-20261118/)（6 道必练、4 道加练、审批与指标示例、连续听学）。
- 旧 Artifact 版：仅作历史参考，后续使用正式站点
- 本地打开：直接用浏览器打开 `web/index.html`
- 工作方式评估：直接用浏览器打开 `web/work-fit.html`

## 改了题目之后重新生成

```bash
pip3 install markdown
server/venv/bin/python web/build.py
```

## 部署到自己的服务器

`index.html` 是纯静态单文件，放到 nginx 的任意目录即可，例如：

```nginx
location /prep/ {
    alias /var/www/prep/;
    auth_basic "private";                 # 建议加密码，题库里有个人信息
    auth_basic_user_file /etc/nginx/.htpasswd;
}
```

未连接服务器时，自测标记保存在浏览器本地（localStorage），换浏览器或换设备不会同步；连接后按轮次保存到 MySQL。
语音使用服务器自然人声生成连续 MP3（云希／云健／晓晓／云扬），无需另填 AI API 令牌；复用音频缓存，生成完成后用原生播放器播放。生成失败会明确提示并允许重试，不回退到后台容易中断的逐句朗读。

## 轮次与 AI（2026.11 新增）

同一个页面支持两种使用模式：

- **本地模式**（未连接服务器）：标记仍存 localStorage，行为和以前完全一样。
- **服务器模式**：左侧「轮次与AI」页填入 API 地址 `https://jobsearch.hhao1121.cn/api` 和访问令牌后，标记按**轮次**自动同步到
  https://jobsearch.hhao1121.cn 的后端（MySQL），可开第 2、3 轮对比进步；题卡出现「AI 点评」
  （粘入你的口述要点，LLM 打分挑遗漏）、「下轮重点抽题」（按薄弱度加权）和每轮的「总结」
  （薄弱知识点 / 下轮重点 / 与上轮对比）。AI 功能需要在服务器 `.env` 配置 `LLM_PROVIDERS`
  （DeepSeek 等 OpenAI 兼容模型均可），未配置时自评照常可用，只是没有 AI 反馈。

归档题库曾使用 HTTP Basic Auth，API 访问令牌单独配置；换设备后需重新连接同一后端并选择对应轮次。后端与部署细节见 [server/README.md](../server/README.md)。

## 工作方式评估页

`work-fit.html` 是独立静态单文件，用于评估「纯办公室研发 vs 写代码 + 见客户 / 出差」的适配度。数据保存在浏览器本地，换设备前用页面右上角的「导出数据」，在新设备再「导入数据」。

## AI 模拟面试

打开 `/mock-interview/` 或从 JD 报告进入。登录后选择模型、岗位级别和题目上限，可粘贴 JD 与简历或导入附件。手机上点「历史面试」展开列表。已评分的面试结束后可主动将复盘存入个人笔记。

教学陪练每题先给评分、讲解和参考回答，再点「继续下一题」。真实模拟在结束后统一展示点评。可随时换题或结束，历史记录支持续练和逐题回看。结束后自动生成 AI 复盘，包含岗位差距和后续练习。模型暂时不可用时，仍可查看已保存作答，并重试生成复盘。

「听题」和「听讲解」使用现有自然人声服务，服务失败时尝试浏览器朗读。「语音输入」依赖浏览器的 Web Speech API 与麦克风权限，建议在 HTTPS 或 localhost 的兼容浏览器中使用。先核对转写，再提交。浏览器可能把音频交给自己的识别服务，本站后端只接收确认后的文字。

开发环境需将 `/api/workspace/` 与账号接口代理至后端。部署使用 `web/mock-interview/dist/` 和 `web/account/dist/`，并保留 `/account/navigation.js` 及公共样式资源。

## Java 全栈 + AI 模拟面试复习

从总览打开 `/java-ai-review/`。题库使用原始 Markdown 和 JSON，按七个模块提供 76 道题。可查看当时的回答和核心讲解，按题号、关键词、优先级、难度和掌握状态筛选。收藏、错题和进度保存在当前浏览器。速查页包含代码、十二条口诀和一周复习安排。

从总览的「Java 学习播客」或复习页的「分章听学与讲义」可打开 `/java-podcast/`。页首先给出五步 Java 后端学习路线，每步列出技能、练习、掌握标准和对应原音章节。音频按实际话题分成 14 节，逐节有原音时间、技术讲义和口述自测。点「听本节」播放单节，点「从本节连续听」在原 MP3 上跳到该节并播放后续章节。

运行 `server/venv/bin/python web/java-podcast/build.py` 根据 `chapters.json` 裁切音频并从 `handbook.md` 渲染网页内容。发布 `content.json`、`audio-manifest.json` 和 14 个分章 MP3，与原版 MP3 一同使用。

版本库保存讲义、分章时间和构建脚本。原版 MP3 和构建生成的 MP3、音频清单由私有站点部署。新环境重建 Java 播客时，先把原版 MP3 放到 `java-ai-review/audio/java-study-podcast-acb328dda7a4.mp3`。

讲解中带虚线的术语可点击查看解释和题库示例。代码块下的「代码术语」可以单独展开，代码复制保留原文。「术语速查」支持按模块和关键词查找。面试排序支持原面试、Java 后端、OA 全栈交付和 AI 应用开发。列表与「听当前范围」按所选顺序排列。

全套和七个模块都有预先生成的连续 MP3。「从本题连续听」按当前列表的筛选和排序接着播放。「听当前范围」从列表开头播放。需要重排或裁选题目时，用 `/api/listen/tracks` 合成。开始播放后可以切后台，也可跳题、倍速、续听或下载。

更新 `web/java-ai-review/review.md` 和 `questions.json` 后，运行 `server/venv/bin/python web/java-ai-review/build_content.py` 核对题目并重新生成速查内容。运行 `server/venv/bin/python web/java-ai-review/build_audio.py` 生成音频，需安装 ffmpeg 和 ffprobe。发布页面时一起上传 `audio-manifest.json` 和 `audio/` 下的八个合并 MP3。单题合成缓存 `audio/chunks/` 供本地构建使用。

## FDE 专项模拟面试

总览和 Java 复习页链接到 `/fde-review/`。六个模块共 30 道新编练习，逐题展示考察点、参考回答、易错点、可能追问和经历提示。专题使用独立的复习记录，支持按模块筛选、收藏、错题、术语解释和三种复习顺序。

使用 `server/venv/bin/python web/java-ai-review/build_content.py --fde` 验证原手册和 JSON 一致并渲染口述框架与复习计划。运行 `server/venv/bin/python web/java-ai-review/build_audio.py --fde` 为全套和各模块生成连续 MP3。部署时发布 FDE 页面及七条合并音轨，并同步 Java 复习页共用的脚本和样式。

## FDE 面试专项听学

`/fde-engineering/` 根据亮界未来面试复盘整理七节课。整套音频从 FDE 职责与五步学习路线开始，接着讲 Agent 五层工程、口述示范和七节课程。可从其中任一学习步骤、工程层或课程开始连续听，课程卡片也能单独重听。网页可下载完整 Markdown。

运行 `server/venv/bin/python web/fde-engineering/build.py` 渲染讲义和生成音频。发布时同步 `content.json`、`audio-manifest.json`、`audio/` 下的课程 MP3 与口述示范，以及 `shared/listening-course.js` 和 `shared/listening-course.css`。

## 后台听学（2026-11-19）

全站统一采用原生连续 MP3，不再逐句 Web Speech 或逐个 Blob 切换。总题库的“读题／读讲解／读回答／后台连续听”会生成当前所选内容的一条完整音频；名词本支持“听这条”和“连续听全部”，工作方式评估与数据看板提供浮动“后台听本页”。面试专题沿用各自连续轨道。

首次需要等音频生成，点击原生播放键后再切后台或锁屏；支持章节、倍速、断点与下载。收起浮动播放器不会暂停。题库内切换页签仍继续播放，修改笔记不会改变当前音频快照，可重新生成听新内容。桌面浏览器已验证脚本暂停时仍跨章节播放；真实手机系统／应用内浏览器行为仍需对应设备验证，可下载 MP3 用本地播放器收听。

听学公共资源位于 `shared/`，动态内容依赖受保护的 `/api/listen` 服务；静态 HTML 本地查看仍可用，完整听学需 HTTP 站点。以后新增页面沿用公共组件或预生成原生 MP3，不回退逐句朗读。播放位置保存在本设备，名词笔记正文仍由原 MySQL 服务保存。

### 自测题库连续讲解与口语回答（2026-11-20）

修复原“后台连续听”只包含题目与简短要点的问题。总览可听全部 186 题；每套题和 AI 应用讲解页均支持「讲解＋口语回答」「只听口语回答」「只听详细讲解」「题目与要点」，默认第一种。每题新增「从本题连续听」，按当前模式继续到本套末尾，可跳过已掌握的题。折叠的讲解与回答直接从题库内容读取，浮动「后台听本页」也使用同一份完整内容。

完整队列先生成一条原生 MP3；收起播放器、在题库内部换页签或调整筛选不会暂停已有音频。换收听模式后再次点连续听才生成新内容，播放期间调整选择不会打断当前音频。首次合成需要等待，音频就绪并开始播放后再切后台；可倍速、断点续听、下载。普通网页跨整页导航仍会结束当前文档中的播放器。

验证：`server/venv/bin/python -m pytest web/test_build.py server/tests/test_listening.py -q`；浏览器回归见 `web/test_background_audio.cjs`（本地 API 代理与确定性音频夹具），覆盖完整 186 题、四种模式、隐藏回答、从本题开始、薄弱题过滤、AI 讲解、脚本暂停期间跨章节播放、换页签、收起、倍速与手机宽度，以及四个专题的原生播放器和音频 Range 响应。桌面 Chromium 验证通过；真实手机锁屏表现仍应以实际设备为准。

## 模拟面试 Vue 前端

`mock-interview/` 使用 Vue 3 与 Vite。运行开发服务器或发布静态构建产物的方法见[模拟面试前端说明](mock-interview/README.md)。

## 公开作品页

将 `web/portfolio/` 中的 index.html、site.css 和 demo.js 发布到站点根目录下的 portfolio 子目录。同步 `server/nginx-workspace.conf.example` 的公开路径和根路径分流，先执行 `nginx -t` 再重载。原工作台登录校验成功后仍返回账号前端。只有根路径校验返回 401 且未指定 view 时才展示作品，带 view 的访问仍跳转登录。/about/ 始终显示公开作品，/demo/ 和 /architecture/ 定位到对应段落。/workspace/ 跳转到 /?view=home。勿将本地简历文件、账号数据或私有附件放入公开目录。

发布后运行 `python3 web/check_portfolio.py https://jobsearch.hhao1121.cn` 验证匿名访问和登录边界。

公开作品页支持按投递方向分享。使用 `/about/?role=java`、`/about/?role=ai` 或 `/about/?role=fullstack` 可直接定位对应简介与案例。省略参数显示综合介绍。公开页不托管个人附件简历。
