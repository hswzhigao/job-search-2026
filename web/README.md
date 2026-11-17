# 网页版题库

把 `self-test/` 里的题目和讲解生成一个单文件网页，支持自测标记、进度统计和中文语音朗读。

2026-11-15：8 套 186 题，每题有详细讲解、口语回答和追问，可单独朗读回答。先看“定向求职必练”和“7天准备与投递”，原 7 套题号保留。答案直接维护在对应题目后，不再以独立的旧 AI 15 题文件作为数据源。

- 正式线上入口：[面试自测与求职准备](https://jobsearch.hhao1121.cn/)（需 HTTP Basic Auth 登录）
- 2026-11-15 更新内容：186 题、详细讲解与口语回答、定向面试准备、多轮自测与 AI 点评、服务器自然人声朗读
- 2026-11-16 连通性检查：站点返回 HTTP 401 登录认证，`/api/health` 返回 `{"ok":true}`；本地生成不会自动部署，发布步骤见 [后端 README](../server/README.md#部署服务器-hhao1121cn)
- 2026-11-17：[沪上阿姨面试后专项学习](https://jobsearch.hhao1121.cn/learning-agent-20261117/)（16 个专题、四个教学实验、七天计划与连续听学；独立于面试准备页）
- [技术名词笔记](https://jobsearch.hhao1121.cn/tech-notes/)：MySQL 保存，多行编辑、搜索、回收站、导出导入；断网草稿留在本机。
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
语音朗读默认走服务器端的**自然人声**（微软 neural 音色：云希/云健/晓晓/云扬，工具栏「音色」可切换，语速滑杆通用），合成结果在服务器缓存、重复播放秒回；未连接服务器或接口失败时自动回退浏览器自带语音（离线可用，Chrome、Edge、Safari 支持，手机也可以）。

## 轮次与 AI（2026.11 新增）

同一个页面支持两种使用模式：

- **本地模式**（未连接服务器）：标记仍存 localStorage，行为和以前完全一样。
- **服务器模式**：左侧「轮次与AI」页填入 API 地址 `https://jobsearch.hhao1121.cn/api` 和访问令牌后，标记按**轮次**自动同步到
  https://jobsearch.hhao1121.cn 的后端（MySQL），可开第 2、3 轮对比进步；题卡出现「AI 点评」
  （粘入你的口述要点，LLM 打分挑遗漏）、「下轮重点抽题」（按薄弱度加权）和每轮的「总结」
  （薄弱知识点 / 下轮重点 / 与上轮对比）。AI 功能需要在服务器 `.env` 配置 `LLM_PROVIDERS`
  （DeepSeek 等 OpenAI 兼容模型均可），未配置时自评照常可用，只是没有 AI 反馈。

站点登录使用 HTTP Basic Auth，API 访问令牌单独配置；换设备后需重新连接同一后端并选择对应轮次。后端与部署细节见 [server/README.md](../server/README.md)。

## 工作方式评估页

`work-fit.html` 是独立静态单文件，用于评估「纯办公室研发 vs 写代码 + 见客户 / 出差」的适配度。数据保存在浏览器本地，换设备前用页面右上角的「导出数据」，在新设备再「导入数据」。
