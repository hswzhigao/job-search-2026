# 悦智人工智能 · 定向面试冲刺

- 面试：2026-11-16 20:00（北京时间），约 30 分钟。
- 岗位：企业级 Agent／大模型应用架构，Java 主栈。依据用户提供的三张 JD 截图；未推定公司内部面试流程。
- 线上：[独立面试页](https://jobsearch.hhao1121.cn/interview-yuezhi-20261116/)，沿用原站 HTTP Basic Auth。
- 内容：26 题；前 12 题核心必练。每题含面试官考点、个人口语稿、追问答案与经历边界。配套原稿见 `interview/2026-11-16/悦智-Java-Agent架构-30分钟面试.md`。
- 参考：2026-11-15 Java / AI 简历及核验材料；Spring AI、MCP、pgvector、Neo4j、Java 官方文档，页面内附链接。

## 使用

先连续听核心音频，再用隐藏答案模式脱稿复述；最后做一次 30 分钟模拟。搜索、分类和待巩固标记用于查漏。练习标记、音频进度和倍速仅存当前浏览器，不连接原系统 MySQL。

## 音频

同一个原生 `<audio>` 播放完整 MP3，章节是时间偏移。接入 Media Session 播放／暂停、前后跳转和位置控制；后台连续播放不依赖 JavaScript 切换音频。手机须先手动点击播放，后台行为仍受系统与浏览器限制。提供核心与完整 MP3 下载。

重新生成（本机需 ffmpeg / ffprobe）：

```bash
server/venv/bin/python web/yuezhi-20261116/build_audio.py
```

`content.json` 是题目源，`audio-manifest.json` 是生成的章节时间表。修改题目后删除对应的 `audio/题号.mp3` 再重建。MP3 不进 Git；发布 `index.html`、`style.css`、`app.js`、`content.json`、`audio-manifest.json`、`audio/core.mp3` 与 `audio/full.mp3`。Nginx 必须支持 `audio/mpeg` 与 Range 请求，保持站点认证。

## 验证

已检查 DOM 交互、搜索／筛选、标记、章节跳转、音轨切换、倍速、模拟倒计时、进度保存及 Media Session 注册；MP3 完整解码无错误。线上页面与 JS / CSS / JSON 均返回 200；核心和完整 MP3 的 Range 请求返回 206，类型为 audio/mpeg，内容与本地产物一致。未登录返回 401，沿用站点认证。浏览器控制工具连接失败，尚未完成视觉检查和手机锁屏实测。
