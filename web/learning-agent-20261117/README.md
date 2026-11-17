# 2026-11-17｜沪上阿姨面试后专项学习

独立学习页：[线上入口](https://jobsearch.hhao1121.cn/learning-agent-20261117/)（沿用站点 HTTP Basic Auth）。原[面试准备页](https://jobsearch.hhao1121.cn/interview-hushangayi-20261117/)保留。

本页根据用户提供的当日面试复盘文本整理，未独立核听原始录音。自我介绍未录制；复盘作者的 5.8/10 是主观初评，不是企业评分。不能据此判断面试结果；团队情况仅按材料归因。

内容包括七道追问映射、16 个学习专题（8 个优先）、四个浏览器教学实验、11/17–11/23 学习计划、12 条合成评测起步样本和连续 MP3。每讲包含原理、示意链路、例子、参考回答、误区、动手任务、验收标准与经历边界。

## 数据与边界

- 专题维护在 `content.json`；输出格式为独立 HTML/CSS/JS，无需打包。
- 只把已经确认的项目贡献作为经历；设计建议和未执行的验证明确标注。
- Hire CLI 不等于 Agent 推理运行时；个人 RAG Demo 的固定 LangGraph 流程不等于通用自主工具循环。
- 本人的一选后期前后端 AI Coding 迭代包含 Java、hire-pc-fe、hire-mobile-fe，不扩大为全部历史代码从零独立完成。
- 四个实验使用合成参数、估算 token 或人工排名，不执行真实业务；不会产生业务写入。评测样本没有实测结果。
- localStorage 键 `agent-learning-20261117-v1`，与面试准备页隔离，保存笔记、进度、计划、音频位置与倍速。可导出 JSON；未实现跨设备同步和导入。
- 官方资料链接放在页末并在相关专题内引用；个人材料、面试链接、HR 联系方式及未公开源码不部署。

## 音频

```sh
server/venv/bin/python web/learning-agent-20261117/build_audio.py
```

需 edge-tts、ffmpeg、ffprobe。章节按文案哈希缓存，调整文案后重新生成；发布已有页面时还须提升 `audioRevision`，避免连续轨道 URL 被缓存。`audio-manifest.json` 管理版本化连续 MP3 与章节时间。生成音频不提交 Git，随网站部署。

- 优先补强 8 讲：约 14.4 分钟。
- 完整学习 16 讲：约 27.9 分钟。

原生 `<audio>` 播放、断点恢复、章节跳转、倍速、下载和 MediaSession 媒体控制。锁屏／后台行为受设备策略影响，未使用真实手机验证；可下载到本地播放器。

## 检查与发布

已用本机 Chrome + Playwright 验证核心筛选、四个实验的正常与错误输入、笔记／进度保存、旧准备页存储隔离、导出、原生音频播放与远距离章节跳转、位置恢复和 390px 手机布局。章节末尾与音频总长核对。

发布目录：`/var/www/jobsearch/learning-agent-20261117/`。只部署 `index.html`、`style.css`、`app.js`、`content.json`、`audio-manifest.json`、`eval-starter.json` 及目录引用的两条 MP3；保留原站点认证。线上验证资源字节、MP3 MIME 和 Range 206。
