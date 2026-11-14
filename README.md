# 廖志高 · 2026 求职资料库（私有）

2026.11 起找工作用。简历、岗位分析、能力自测、面试准备都放在这里，按下面的顺序用。

## 怎么用

1. **先自测**：做 [self-test/](self-test/) 里的题，每题标「能讲清 / 模糊 / 不会」。线上版 https://jobsearch.hhao1121.cn （有密码，见 server/README.md）支持**多轮记录**：每轮结果进 MySQL，AI 点评作答、每轮生成学习方向总结、按薄弱点推荐下轮抽题。
2. **填自评矩阵**：把结果填进 [assessment/技能自评矩阵.md](assessment/技能自评矩阵.md) 的「我的自评」列，就能看出每个岗位方向缺什么。
3. **选岗位方向**：看 [roles/](roles/) 里三个方向的对比，决定主投和保底方向。
4. **按方向用简历**：投哪个方向，就用 [resume/](resume/) 里对应的版本。
5. **准备面试**：[interview/](interview/) 里有项目讲述稿和行为面问题。
6. **按计划执行**：[plan/求职计划.md](plan/求职计划.md) 是 8 周时间表，[plan/投递追踪.md](plan/投递追踪.md) 记录每家公司的进度。
7. **评估工作方式**：如果纠结“纯办公室研发 vs 写代码 + 见客户 / 出差”，用 [assessment/工作方式与客户场景适配评估.md](assessment/工作方式与客户场景适配评估.md) 做证据评分和两周实验。

## 目录

```
resume/       简历（完整版 = 底座，精简版 = 投递用）
roles/        三个岗位方向：画像、考察重点、你的优势和缺口、准备清单
assessment/   技能自评矩阵（按代码仓库证据预填，等你补自评）
self-test/    自测题（Java、中间件与数据库、系统设计、AI 应用、Go 与全栈）
interview/    项目讲述稿、高频追问、行为面
web/          网页版题库（自测标记 + 语音朗读），在线版：https://claude.ai/artifact/5oGHnLnNrmdfPe7gTRiwoD
server/       自测系统后端（FastAPI + MySQL + LLM），线上：https://jobsearch.hhao1121.cn
plan/         8 周计划、投递追踪、内推话术
```

## 求职作品集（2026.11 新增）

- **开源项目**：[resume-agent-demo](https://github.com/hswzhigao/resume-agent-demo) —— JD→简历语义检索（RAG + 混合召回 + LangGraph 编排 + MCP），52 个测试全绿，评测基线 hit@3=100% / MRR=0.958
- **在线演示**：https://hhao1121.cn/demo/ （Swagger 调试页：https://hhao1121.cn/demo/docs ，库内为合成数据）
- **定向投递简历**：[resume/定向版/](resume/定向版/README.md)（FDE / Java-IoT / AI 赋能三版，含 docx，差距分析见 [roles/04](roles/04-目标职位差距分析-2026-11.md)）

## 当前结论（2026-11-11）

- **主投**：AI 应用后端 / LLM 平台工程（40 - 50K）
- **保底**：资深 Java 后端（38 - 45K）
- **备选**：FDE / AI 解决方案工程师
- **最大缺口**：AI 效果评估、RAG、JVM 与系统设计、算法题。详见自评矩阵。
- **资金**：可支撑约 8 个月，不急着接第一个 offer。
