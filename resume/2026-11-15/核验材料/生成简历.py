"""从同一内容源生成三种投递方向的 Markdown 和 DOCX；不覆盖旧简历。"""
from pathlib import Path
import re
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.text import WD_ALIGN_PARAGRAPH

OUT = Path(__file__).resolve().parent.parent
BASE = OUT.parent / '廖志高-简历-精简版.docx'

def h(t): return ('h', t)
def p(t): return ('p', t)
def b(t): return ('b', t)
def project(t, meta, intro, bullets):
    return [('project', t), ('meta', meta), p(intro)] + [b(v) for v in bullets]

CONTACT = '13611643209  |  ccuzhigao@163.com  |  github.com/hswzhigao'
EDU = '长春大学  软件工程本科  2010—2014  |  上海市中级职称 工程师  2024.11'
JOBS = [
    ('job', '上海法至科技有限公司  |  后端与 AI 应用开发  |  2025.04—2026.11'),
    p('一选招聘系统后端主力之一，承担部分前端；主导模型 API 平台二次开发与上线，开发招聘 CLI 与排障工具。'),
    ('job', '上海连尚网络科技有限公司  |  Java 开发  |  2018.08—2025.04'),
    p('先后负责房产平台业务模块、企业机器人开放平台；参与 IM、视频会议与服务迁移，承担问卷系统二次开发。'),
    ('job', '上海图趣信息科技有限公司  |  Java 开发  |  2018.05—2018.08'),
    p('参与新零售业务数据库、后端接口与部分 React 页面开发。'),
    ('job', '上海视扬信息科技有限公司  |  Java 开发与客户实施  |  2015—2018'),
    p('广电与 IPTV 数据对接、电视互动、搜索推荐及现场交付；2016—2017 年在河北有线驻场半年多。'),
    ('job', '上海德邦物流  |  Java 开发  |  2014—2015'),
    p('参与物流运营系统前后台开发与维护。'),
]

HIRING_INTRO = '招聘 SaaS，覆盖候选人、面试、背调、Offer 与预入职。2026.05—11 两个部署的日志统计：211 个活跃操作账号，约 3.7 万次人工关键写操作，已剔除草稿自动保存。'
PLATFORM_INTRO = '基于开源 TokenHub 二次开发，主导商业化模块、前后端改造及上线；国内版与海外 OctRouter 均已上线。'

JAVA = [
    h('个人优势'),
    b('12 年后端开发经历，长期使用 Java，覆盖企业协同、消息通知、多租户 SaaS 与业务系统集成。'),
    b('独立完成企业机器人开放平台从需求到上线；处理过通知拥堵、会议多端状态、异步任务覆盖业务状态等问题。'),
    b('能结合代码、日志与版本定位跨服务问题；使用 AI Coding 完成开发，并核对实现、异常路径与测试。'),
    h('专业技能'),
    p('Java、Spring Boot / MVC / Security、JPA、MyBatis Plus；MySQL、Redis / Redisson、Kafka、Dubbo、Nacos。'),
    p('业务接口与权限、异步任务、回调幂等、支付补偿、租户上下文；Docker、Kubernetes 部署维护、Kibana 日志分析。'),
    p('Go、React / TypeScript 的项目开发经验；LLM API、结构化输出、Agent Skill 与 CLI 工具开发。'),
    h('工作经历'), *JOBS,
    h('项目经历'),
    *project('一选 多租户招聘系统', '法至科技  |  2025.08—2026.11  |  Java、Spring Boot、MySQL、Redis', HIRING_INTRO, [
        '负责后端迭代与跨服务集成，覆盖面试、背调、Offer 等流程；处理 OA 回调、外链与邮件发送中的租户上下文传递。',
        '实现异步简历初评与两遍 LLM 复核；将评分回写改为定向更新 AI 分数字段，避免旧对象覆盖候选人当前流程状态。',
        '接入 PDF、Word 与图片简历解析及背调摘要；结合 Kibana 和源码追踪邮箱收简历、解析任务与租户配置问题。',
    ]),
    ('break', ''),
    h('项目经历 续'),
    *project('企业机器人开放平台', '连尚网络  |  2020—2021 年起建设并持续维护', '面向约 2000 名员工所在企业的通知与告警场景，独立完成需求、原型、方案、开发、部署与迭代。', [
        '提供机器人账号管理、开放接口与权限控制，让业务系统通过机器人发送通知、活动与告警消息。',
        '针对异常高频调用引发的消息拥堵，增加黑名单与按机器人、部门及秒／分钟／天维度的发送频率限制。',
        '结合调用方与消息处理链路定位问题，持续维护接入及发送功能。该平台初期建设未使用 AI Coding。',
    ]),
    *project('NextIM 企业协同视频会议', '连尚网络  |  2021.08—2022.06  |  Spring Boot、Dubbo、Kafka、Redis', '负责创建与加入会议、主持人角色及多端在线状态等业务后端，对接 RTC 服务。', [
        '针对同一账号多端在线场景，将主持人离开判断从用户维度改为 RTC 连接维度，并修正角色信息读取。',
        '完善结束会议时的在线缓存清理与主持人目标设备校验；参与协同系统服务剥离、迁移与部署维护。',
    ]),
    *project('大模型 API 开放平台', '法至科技  |  2026.09—2026.11  |  Go、React / Next.js、数据库事务', PLATFORM_INTRO, [
        '实现账号登录、钱包充值、订单流水、模型与团队权限；接入支付宝与微信支付，处理多通道回调验签。',
        '以主动查单补偿丢失或延迟的回调，与回调共用入账流程；使用幂等控制与事务处理防止重复入账。',
        '业务事务内写入通知 outbox，后台领取后异步发送并退避重试；维护蓝绿发布与数据备份。',
    ]),
    *project('房产平台与问卷业务', '连尚网络及后续维护  |  2018—2026', '按业务模块承担开发与集成。', [
        '房产平台：房源同步与上架、经纪人及运营后台、融云 IM 接入；为热点查询使用 Redis 缓存。',
        '问卷系统：基于采购产品二次开发问卷模板、采集与导出；以 Webhook 对接 EHR 查询并同步员工邮箱。',
    ]),
    h('教育与证书'), p(EDU),
]

