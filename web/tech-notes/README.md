# 技术名词笔记 · 2026-11-17

[线上页面](https://jobsearch.hhao1121.cn/tech-notes/)，从[专项学习页](https://jobsearch.hhao1121.cn/learning-agent-20261117/)也可进入。

- 名词标题与多行正文，Enter 换行、Tab 缩进、插入条目、纯文本阅读预览、搜索。
- 输入约 900ms 后自动保存；只有 API 成功后才显示“已保存到 MySQL”。按 Ctrl/Cmd+S 可立即保存。
- 使用现有站点 HTTP Basic Auth，通过受保护的 Nginx notes 代理进入现有 FastAPI；API 令牌由 root-only 配置注入，不下发给网页。
- MySQL 表 `tech_note`：UUID 主键、标题、MEDIUMTEXT 正文、版本、软删除与 UTC 时间。所有修改以 revision 条件更新；跨设备旧版本返回 409，保留草稿，允许复制为新笔记或采用云端版本。
- 私人站点为一个共享笔记本，所有获准登录的访问者共享；没有实现每个 Basic 用户独立的笔记空间。
- 未同步草稿存在 `tech-notes-mysql-drafts-v1` localStorage；刷新可恢复，联网后尝试同步。读取云端失败时仅展示本机草稿并明确提示，不伪装已经完成云端保存。
- 删除移到回收站，可恢复；无物理删除入口。
- 导出包含全部正常笔记和未同步草稿，不含回收站。JSON 导入先整体校验，再新增条目，重复标题＋正文跳过，不覆盖原记录；同步失败保留未完成的本机草稿。
- 换设备先确认“已保存到 MySQL”；若仍待同步，保持当前设备并重试，或先导出。

部署静态目录 `/var/www/jobsearch/tech-notes`。后端见 `server/app/notes.py`，代理示例见 `server/nginx-tech-notes.conf.example`。首次随服务启动 `create_all` 新增表，不改变原有题库、轮次与作答表。

验证：31 项后端测试；浏览器验证多行／空行／emoji、第二个独立浏览器读取、旧版本冲突保留副本、断网草稿恢复、软删除恢复、导出导入、搜索、390px 布局及纯文本预览。

2026-11-19：新增“听这条”“连续听全部”，读取当前编辑快照（可含本机待同步草稿），生成受网站登录保护的完整 MP3。播放器支持后台听学、MediaSession、倍速、章节、断点和下载。笔记变化后重新生成，不中断旧音频；不改 MySQL 正文与自动保存机制。
