# 达观数据二面备考页

本目录只提供页面与构建代码。构建前需在本地准备 `interview/2026-12-06/达观数据-二面备考手册.md`，个人手册不随代码发布。站点提供达观数据二面题库与通用 AI 研发备查、按简历追问、口语稿、关键词筛选和单条 AAC 连续音轨。

在 macOS 上用 Python 3.10+、系统中文婷婷语音和 afconvert 生成静态站。

```sh
python3 web/dual-role-interview/build.py /tmp/dual-role-preview --cache /tmp/dual-role-audio-cache
python3 -m http.server 8768 --bind 127.0.0.1 --directory /tmp/dual-role-preview
```

首次合成后可复用缓存。只预览文本时可在构建命令加 `--text-only`，输出到新的目录。发布时需要一并发布 JSON、原生音轨和 Markdown；在线环境应支持音频 Range 请求。播放器在一条音轨上按章节时间定位，切换站内筛选不会重载音轨。若手机系统在锁屏时暂停网页音频，可下载音轨后用本地播放器。

正式站可以在装有 `edge-tts` 和 FFmpeg 的环境下使用 `--narration director` 生成沉稳男声版。该选项使用云端语音合成，并在各答题环节使用口语过渡句。切换声音后先发布文件名带版本号的音轨，再发布对应的 `content.json`，已打开的旧页面仍可播放原音频。

「AI 追问」使用原资料库的 `APP_TOKEN`、`LLM_PROVIDERS` 与语音接口。服务器根据题号、标题和正文关键词检索手册片段，再调用已有模型回答。每次更新手册后，将构建产物 `content.json` 同步到后端的 `study-data/content.json`（或 `STUDY_QA_CONTENT` 指定的路径），保留服务用户的读取权限。
