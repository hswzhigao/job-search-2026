"""以精简版 docx 为样式模板，生成完整版、Java 后端版，并对精简版做文字微调。

段落类型：
  h1 / h2 / h3：标题
  p：首段样式（First Paragraph）      b：正文样式（Body Text）
  job：加粗的公司行                   li：列表项，可带加粗前缀
"""
import copy
import sys

import docx

TEMPLATE = "廖志高-简历-精简版.bak.docx"

# 模板段落在精简版中的位置
T = {"h1": 0, "p": 1, "b": 2, "h2": 4, "li": 5, "job": 13, "h3": 19}

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def make_para(tpl_p, prefix, text):
    p = copy.deepcopy(tpl_p)
    for r in p.findall(W + "r"):
        p.remove(r)
    src_runs = tpl_p.findall(W + "r")
    if prefix:
        bold_run = copy.deepcopy(src_runs[0])
        bold_run.find(W + "t").text = prefix
        p.append(bold_run)
        plain_run = copy.deepcopy(src_runs[1] if len(src_runs) > 1 else src_runs[0])
        plain_run.find(W + "t").text = text
        p.append(plain_run)
    else:
        run = copy.deepcopy(src_runs[-1] if len(src_runs) > 1 else src_runs[0])
        run.find(W + "t").text = text
        p.append(run)
    return p


def build(spec, out):
    d = docx.Document(TEMPLATE)
    tpls = {k: copy.deepcopy(d.paragraphs[i]._p) for k, i in T.items()}
    # li 模板：第一个 run 加粗、第二个 run 常规；job 模板：整行加粗
    body = d.element.body
    for p in list(d.paragraphs):
        body.remove(p._p)
    sect = body.find(W + "sectPr")
    for item in spec:
        kind = item[0]
        if kind == "li":
            _, prefix, text = item
            el = make_para(tpls["li"], prefix, text)
        elif kind == "job":
            el = make_para(tpls["job"], item[1], "") if False else copy.deepcopy(tpls["job"])
            el.find(W + "r").find(W + "t").text = item[1]
        elif kind == "b" and len(item) == 3:
            el = make_para(tpls["li"], item[1], item[2])
            # 正文样式、去掉编号
            ppr = el.find(W + "pPr")
            num = ppr.find(W + "numPr")
            if num is not None:
                ppr.remove(num)
            ppr.find(W + "pStyle").set(W + "val", "BodyText")
        else:
            el = copy.deepcopy(tpls[kind])
            runs = el.findall(W + "r")
            for r in runs[1:]:
                el.remove(r)
            runs[0].find(W + "t").text = item[1]
        if sect is not None:
            sect.addprevious(el)
        else:
            body.append(el)
    d.save(out)


HEADER = [
    ("h1", "廖志高"),
    ("p", "男 ｜ 12 年后端开发经验 ｜ 本科 · 软件工程"),
    ("b", "电话：13611643209 ｜ 邮箱：ccuzhigao@163.com ｜ GitHub：https://github.com/hswzhigao"),
]
EDU = [
    ("h2", "教育与证书"),
    ("li", "", "长春大学 ｜ 软件工程 ｜ 本科 ｜ 2010-2014；上海市中级职称：工程师（计算机应用与智能技术），2024.11"),
]