AI = [
    h('个人优势'),
    b('12 年后端开发经历，近年在招聘业务中交付 LLM 简历匹配、结构化风险分析与背调摘要，并承担系统集成和排障。'),
    b('主导基于 TokenHub 的模型 API 平台商业化改造；开发 Hire CLI 与 Skills，让 Agent 在权限边界内调用业务能力。'),
    b('有 RAG 个人作品与客户现场交付经历；使用 Claude、Codex、DimAgent 辅助工程开发，能核对日志、代码版本与模型结论。'),
    h('专业技能'),
    p('LLM API、Prompt 与结构化输出、异步评分及复核、Agent 工具调用、Skill / CLI；RAG 混合召回、LangGraph、MCP 有个人作品实践。'),
    p('Java / Spring Boot 为主；Go、React / TypeScript 项目开发；Python / FastAPI、PostgreSQL / pgvector 用于个人检索作品。'),
    p('MySQL、Redis、Kafka；Docker、Kubernetes 部署维护、Kibana；回调幂等、事务 outbox、测试与日志观测。'),
    h('工作经历'), *JOBS,
    h('项目经历'),
    *project('一选 AI 招聘与背调', '法至科技  |  2025.08—2026.11  |  后端主力之一，承担部分前端', HIRING_INTRO, [
        '实现 JD 匹配项与简历评分、初筛／面试／推进风险等分层展示；输出匹配证据、缺失证据与风险，支持后续问答和分数变化解释。',
        '实现初评与第二遍复核、结果校验及评分日志；修复异步评分回写覆盖候选人流程状态的问题。',
        '背调按 HR 自定义问题对齐转写文本中的回答并生成摘要；接入多格式简历解析，按租户路由 AI 配置与业务集成。',
    ]),
    ('break', ''),
    h('项目经历 续'),
    *project('大模型 API 开放平台与 OctRouter', '法至科技  |  2026.09—2026.11  |  Go、Next.js / React', PLATFORM_INTRO, [
        '开发手机／邮箱验证码与 OAuth 登录、API Key、充值订单、钱包流水、发票申请、模型可见性与团队钱包。',
        '接入支付通道，实现回调验签、主动查单补偿与幂等入账；通过事务 outbox 异步投递订单和告警通知。',
        '实现旧平台用户、额度与 API Key 迁移工具；处理海外版本配置差异，维护蓝绿发布与备份。',
    ]),
    *project('Hire CLI 与跨系统排障工具', '法至科技  |  2026.06—2026.11  |  TypeScript、Skills、Kibana', '把招聘业务 API 与排障经验封装为可供 Agent 使用的工具。', [
        '覆盖候选人、职位、面试与 Offer 等查询；支持创建候选人、简历解析评分及授权范围内的面试写入，其余流程提供 dry-run 预览。',
        '按操作限制生产写入并要求确认文本；统一过滤薪酬、证件与 Offer 私密字段，兼顾命令行和文件输出。',
        '结合截图、时间、版本、日志与多仓代码追踪跨系统问题；沉淀 Kibana 查询脚本与运行看板，复用于招聘、OA、EHR 等业务线。',
    ]),
    *project('resume-agent-demo 简历检索作品', '个人开源演示  |  2026.11  |  Python、FastAPI、PostgreSQL', 'github.com/hswzhigao/resume-agent-demo  |  演示 hhao1121.cn/demo/', [
        '以 pgvector 向量召回与 pg_trgm 关键词召回做 RRF 融合，支持可选重排和带引用的匹配解释。',
        '用 LangGraph 编排查询、检索、评分和解释，以 MCP 暴露检索工具；支持无模型密钥降级与手机号／邮箱打码。',
        '基于 12 条合成查询建立 hit@k / MRR 回归基线，接入可选 Langfuse trace，并配置单测、数据库集成测试与 CI。',
    ]),
    *project('早期独立交付与协同业务', '连尚网络  |  2020—2025', '独立建设企业机器人开放平台，完成权限、消息接口、黑名单与分维度限流；参与企业 IM 厂商推送、会议业务及服务迁移。', []),
    h('教育与证书'), p(EDU),
]

