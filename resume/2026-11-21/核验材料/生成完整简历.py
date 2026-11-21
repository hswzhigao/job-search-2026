"""复用 11/20 简历的实际段落组件，生成完整经历版 Word 与 Markdown。"""
from pathlib import Path
from copy import deepcopy
import hashlib
import json
import re
import zipfile
from lxml import etree as E

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'resume/2026-11-21'
REF = ROOT / 'resume/2026-11-20/廖志高-Java后端版-2026-11-20.docx'
NAME = '廖志高-完整简历-2026-11-21'
W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
NS = {'w': W}
def tag(n): return '{'+W+'}'+n
def h(s): return ('h', s)
def p(s): return ('p', s)
def b(s): return ('b', s)
def job(s, body): return [('job', s), p(body)]
def project(title, meta, intro, bullets):
    return [('project', title), ('meta', meta), p(intro)] + [b(x) for x in bullets]

PAGES = [
[
    h('个人优势'),
    b('12 年后端与业务交付经验，以 Java 为主，覆盖企业协同、多租户招聘 SaaS、消息通知、房产及广电业务；能够持续负责需求、开发、联调、部署与维护。'),
    b('独立建设企业机器人开放平台，负责 IM 离线推送从 0 到 1 建设；承担一选后期前后端迭代，主导 Go 模型 API 平台商业化二次开发与国内外版本上线。'),
    b('有招聘 AI、受控业务工具及 RAG 个人作品；结合 Claude、Codex、DimAgent 完成工程开发，并核对代码、异常路径与交付结果；有客户长期驻场、演示与培训经历。'),
    h('专业技能'),
    b('后端与服务：Java、Spring Boot / MVC / Security、JPA、MyBatis Plus；Dubbo、Nacos；业务接口、权限、租户上下文与跨系统集成。'),
    b('数据与可靠性：MySQL 表设计与 SQL 查询、Redis / Redisson 缓存与锁、Kafka；异步任务、回调幂等、支付查单补偿、事务 outbox、设备与消息状态处理。'),
    b('全栈与多语言：React、TypeScript、Vite 用于一选 PC / 移动端；Go、Next.js / React 用于 API 平台；Python / FastAPI 与 PostgreSQL 用于个人检索作品。'),
    b('AI 应用与工具：LLM API、Prompt、结构化输出、初评与复核、业务 CLI / Skills；RAG 混合召回、LangGraph 固定工作流、MCP 有个人作品实践。'),
    b('工程交付：Linux、Git、Docker、Kubernetes 部署维护；蓝绿发布、备份、Kibana 日志分析、自动化测试与 GitHub Actions；需求澄清、现场联调与用户培训。'),
    h('工作经历'),
    *job('上海法至科技有限公司  |  后端与 AI 应用开发  |  2025.04—2026.11',
         '负责一选后期后端、PC 与移动端迭代、招聘 AI 和业务集成；主导模型 API 平台二次开发，持续负责 IM 推送、问卷及业务工具。'),
    *job('上海连尚网络科技有限公司  |  Java 开发  |  2018.08—2025.04',
         '先后承担房产、企业协同与问卷业务；从 0 到 1 建设机器人开放平台和 IM 离线推送，负责会议业务并参与服务剥离与迁移。'),
    *job('上海图趣信息科技有限公司  |  Java 开发  |  2018.05—2018.08',
         '参与新零售业务数据库设计、Spring / MyBatis 接口与部分 React 页面开发，配合前后端联调。'),
    *job('上海视扬信息科技有限公司  |  Java 开发与客户实施  |  2015—2018',
         '参与广电 IPTV 数据对接、微信与电视互动、搜索推荐及客户交付；2016—2017 年在河北有线连续驻场半年多。'),
    *job('上海德邦物流  |  Java 开发  |  2014—2015',
         '参与物流运营系统前后台功能开发、业务接口联调与日常维护。'),
    h('教育与证书'),
    p('长春大学  |  软件工程本科  |  2010—2014'),
    p('上海市中级职称  工程师  |  2024.11'),
],
[
    h('项目经历'),
    *project('一选 多租户智能招聘系统',
        '法至科技  |  2025.08—2026.11  |  Java、Spring Boot、JPA / MyBatis Plus、MySQL、Redis、React / TypeScript、Vite',
        '面向企业的招聘 SaaS，覆盖需求与职位、候选人、面试、背调、Offer 及预入职。负责后期后端、PC 与移动端迭代及联调，将 AI 能力接入既有招聘流程。', [
        '业务与全栈迭代：承担候选人、面试、背调、Offer 等模块功能和页面交付，处理客户配置差异、附件及审批信息展示，并联调外围系统。',
        'AI 匹配与评估：实现 JD 匹配项、简历评分与结构化优势风险；将简历初筛、面试判断和推进风险分层展示，提供匹配证据、缺失信息及后续问答依据。',
        '异步评分与复核：实现初评、第二遍复核、结果校验与评分日志；修复旧候选人对象整体回写覆盖流程状态的问题，改为定向更新 AI 字段，保留当前业务状态。',
        '解析与背调摘要：接入 PDF、Word、图片简历解析；按 HR 自定义问题对齐第三方录音转写中的回答，生成背调摘要，辅助 HR 核对与判断。',
        '多租户与系统集成：处理 OA 审批回调、外链和异步任务的租户上下文；按租户路由邮件、短信与 AI 配置，对接日程、会议和 EHR 等服务。',
        '运行排障与规模：结合 Kibana、请求时间和多仓源码追踪收简历、解析任务及租户配置问题。2026.05—11 两部署日志统计为 211 个活跃操作账号、约 3.7 万次人工关键写操作，已剔除草稿自动保存。',
    ]),
    *project('大模型 API 开放平台与 OctRouter',
        '法至科技  |  2026.09—2026.11  |  Go、Next.js / React、TypeScript、Docker Compose',
        '基于开源 TokenHub 的模型 API 平台，主导商业化模块、前后端改造、迁移与部署；国内版和海外 OctRouter 均已上线。', [
        '账号与商业化功能：开发手机 / 邮箱验证码与 OAuth 登录、API Key、充值订单、钱包流水、发票申请和用量导出，完善团队钱包、模型可见性与授权。',
        '支付与补偿：接入支付宝、微信支付等通道，处理回调验签；补充主动查单恢复延迟或缺失回调，与回调共用入账流程，以幂等控制与数据库事务防止重复入账。',
        '事务通知：在业务事务内写入订单与告警 outbox，后台领取事件、异步发送并退避重试，避免通知调用与交易提交直接耦合。',
        '迁移与版本交付：开发用户、额度及 API Key 迁移工具，维护国内外版本的品牌、配置与充值规则差异，承担前后端联调和部署。',
        '上线维护：维护蓝绿发布检查、数据备份与异常告警，持续处理登录、权限、支付和额度相关问题。',
    ]),
],
[
    h('项目经历 续'),
    *project('企业 IM 离线推送',
        '连尚网络建设，法至科技持续负责  |  Java、Spring Boot、Kafka、Redis、厂商推送 SDK',
        '负责离线推送模块从 0 到 1 建设，并跨两家公司持续承担功能迭代、厂商适配与维护，为企业 IM 补充移动端通知链路。', [
        '设备生命周期：实现设备注册、注销及用户设备关联，处理设备有效性、重复注册和多端注销，结合注册时间校验避免旧注销事件影响较新的注册状态。',
        '异步消费与厂商适配：消费 Kafka 推送及设备事件，按接收用户、设备和厂商分发；接入华为、小米、OPPO、vivo、荣耀与 APNs 等通道。',
        '重复检查与排障：基于 Redis 对重复推送做检查；结合消息 ID、设备标识、消费与推送结果日志、trace 信息定位消费延迟、设备状态和厂商返回问题。',
    ]),
    *project('企业机器人开放平台',
        '连尚网络  |  2020—2021 年起建设并持续维护',
        '面向约 2000 名员工所在企业的通知、活动与告警需求，独立完成需求沟通、最小原型、方案、开发、部署及后续迭代。', [
        '账号与开放接口：提供机器人账号管理、接口接入与权限控制，使业务系统通过统一入口发送通知和告警，并承担管理及接入维护。',
        '线上治理：针对机器人异常高频调用导致的消息拥堵，增加黑名单与按机器人、部门、秒 / 分钟 / 天维度的发送限制，结合调用方排查异常来源。',
    ]),
    *project('NextIM 视频会议与服务集成',
        '连尚网络及后续维护  |  Spring Boot、Dubbo、Nacos、Kafka、Redis / Redisson',
        '负责会议创建、加入、主持人角色与多端在线状态等业务后端，对接 RTC 能力，并参与企业协同服务的剥离、迁移与部署维护。', [
        '多端状态处理：针对同一账号多设备在线，将主持人离会判断从用户维度调整为 RTC 连接维度，修正主持人角色信息读取和目标设备校验。',
        '缓存与生命周期：完善结束会议时的在线用户缓存清理，联调会议与账号、日程等外围服务，配合团队 RTC 服务完成会议业务对接。',
    ]),
    *project('Hire CLI 与跨系统排障工具',
        '法至科技  |  2026.06—2026.11  |  TypeScript、Skills、招聘 API、Kibana',
        '把现有招聘 API、操作约束和排障步骤封装为 CLI / Skills，供 Codex、DimAgent 等现有 Agent 调用。', [
        '业务工具：覆盖候选人、职位、面试与 Offer 等查询，支持简历解析、AI 评分和授权范围内的写入；为未开放自动执行的操作提供 dry-run 预览。',
        '操作控制：区分环境和读写操作，设置本地生产写入限制与确认，统一过滤薪酬、证件及 Offer 等敏感字段，覆盖终端和文件输出。',
        '日志与代码排障：将用户截图、时间、请求、版本、Kibana 日志与多仓代码关联核对，沉淀查询脚本、运行报告和 Skills，复用于招聘、OA、EHR、会议等业务线。',
    ]),
],
[
    h('项目经历 续'),
    *project('问卷系统与员工邮箱同步',
        '连尚网络至法至科技  |  2024.10—2026  |  Java、问卷 Webhook、EHR 接口',
        '基于采购的 TDuckX 问卷产品进行二次开发，承担问卷业务功能、客户部署与外部系统对接。', [
        '问卷业务：开发及维护问卷模板、数据收集与导出，处理不同客户的配置和功能差异，配合部署与使用问题排查。',
        '系统联动：开发邮箱同步服务，接收问卷 Webhook，按工号查询 EHR 信息并批量更新员工邮箱域名，衔接问卷采集与组织数据维护。',
    ]),
    *project('房产服务平台',
        '连尚网络  |  2018—2020  |  Spring Boot、MyBatis Plus、MySQL、Redis、融云 IM',
        '内部孵化的房源、经纪人与代理运营平台，负责房源、经纪人端及 IM 咨询等后端业务模块。', [
        '房源与运营：对接已有数据源，完成房源数据同步、上架及管理后台功能，支持经纪人与代理运营流程；为热点查询使用 Redis 缓存。',
        '咨询集成：接入融云 IM，完成咨询相关接口联调与维护，衔接用户与经纪人沟通，并处理相关后端业务。',
    ]),
    *project('广电 IPTV 数据对接与客户交付',
        '上海视扬相关业务及后续协作  |  2015—2018  |  Java、Web Service、搜索与微信电视互动',
        '服务东方有线、河北有线及河北 IPTV 等客户，承担节目数据接口、手机与电视互动、搜索推荐及现场实施。', [
        '开发与现场联调：对接节目数据与 Web Service，开发搜索推荐及互动相关接口，参与现场部署、问题定位、演示与用户培训。',
        '客户协作：2016—2017 年在河北有线连续驻场半年多，直接对接客户研发负责人，整理需求、协调内部开发并推动上线与培训。',
        '持续负责：2018 年原团队解散后，组织两名前同事协助恢复遗留系统，并到现场完成培训收尾。',
    ]),
    h('个人项目与工程实践'),
    *project('resume-agent-demo 简历检索与匹配',
        '个人开源演示  |  2026.11  |  Python、FastAPI、PostgreSQL、pgvector、LangGraph、MCP',
        'github.com/hswzhigao/resume-agent-demo  |  线上演示 hhao1121.cn/demo/，使用合成简历数据。', [
        '检索与解释：解析、切分与向量化入库，结合 pgvector 向量召回和 pg_trgm 关键词召回做 RRF 融合，支持可选重排与带引用的匹配解释。',
        '编排与工具：用 LangGraph 编排查询、检索、评分和解释固定流程，通过 MCP 暴露检索与解释工具；支持无模型密钥的确定性降级和手机号 / 邮箱打码。',
        '评测与测试：以 12 条合成查询做 hit@k / MRR 回归，配置可选 Langfuse trace、单元与数据库集成测试、GitHub Actions 和 Docker Compose。',
    ]),
    b('个人全栈实践：围绕自己及朋友的选片、酒店订单等实际需求，借助 AI Coding 完成页面、接口、数据存储与部署；另有职业规划工具及面试学习网站，持续维护多行笔记和后台连续音频等功能。作品入口：github.com/hswzhigao。'),
]
]