FULL = HEADER + [
    ("b", "求职意向：资深后端工程师（Java / AI 应用方向） ｜ 上海 ｜ 期望薪资 40-45K"),
    ("h2", "个人优势"),
    ("li", "12 年 Java 后端：", "做过亿级用户 C 端平台、约 2000 人企业协同平台的视频会议、多租户 SaaS，熟悉高并发、缓存、消息队列与微服务。"),
    ("li", "大模型应用落地：", "主导 AI 简历-JD 匹配三层动态评估（单份评估 P50 51 秒、复评采纳率 85%）；用 Go 基于开源 TokenHub 自建开放平台商业化模块，支付对账上线至今零资损。"),
    ("li", "AI Coding 重度实践：", "以 Claude、Codex、DimAgent 多 Agent 为主力工具，7 周提交 680+ 次完成开放平台从 0 到 1；DimAgent 近 90 天调用模型 8.9 万次、125 亿 Token。"),
    ("li", "工程化与方法沉淀：", "为 Agent 开发 Hire CLI（通过 Skill 调用、自动过滤薪酬敏感数据）；基于 Kibana 日志建立业务运行分析方法，复用到 OA、EHR 等业务线。"),
    ("h2", "专业技能"),
    ("li", "后端与框架：", "Java、Spring Boot / MVC / Security、JPA、MyBatis Plus；Go"),
    ("li", "微服务与中间件：", "MySQL、Redis / Redisson、Kafka、Dubbo、Nacos、gRPC"),
    ("li", "大模型应用：", "LLM 网关（OpenAI 兼容、渠道路由、Token 计费、限流）、Prompt 与结构化评分、多遍复评、文档解析与 OCR、Agent Skill 与 CLI"),
    ("li", "前端与工程化：", "React + TypeScript、Next.js；Docker、K8s、蓝绿发布、Kibana 日志分析"),
    ("h2", "工作经历"),
    ("job", "上海法至科技有限公司 ｜ 全栈开发工程师（AI 应用） ｜ 2025.04 - 2026.11"),
    ("b", "负责多租户招聘系统「一选」与大模型 API 开放平台，以 AI Coding 方式独立交付前后端，并为团队沉淀 Agent 工具与运行分析方法。"),
    ("job", "上海连尚网络科技有限公司（WiFi 万能钥匙） ｜ Java 开发工程师 ｜ 2018.08 - 2025.04"),
    ("b", "2018-2020 负责房产平台后端核心模块；2020-2025 在效率工程部负责企业协同平台 NextIM 的视频会议、推送及问卷系统后端，曾带 2 人小组。"),
    ("job", "上海视畅信息科技有限公司 ｜ Java 开发工程师 ｜ 2015.01 - 2018.05"),
    ("b", "为东方有线、河北有线、河北 IPTV 做数据对接、微信小程序与视频推荐开发，参与客户现场实施。"),
    ("b", "更早经历：", "上海图趣信息科技（2018.05-2018.08，新零售业务开发）；上海德邦物流（2014.01-2015.01，运营系统开发）。"),
    ("h2", "项目经历"),
    ("h3", "一选 · 多租户 AI 招聘系统 ｜ 法至科技 ｜ 2025.08 - 2026.11"),
    ("p", "SaaS 招聘系统，覆盖候选人、面试、Offer、背调全流程，服务连尚、语生等企业。近半年活跃操作账号 211 个、人工关键操作 3.7 万次（简历解析 4,117 次、新增面试 2,439 场、Offer 309 份）。技术栈：Spring Boot、JPA + MyBatis Plus、MySQL、Redis、React + TypeScript。后端主力之一，后端提交 800+ 次、前后端累计 1200+ 次。"),
    ("li", "难点：", "初版五维评分是一次性静态打分，面试反馈进来后能力分漂移，HR 不敢采信；LLM 偶尔给出满分；评分任务还会覆盖候选人流程状态。"),
    ("li", "方案：", "重构为「简历初筛分 + 面试评估 + 推进风险」三层动态评估；两遍 LLM 复评 + 分数封顶 + 雷达结构化字段；异步初评不阻塞招聘流程；修复评分与候选人状态的覆盖竞态。"),
    ("li", "结果：", "上线首季完成 279 次完整评估，单份两遍评估 P50 51 秒；复评采纳率 85%；分数 P90 80、零满分输出；评分功能全年访问 1,909 次。"),
    ("li", "简历解析与背调：", "Tika / PDFBox / OCR 解析多格式简历，邮箱自动收简历；背调问卷接入 AI 摘要（203 次调用，单次 P50 31 秒）。"),
    ("li", "多租户与运行分析：", "租户上下文透传与数据隔离，OA 审批、邮件、短信、AI 模型配置按租户路由；基于 Kibana 日志搭建运行看板，定位邮箱收简历 DNS 故障（占全年错误 95%）与简历解析竞态空跑。"),
    ("h3", "大模型 API 开放平台（国内版 + 海外版 OctRouter） ｜ 法至科技 ｜ 2026.09 - 2026.11"),
    ("p", "基于开源 TokenHub（Go）二次开发的对外平台，兼容 OpenAI 协议、按 Token 计费。平台负责人，7 周提交 680+ 次；国内版与海外版均已上线，目前处于冷启动期。"),
    ("li", "难点：", "支付宝 / 微信回调会丢失或迟到，厘级计费要求一分钱不差；只依赖回调入账，回调丢单即资损。"),
    ("li", "方案：", "每分钟主动查单的恢复循环，与回调走同一条入账管线；48 小时扫单回看处理迟到回调；幂等键账本（seq 水位、balance-after、审计行同事务）；多支付通道按路由名验签；订单与告警经 durable outbox 投递 IM 群。"),
    ("li", "结果：", "上线至今零资损。"),
    ("li", "商业化与运维：", "验证码与 OAuth 登录、充值订单与发票、团队钱包、模型可见性白名单、迁移 CLI；蓝绿发布、每日自动备份；独立拆分海外版 OctRouter，重新设计充值与退款规则。"),
    ("h3", "NextIM 视频会议服务 ｜ 连尚网络 ｜ 2021.08 - 2022.06"),
    ("p", "约 2000 人办公协同平台的视频会议后端。技术栈：Spring Boot、Dubbo + Nacos、Kafka、Redisson、LiveKit RTC。10 个月提交 120+ 次，负责创建 / 加入会议、主持人转换与多端在线状态。"),
    ("li", "难点：", "主持人退出后按 Redis 在线用户缓存判断是否结束会议，缓存与 LiveKit 真实 RTC 连接不一致（多端在线、异常掉线未清理），会议被误结束。"),
    ("li", "方案与结果：", "在线判断改为「是否还有活跃 rtcId」，以 RTC 实际连接为准；结束会议与用户离开分层清理缓存；主持人转移时校验目标设备在线。误结束问题清零。"),
    ("li", "OOM 排查：", "服务运行一段时间后 OOM，导致假死、前端请求超时；用 JProfiler 分析堆转储，结合最后的请求定位到一处逻辑缺陷使 HashMap 只增不减，修复后问题消除。"),
    ("h3", "房产服务平台 ｜ 连尚网络 ｜ 2018.08 - 2020.05"),
    ("li", "", "WiFi 万能钥匙孵化的房产平台，覆盖 20+ 城市、数万经纪人、累计亿级 C 端用户：负责房源、经纪人端、IM 咨询模块后端，支撑峰值约 1000 QPS、日活 10 万、日增房源 3 万条；热点数据引入 Redis 缓存。"),
    ("h3", "其他项目"),
    ("li", "TDuckX 问卷系统（2024.10 - 2026.08）：", "基于采购的 TDuckX 二次开发，提交 500+ 次，部署到多家客户；开发邮箱同步服务，接收问卷 Webhook、按工号查询 EHR 批量更新员工邮箱。"),
    ("li", "广电 TV 互动小程序（2015 - 2018）：", "对接东方有线、河北有线、河北 IPTV 节目数据，开发微信小程序支持手机推送到电视播放，负责视频推荐与搜索接口。"),
    ("h2", "教育、证书与个人项目"),
    ("li", "", "长春大学 ｜ 软件工程 ｜ 本科 ｜ 2010-2014；上海市中级职称：工程师（计算机应用与智能技术），2024.11"),
    ("li", "个人项目：", "fde-career-planner（https://github.com/hswzhigao/fde-career-planner），FDE 转型规划工具，Next.js + DeepSeek + MySQL。"),
]

