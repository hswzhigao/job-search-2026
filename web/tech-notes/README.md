# 个人学习与面试复盘笔记

[线上页面](https://jobsearch.hhao1121.cn/tech-notes/)，从[专项学习页](https://jobsearch.hhao1121.cn/learning-agent-20261117/)也可进入。

- 名词标题与多行正文，Enter 换行、Tab 缩进、插入条目、图文阅读预览、搜索。
- 输入后自动保存，只有 API 成功后才显示“已保存到云端”。按 Ctrl/Cmd+S 可立即保存。
- 通过工作台登录及会话校验，所有注册用户可使用。正文工具支持选区或全文复制、纯文本粘贴、翻译预览、复制译文和追加译文。点击开始翻译后，后端将所选文字发送给指定模型。
- 「听这条」和「连续听全部」读取当前编辑内容，包含尚未同步的文字。播放器支持后台收听、音色选择、倍速、章节和断点续听。正文中的图片引用会替换为“[图片]”，附件内容不会发送给语音服务。
- 在已评分的面试中点击“保存复盘到我的笔记”，可以保留当前得分、复盘要点和逐题记录链接。每场面试对应一条笔记，在同一账号内通过 `/tech-notes/?id=会话ID` 定位。再次保存遇到已编辑或已删除的笔记时，保留现有内容。
- 在正文按 Ctrl / ⌘ + V 粘贴截图，或点击「粘贴图片」。编辑时保留图片引用，阅读预览只加载本笔记的对应附件。图片可以放大、复制、下载或再次插入。上传中切换笔记或修改文字时，图片留在原笔记的附件列表，手动点「插入」即可。删除附件时一并移除当前笔记的对应图片引用。
- 附件行点「预览」可查看 PDF、DOC、DOCX、TXT、Markdown、CSV、JSON、日志、常见代码和图片。浏览器从原有的附件下载接口读取原件。PDF.js 支持逐页缩放。Word 提取正文，复杂排版和内嵌图片以原件为准。Markdown 关闭原始 HTML、链接和外部图片。文档转换在浏览器 Worker 中完成，超过 30 万字符时按纯文本分页。受保护的或无法解析的文件可下载原件。
- 个人笔记使用 account_note 表，以账号 ID 和笔记 UUID 作为联合主键。旧 tech_note 表继续保留在独立的旧接口中。冲突时保留草稿，可另存副本。
- 未同步草稿存在 `tech-notes-mysql-drafts-v2:<账号 ID>` localStorage；刷新可恢复，联网后尝试同步。读取云端失败时仅展示本机草稿并明确提示，不伪装已经完成云端保存。
- 笔记移到回收站后可恢复。附件仍可下载，恢复笔记后才能上传或单独删除附件。确认删除单个附件后无法恢复。
- 在标题下方选择“上传文件”，可多选，按顺序逐个上传。每份 1 字节到 100 MB（104,857,600 字节），同名文件独立保存。附件在首次保存笔记后关联，上传期间切换笔记不改变归属。离线草稿和 JSON 导出不含附件，请单独下载备份。
- 附件接口位于 /api/workspace/notes/{account_id}/{note_id}/attachments。GET 列出元数据，POST 使用原始文件内容与 URL 编码的 X-File-Name。再加 /{file_id} 后 GET 下载、DELETE 删除。account_note_attachment 通过账号和笔记的联合外键绑定，文件内容按需读取，不送往翻译和语音服务。超过 4 MB 的新附件在同一事务内按 4 MB 分块写入 account_note_attachment_part，下载时按顺序流式返回，旧附件仍按原格式读取。部署时同步更新 server/nginx-workspace.conf.example 中的附件路径限制。
- 导出包含全部正常笔记和未同步草稿，不含回收站。JSON 导入先整体校验，再新增条目，重复标题＋正文跳过，不覆盖原记录；同步失败保留未完成的本机草稿。
- 换设备前先确认“已保存到云端”。若仍待同步，请保持当前设备联网并重试，或先导出文字。

## 部署与验证

从仓库根目录构建预览组件。将 `web/account/dist/` 部署到站点 `/account/`，保留 `note-preview.js`、`assets/` 和 `pdfjs/`，再将 `web/tech-notes/` 的静态文件发布到 `/tech-notes/`。

```sh
npm --prefix web/account ci
npm --prefix web/account run build
```

后端启动时通过 `create_all` 创建缺失的表。请同步检查 [Nginx 附件上传限制](../../server/nginx-workspace.conf.example)。安装后端测试依赖和 Playwright，确保 Chrome 可用后，可从仓库根目录运行以下测试。

```sh
python -m pytest server/tests/test_account_notes.py -q
node web/test_note_files.cjs
```

后端测试使用内存数据库，覆盖账号隔离、附件大小限制、分块读写和回收站。浏览器测试模拟接口，覆盖图片粘贴与删除、刷新后阅读预览、PDF 翻页缩放、Markdown 源码切换及长文本分页。macOS 上还会调用 `textutil` 生成 DOC 和 DOCX 测试文档。
