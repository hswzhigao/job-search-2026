# 廖志高

男 ｜ 12 年后端开发经验 ｜ 本科 · 软件工程

电话：13611643209 ｜ 邮箱：ccuzhigao@163.com ｜ GitHub：https://github.com/hswzhigao（开源项目 resume-agent-demo）

求职意向：资深 Java 后端工程师（平台 / IoT 方向） ｜ 上海 ｜ 30-35K·16薪 可谈

## 个人优势

- **12 年 Java 后端**：亿级用户 C 端平台、企业 IM 与视频会议、多租户 SaaS；深入并发、集合与 JVM，有完整的线上排查实战。
- **系统化排错**：会议服务 OOM——JProfiler 分析堆转储定位 HashMap 只增不减，修复解决；邮箱收简历故障占全年错误 95%，基于 Kibana 看板定位根因。
- **设备侧经验可迁移**：视频会议多端在线状态管理（按 rtcId 判定设备在线）、百万级消息推送（Kafka 异步化）、广电机顶盒 / IPTV 数据对接——「终端 + 消息上下行 + 在线状态」同构于 IoT 平台问题。
- **工程化习惯**：开源项目 resume-agent-demo 带 pytest + 真实数据库集成测试与 CI；支付计费模块 65+ 次 test 类提交；K8s 蓝绿发布。

## 专业技能

- **Java**：Spring Boot / MVC / Security（理解自动装配与事务边界）、JPA、MyBatis Plus；JVM 内存模型、GC 与堆转储分析
- **数据库**：MySQL（索引、事务）；PostgreSQL（建模、EXPLAIN、pgvector 实践）
- **中间件**：Redis / Redisson（缓存、分布式锁）、Kafka、Dubbo、Nacos
- **工程**：单元测试（JUnit / pytest、Testcontainers 集成测试）、Docker、Kubernetes、蓝绿发布、CI（GitHub Actions）；云服务：腾讯云 CVM / COS 实践

## 工作经历

**上海法至科技有限公司 ｜ 全栈开发工程师 ｜ 2025.04 - 2026.11**

多租户 SaaS 与大模型 API 开放平台（Go）后端负责人；Java 技术栈持续在用（Spring Boot hire-server）。

**上海连尚网络科技有限公司（WiFi 万能钥匙） ｜ Java 开发工程师 ｜ 2018.08 - 2025.04**

2018 - 2020 房产平台后端核心模块（峰值约 1000 QPS、日活 10 万）；2020 - 2025 效率工程部企业协同平台 NextIM 后端（视频会议、消息推送、问卷系统），曾带 2 人小组。

**上海视畅信息科技有限公司 ｜ Java 开发工程师 ｜ 2015.01 - 2018.05**

东方有线、河北有线、河北 IPTV 的数据对接与视频推荐开发，参与客户现场实施。

**更早经历**：上海图趣信息科技（2018.05 - 2018.08）；上海德邦物流（2014.01 - 2015.01，运营系统开发）。

## 项目经历

### 企业协同平台 NextIM（视频会议 + 消息推送） ｜ 连尚网络 ｜ 2020 - 2025

服务约 2000 名员工；Spring Boot、Dubbo + Nacos、Kafka、Redisson、LiveKit RTC。

- 视频会议：创建 / 加入、主持人角色转换、多端在线状态（按 rtcId 判定设备在线），解决主持人离开误结束会议问题
- **OOM 排查**：会议服务运行一段时间后假死——JProfiler 分析堆转储，定位逻辑缺陷导致 HashMap 只增不减，修复后解决；复盘输出排查手册
- 消息推送：Kafka 异步化，支撑百万级用户推送；优化队列管理提升高并发稳定性

### 开源项目 resume-agent-demo ｜ 2026.11

PostgreSQL + pgvector 语义检索服务（详情见 GitHub）：数据库建模、EXPLAIN 调优、Testcontainers 集成测试、GitHub Actions CI；展示 Java/Python 双栈工程化能力。

### 一选 · 多租户 SaaS ｜ 法至科技 ｜ 2025.08 - 2026.11

Spring Boot 单体 + React；租户上下文透传与数据隔离、OA 审批对接、幂等与 outbox 可靠消息。

### 房产服务平台 ｜ 连尚网络 ｜ 2018.08 - 2020.05

亿级 C 端、20+ 城市数万经纪人；负责房源 / 经纪人端 / IM 咨询后端，热点房源 Redis 缓存。

## 教育与证书

- 长春大学 ｜ 软件工程 ｜ 本科 ｜ 2010 - 2014
- 上海市中级职称：工程师（计算机应用与智能技术），2024.11

开源与在线演示：github.com/hswzhigao/resume-agent-demo ｜ hhao1121.cn/demo