def text_of(node):
    return ''.join(node.itertext())

def fill(pattern, text, bold_lead=False):
    node = deepcopy(pattern)
    for child in list(node):
        if child.tag != tag('pPr'): node.remove(child)
    original = pattern.find('w:r/w:rPr', NS)
    chunks = [(text, False)]
    if bold_lead and '：' in text:
        lead, body = text.split('：', 1)
        if len(lead) < 22: chunks = [(lead+'：', True), (body, False)]
    for value, bold in chunks:
        run = E.SubElement(node, tag('r'))
        if original is not None: run.append(deepcopy(original))
        if bold:
            prop = run.find(tag('rPr'))
            if prop is None: prop = E.SubElement(run, tag('rPr'))
            E.SubElement(prop, tag('b'))
        t = E.SubElement(run, tag('t'))
        t.set('{http://www.w3.org/XML/1998/namespace}space', 'preserve')
        t.text = value
    return node

def build():
    before = hashlib.sha256(REF.read_bytes()).hexdigest()
    assert before == '6b9134b738132d3fe042d566bbabbc86d0807af8ef37543cef6d6051749a64a5'
    with zipfile.ZipFile(REF) as z: parts = {n:z.read(n) for n in z.namelist()}
    doc = E.fromstring(parts['word/document.xml']); body = doc.find('w:body', NS)
    paras = body.findall('w:p', NS)
    patterns = {
        'h': next(p for p in paras if p.find('w:pPr/w:pStyle',NS) is not None and p.find('w:pPr/w:pStyle',NS).get(tag('val')) == 'Heading1'),
        'project': next(p for p in paras if p.find('w:pPr/w:pStyle',NS) is not None and p.find('w:pPr/w:pStyle',NS).get(tag('val')) == 'Heading2'),
        'b': next(p for p in paras if text_of(p).startswith('• ')),
        'break': next(p for p in paras if p.find('w:r/w:br[@w:type="page"]',NS) is not None),
        'job': next(p for p in paras if text_of(p).startswith('上海法至科技有限公司')),
        'meta': next(p for p in paras if text_of(p).startswith('法至科技  |  2025.08')),
        'p': next(p for p in paras if text_of(p).startswith('负责一选后期前后端迭代')),
    }
    section = deepcopy(body.find('w:sectPr', NS)); title = [deepcopy(p) for p in paras[:4]]
    title[1] = fill(title[1], '资深后端工程师  |  AI 应用与全栈开发  |  上海')
    for child in list(body): body.remove(child)
    for p0 in title: body.append(p0)
    for index, rows in enumerate(PAGES):
        if index: body.append(deepcopy(patterns['break']))
        for kind, text in rows:
            body.append(fill(patterns[kind], ('• ' if kind == 'b' else '')+text, kind == 'b'))
    body.append(section)
    parts['word/document.xml'] = E.tostring(doc,xml_declaration=True,encoding='UTF-8',standalone=True)
    settings = E.fromstring(parts['word/settings.xml']); field=settings.find('w:updateFields',NS)
    if field is None: field=E.SubElement(settings,tag('updateFields'))
    field.set(tag('val'),'true');parts['word/settings.xml']=E.tostring(settings,xml_declaration=True,encoding='UTF-8',standalone=True)
    core=E.fromstring(parts['docProps/core.xml'])
    for key, value in [('title','廖志高 完整简历'),('subject','求职简历 2026年11月21日')]:
        item=core.find('{http://purl.org/dc/elements/1.1/}'+key)
        if item is not None: item.text=value
    parts['docProps/core.xml']=E.tostring(core,xml_declaration=True,encoding='UTF-8',standalone=True)
    OUT.mkdir(parents=True,exist_ok=True); dst=OUT/(NAME+'.docx')
    with zipfile.ZipFile(dst,'w',zipfile.ZIP_DEFLATED) as z:
        for name, value in parts.items(): z.writestr(name,value)
    with zipfile.ZipFile(REF) as a,zipfile.ZipFile(dst) as b0:
        assert set(a.namelist())==set(b0.namelist())
        changed=[n for n in a.namelist() if a.read(n)!=b0.read(n)]
    assert set(changed) <= {'word/document.xml','word/settings.xml','docProps/core.xml'}
    assert hashlib.sha256(REF.read_bytes()).hexdigest()==before
    md=['# 廖志高','','求职意向：资深后端工程师 / AI 应用与全栈开发 ｜ 上海','','12 年后端开发经验 ｜ 本科 软件工程','','13611643209 | ccuzhigao@163.com | github.com/hswzhigao','']
    for rows in PAGES:
        for kind,text in rows:
            if text=='项目经历 续': continue
            line={'h':'## ','project':'### ','b':'- '}.get(kind,'')+text
            if kind=='job': line='**'+text+'**'
            md.extend([line,''])
    dst.with_suffix('.md').write_text('\n'.join(md),encoding='utf-8')
    report={'reference':str(REF),'reference_sha256':before,'output':str(dst),'changed_package_parts':changed,'page_content_characters':[sum(len(t)for _,t in rows)for rows in PAGES],'manual_pages':len(PAGES),'project_count':sum(kind=='project'for rows in PAGES for kind,_ in rows)}
    (OUT/'核验材料/包结构校验.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(report,ensure_ascii=False,indent=2))

if __name__ == '__main__': build()