DELIVERY = [
    h('个人优势'),
    b('12 年后端与业务交付经历，能从需求沟通推进到方案、开发、部署和维护；有企业内部平台独立交付与广电客户长期驻场经验。'),
    b('以 Java 为基础，能够承担 Go、React / TypeScript 开发；近年结合 AI Coding 完成招聘 AI 功能、模型 API 平台和业务工具。'),
    b('曾参与创业团队协作，直接对接客户研发负责人，组织需求反馈、演示与培训；求职方向为兼顾开发和交付的小团队核心技术岗位。'),
    h('专业技能'),
    p('需求梳理、接口与权限设计、跨系统集成、上线部署、现场演示培训、故障跟进；机器人开放接口与多租户 SaaS。'),
    p('Java、Spring Boot、MySQL、Redis、Kafka；Go、React / TypeScript；Docker、Kubernetes 部署维护与 Kibana 排障。'),
    p('LLM 结构化评分、背调摘要、Agent Skill / CLI；Claude、Codex、DimAgent 辅助工程开发与证据核对。'),
    h('工作经历'), *JOBS,
    h('项目经历'),
    *project('大模型 API 平台 国内版与海外版', '法至科技  |  2026.09—2026.11  |  主导二次开发与上线', PLATFORM_INTRO, [
        '将开源网关能力扩展为客户可用的账号、API Key、钱包充值、账单流水、发票及团队权限流程，承担前后端与部署工作。',
        '围绕支付回调异常补充主动查单、幂等入账与通知重试；开发用户和额度迁移工具，处理国内及海外版本差异。',
        '维护蓝绿发布与备份，持续处理上线后的登录、支付、权限和计费问题。',
    ]),
    ('break', ''),
    h('项目经历 续'),
    *project('一选 招聘业务与 AI 改造', '法至科技  |  2025.08—2026.11  |  后端主力之一，承担部分前端', HIRING_INTRO, [
        '接手既有招聘系统并持续迭代，串联候选人、面试、背调、Offer 与预入职，对接 OA、邮件、短信、日程及会议服务。',
        '将 JD 匹配和简历评分、两遍复核、风险提示及背调摘要接入 HR 原有流程；处理租户权限与配置差异。',
        '为 Agent 开发 Hire CLI，提供查询、授权写入、dry-run 与敏感信息过滤；把常见排障步骤沉淀为 Skills 和日志查询工具。',
    ]),
    *project('企业机器人开放平台', '连尚网络  |  2020—2021 年起建设并持续维护  |  独立交付', '企业内部通知、活动与告警场景，使用方所在企业约 2000 名员工。', [
        '独立从需求分析与最小原型推进到接口、管理后台、权限、部署和持续维护，初期建设未使用 AI Coding。',
        '针对调用异常导致的消息拥堵，增加黑名单与按机器人、部门、秒／分钟／天维度的发送限制，协调调用方处理异常。',
    ]),
    *project('广电 IPTV 对接与河北有线驻场', '上海视扬相关业务及后续创业协作  |  2015—2018', '服务东方有线、河北有线及河北 IPTV；2016—2017 年在河北有线连续驻场半年多，直接对接研发负责人。', [
        '开发节目数据 Web Service 对接、微信与电视多屏互动、搜索推荐接口，承担现场部署、演示与使用培训。',
        '收集客户需求并转为内部开发任务，协调研发与现场交付；2018 年原团队解散后，组织两名前同事恢复遗留系统并完成培训收尾。',
    ]),
    *project('问卷及企业协同集成', '连尚网络与法至科技  |  2020—2026', '承担问卷产品二次开发和相关业务集成。', [
        '问卷模板、采集与导出，按客户环境部署维护；通过 Webhook 查询 EHR 并同步员工邮箱。',
        '参与 IM 厂商推送、视频会议主持人和多端状态、系统迁移；结合日志与源码处理跨服务故障。',
    ]),
    h('教育与证书'), p(EDU),
]