JAVA = HEADER + [
    ("b", "求职意向：资深 Java 后端工程师 ｜ 上海 ｜ 期望薪资 40-45K"),
    ("h2", "个人优势"),
    ("li", "12 年 Java 后端：", "连尚网络（WiFi 万能钥匙）7 年，做过亿级用户 C 端房产平台（峰值约 1000 QPS）和约 2000 人企业协同平台的视频会议服务。"),
    ("li", "微服务与中间件实战：", "Spring Boot、Dubbo + Nacos、Kafka、Redis / Redisson 在视频会议、房产、多租户 SaaS 中长期使用，处理过多端在线状态一致性、状态覆盖竞态、内存泄漏导致的 OOM 等问题。"),
    ("li", "B 端 SaaS 与资金安全：", "多租户招聘系统后端主力（后端提交 800+ 次）；开放平台支付对账采用主动查单补偿 + 幂等账本，上线至今零资损。"),
    ("h2", "专业技能"),
    ("li", "Java 与框架：", "Java、并发编程、JVM 内存问题排查（堆转储分析、JProfiler）、Spring Boot / MVC / Security、JPA、MyBatis Plus"),
    ("li", "微服务与中间件：", "Dubbo、Nacos、gRPC、Kafka（异步推送与事件）、Redis / Redisson（热点缓存、分布式锁、在线状态缓存）、MySQL"),
    ("li", "可靠性设计：", "幂等账本、主动查单补偿、outbox 可靠投递、异步任务与竞态修复、多租户数据隔离"),
    ("li", "工程化与其他：", "Docker、K8s、蓝绿发布、Kibana 日志分析；Go、React + TypeScript；Claude、Codex 等 AI Coding 工具"),
    ("h2", "工作经历"),
    ("job", "上海法至科技有限公司 ｜ 全栈开发工程师 ｜ 2025.04 - 2026.11"),
    ("b", "负责多租户招聘系统「一选」后端与大模型 API 开放平台的开发、部署与运维。"),
    ("job", "上海连尚网络科技有限公司（WiFi 万能钥匙） ｜ Java 开发工程师 ｜ 2018.08 - 2025.04"),
    ("b", "2018-2020 负责房产平台后端核心模块；2020-2025 在效率工程部负责企业协同平台 NextIM 的视频会议、推送及问卷系统后端，曾带 2 人小组。"),
    ("b", "更早经历：", "上海视畅（2015.01-2018.05，广电数据对接、小程序与视频推荐）；上海图趣（2018，新零售）；上海德邦物流（2014-2015，运营系统）。"),
    ("h2", "项目经历"),
    ("h3", "NextIM 视频会议服务 ｜ 连尚网络 ｜ 2021.08 - 2022.06"),
    ("p", "约 2000 人办公协同平台的视频会议后端。技术栈：Spring Boot、Dubbo + Nacos、Kafka、Redisson、LiveKit RTC。10 个月提交 120+ 次，负责创建 / 加入会议、主持人转换与多端在线状态。"),
    ("li", "难点：", "主持人退出后按 Redis 在线用户缓存判断是否结束会议，缓存与 LiveKit 真实 RTC 连接不一致（多端在线、异常掉线未清理），会议被误结束。"),
    ("li", "方案与结果：", "在线判断改为「是否还有活跃 rtcId」，以 RTC 实际连接为准；结束会议与用户离开分层清理缓存；主持人转移时校验目标设备在线。误结束问题清零。"),
    ("li", "OOM 排查：", "服务运行一段时间后 OOM，导致假死、前端请求超时；用 JProfiler 分析堆转储，结合最后的请求定位到一处逻辑缺陷使 HashMap 只增不减，修复后问题消除。"),
    ("h3", "房产服务平台 ｜ 连尚网络 ｜ 2018.08 - 2020.05"),
    ("li", "", "WiFi 万能钥匙孵化的房产平台，覆盖 20+ 城市、数万经纪人、累计亿级 C 端用户：负责房源、经纪人端、IM 咨询模块后端，支撑峰值约 1000 QPS、日活 10 万、日增房源 3 万条；热点数据引入 Redis 缓存。"),
    ("h3", "一选 · 多租户招聘系统（后端） ｜ 法至科技 ｜ 2025.08 - 2026.11"),
    ("p", "SaaS 招聘系统，服务连尚、语生等企业；近半年活跃操作账号 211 个、人工关键操作 3.7 万次。技术栈：Spring Boot、JPA + MyBatis Plus、MySQL、Redis / Redisson。后端主力之一，提交 800+ 次。"),
    ("li", "多租户：", "租户上下文透传与业务数据隔离，OA 审批、邮件、短信、AI 模型配置按租户路由，支持新租户初始化。"),
    ("li", "异步评分与竞态修复：", "AI 简历评分改为异步任务，不阻塞招聘流程；修复评分任务覆盖候选人流程状态的竞态；上线首季 279 次评估，单份 P50 51 秒。"),
    ("li", "简历解析与运行分析：", "Tika / PDFBox / OCR 解析多格式简历；基于 Kibana 日志定位邮箱收简历 DNS 故障（占全年错误 95%）与解析竞态空跑。"),
    ("h3", "大模型 API 开放平台 ｜ 法至科技 ｜ 2026.09 - 2026.11"),
    ("p", "基于开源 TokenHub（Go）二次开发，按 Token 计费的对外平台。平台负责人，7 周提交 680+ 次；已上线，处于冷启动期。"),
    ("li", "支付对账与资损防护：", "回调可能丢失或迟到，实现每分钟主动查单的恢复循环（与回调共用入账管线）、48 小时扫单回看、幂等键账本与多通道验签，订单与告警经 outbox 可靠投递；上线至今零资损。"),
] + EDU

if __name__ == "__main__":
    build(FULL, "廖志高-简历.docx")
    build(JAVA, "廖志高-简历-Java后端版.docx")
    print("ok")
