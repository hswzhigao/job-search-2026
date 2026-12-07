# 模拟面试前端

Vue 3 单文件组件通过 Vite 构建，部署在 `/mock-interview/`。技术栈、OCR 分流和会话时序见[项目 README](../../README.md)。

## 本地开发与发布

需要 Node.js 20.19+ 或 22.12+。工作目录为 `web/mock-interview/`。

```bash
npm ci
npm run dev
npm run build
```

开发服务器将同源 `/api` 代理到 `127.0.0.1:8501`。启动后端的方法见 [server/README.md](../../server/README.md)。网站的其他课程仍可按 [网页说明](../README.md) 本地预览。

部署时把 `dist/` 的内容同步到 Nginx 的 `mock-interview/` 静态目录。先发布带内容指纹的 `assets/`，再发布入口 `index.html`。页面需要先通过站内账号登录。同源 API 使用 `/api/workspace`，按会话账号读取面试数据。

## 源码

| 入口 | 职责 |
| --- | --- |
| `src/App.vue` | 服务器连接、历史、会话版本、输入草稿、附件队列 |
| `src/SessionView.vue` | 问题助手、教学反馈、真实模拟和复盘 |
| `src/MaterialField.vue` | 文件多选、剪贴板图片、可编辑提取结果和每个附件状态 |
| `src/FeedbackPanel.vue` | 单题评分、参考答案和朗读 |
| `src/useSpeech.js` | 浏览器识别、转写预览、服务端 TTS、语音回退和资源清理 |
| `src/api.js` | API 请求、连接偏好、文件类型处理和输入限制 |

## API

- `GET /api/workspace/providers` 查询可选模型。
- `GET /api/workspace/interviews`、`POST /api/workspace/interviews` 和 `GET /api/workspace/interviews/{id}` 管理会话。
- `POST /api/workspace/interviews/materials/extract` 提取 PDF 和图片的文字。
- 会话的 `ask`、`answer`、`skip`、`finish`、`report` 分别处理追问、作答、换题、结束和生成复盘。
- `POST /api/workspace/tts` 合成朗读，前端用 Blob URL 播放并在结束或切换时释放资源。