VARIANTS = [
    ('廖志高-Java后端版-2026-11-15', '资深 Java 后端工程师', JAVA),
    ('廖志高-AI应用与Agent版-2026-11-15', 'AI 应用工程师  /  Agent 应用工程师', AI),
    ('廖志高-核心技术与交付版-2026-11-15', '核心后端工程师  /  技术交付负责人', DELIVERY),
]

def set_font(font, size=11, bold=False):
    font.name = 'Arial Unicode MS'
    font.size = Pt(size)
    font.bold = bold
    font.color.rgb = RGBColor(0, 0, 0)

def run_font(run, size=11, bold=False):
    set_font(run.font, size, bold)
    run._element.get_or_add_rPr().rFonts.set(qn('w:eastAsia'), 'Arial Unicode MS')

def add(doc, text, size=11, bold=False, before=0, after=3, keep=False, style=None):
    para = doc.add_paragraph(style=style)
    fmt = para.paragraph_format
    fmt.space_before = Pt(before)
    fmt.space_after = Pt(after)
    fmt.line_spacing = Pt(size * 1.32)
    fmt.keep_with_next = keep
    fmt.widow_control = True
    grid = OxmlElement('w:snapToGrid')
    grid.set(qn('w:val'), '0')
    para._p.get_or_add_pPr().append(grid)
    run_font(para.add_run(text), size, bold)
    return para

def build(stem, target, rows):
    # A4 follows the existing resume reference; replace content, retain its paper size.
    ref = Document(BASE)
    doc = Document()
    s = doc.sections[0]
    s.page_width = ref.sections[0].page_width
    s.page_height = ref.sections[0].page_height
    s.top_margin = Cm(1.35)
    s.bottom_margin = Cm(1.3)
    s.left_margin = s.right_margin = Cm(1.65)
    s.header_distance = Cm(.5)
    s.footer_distance = Cm(.55)
    for name in ['Normal', 'Title', 'Subtitle', 'Heading 1', 'Heading 2']:
        st = doc.styles[name]
        set_font(st.font)
        st.element.get_or_add_rPr().rFonts.set(qn('w:eastAsia'), 'Arial Unicode MS')
    # Bundled default templates can carry a themed rule under Title.
    for element in doc.styles.element.iter():
        if element.tag == qn('w:pBdr'):
            element.getparent().remove(element)
    doc.core_properties.author = '廖志高'
    doc.core_properties.title = f'廖志高 {target}'
    doc.core_properties.subject = '求职简历 2026年11月15日'
    doc.core_properties.keywords = target
    add(doc, '廖志高', 23, True, after=3, style='Title')
    add(doc, target + '  |  上海', 12, True, after=3)
    add(doc, '12 年后端开发经验  |  本科 软件工程', 10, after=2)
    add(doc, CONTACT, 9.5, after=5)
    for kind, text in rows:
        if kind == 'break':
            doc.add_page_break()
        elif kind == 'h':
            add(doc, text, 12.5, True, before=7, after=4, keep=True, style='Heading 1')
        elif kind == 'project':
            add(doc, text, 11.5, True, before=6, after=2, keep=True, style='Heading 2')
        elif kind == 'meta':
            add(doc, text, 9.5, after=3, keep=True)
        elif kind == 'job':
            add(doc, text, 10.5, True, before=3, after=2, keep=True)
        elif kind == 'b':
            para = add(doc, text, after=3)
            para.paragraph_format.left_indent = Cm(.26)
            para.paragraph_format.first_line_indent = Cm(-.26)
            para.runs[0].text = '• ' + text
        else:
            add(doc, text, after=3)
    foot = s.footer.paragraphs[0]
    foot.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    run_font(foot.add_run('廖志高  |  '), 9)
    fld = OxmlElement('w:fldSimple')
    fld.set(qn('w:instr'), 'PAGE')
    foot._p.append(fld)
    doc.save(OUT / (stem + '.docx'))
    md = ['# 廖志高', '', f'求职意向：{target} ｜ 上海', '', '12 年后端开发经验 ｜ 本科 软件工程', '', CONTACT, '']
    for kind, text in rows:
        if kind == 'break':
            continue
        if kind == 'h':
            if text.endswith(' 续'): continue
            md.extend(['## ' + text, ''])
        elif kind == 'project': md.extend(['### ' + text, ''])
        elif kind == 'job': md.extend(['**' + text + '**', ''])
        elif kind == 'b': md.extend(['- ' + text, ''])
        else: md.extend([text, ''])
    (OUT / (stem + '.md')).write_text('\n'.join(md), encoding='utf-8')
    print(stem, 'characters', sum(len(t) for _, t in rows))

if __name__ == '__main__':
    for spec in VARIANTS:
        build(*spec)
