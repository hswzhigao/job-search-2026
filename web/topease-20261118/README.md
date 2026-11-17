# 特易资讯｜2026-11-18 15:00 面试专题

[线上页面](https://jobsearch.hhao1121.cn/interview-topease-20261118/)（沿用站点登录），整理于 2026-11-17。公司名与面试时间由用户确认；地点以邀请为准，不将官网总部地址作为面试地点。

根据用户提供的“AI 高级开发工程师”JD，聚焦内部 OA、轻量数据中台、AI 编程交付与 JeeSite。官网介绍其外贸数据和 AI 产品，只作业务背景；该岗位是否参与对外产品须面试确认。

## 使用

默认 6 道必练，一次显示一题；额外 4 道工程追问按需打开。参考回答默认可读，追问与示意代码折叠；支持闭卷与 90 秒复述，掌握标记、清单和音频断点保存在本设备 `topease-interview-20261118-v1`。长期记录链接到现有 MySQL 技术名词本，未新增后端或数据库表。

必练覆盖：自我介绍、AI Coding 质量、一选状态覆盖修复、报销审批、JeeSite 接手、指标驾驶舱与 OA AI。贯穿报销单的状态、权限、幂等、事务、异步通知及统计口径；附 5 条教学单据、示意 SQL、反问与 25 分钟准备安排。

## 事实边界

- 一选后期 Java、hire-pc-fe、hire-mobile-fe 迭代由本人通过 AI Coding 完成，不扩大为全部历史从零自建。
- 本地 package.json 核验 PC／移动端为 React 18，不能当作 Vue3 生产经历。
- 尚未核验 JeeSite 深度生产经历与 AI 工具连续两年的起点；按真实年月与模块说明。JD 的“jeesite-root 2013”不被当成确定版本号。
- 一选真实修复：旧对象整量回写覆盖流程状态，改为限定 AI 字段。版本条件、评测体系、审批和数据中台示意属于补强或设计建议。
- 问题按 JD 推测，未声称公司真题；不包含私人联系信息、内部源码或真实候选人数据。
- 官方来源放在页面及 content.json；JeeSite 文档用于预习，不假定公司使用最新版本。

## 音频与验证

```sh
server/venv/bin/python web/topease-20261118/build_audio.py
```

依赖 edge-tts、ffmpeg、ffprobe。章节按文案 hash 缓存；修改音频文案后更新 content.json 的 revision，再重新生成连续轨道与 manifest。MP3 不入 Git，随静态文件部署。

- 必练 6 题约 11.6 分钟；含加练 10 题约 17.1 分钟。
- 原生 MP3、MediaSession、章节跳转、倍速、断点与下载；真实手机锁屏后台行为未实测。
- 本机 Chrome 验证默认六题、单题显示、加练开关、闭卷计时、标记／清单、音频播放与远跳、恢复位置和 390px 展开代码无溢出。线上验证文件字节、两条 MP3 的 audio/mpeg 和 Range 206；沿用 HTTP Basic Auth。

部署只包含 index.html、style.css、app.js、content.json、audio-manifest.json、口袋提纲.md 与两条 manifest 引用的 MP3，目录 `/var/www/jobsearch/interview-topease-20261118/`。
