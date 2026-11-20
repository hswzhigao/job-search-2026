"""沿用 11/15 DOCX 组件和页面设置，只更新可编辑正文、日期和字段刷新设置。"""
from pathlib import Path
from copy import deepcopy
import importlib.util,hashlib,json,re,zipfile
from lxml import etree as E
ROOT=Path(__file__).resolve().parents[3]
OLD=ROOT/'resume/2026-11-15';OUT=ROOT/'resume/2026-11-20'
spec=importlib.util.spec_from_file_location('resume_reference',OLD/'核验材料/生成简历.py');ref=importlib.util.module_from_spec(spec);spec.loader.exec_module(ref)
W='http://schemas.openxmlformats.org/wordprocessingml/2006/main';NS={'w':W};tag=lambda n:'{'+W+'}'+n
h=lambda s:('h',s);p=lambda s:('p',s);b=lambda s:('b',s)
def proj(t,m,intro,bs):return [('project',t),('meta',m),p(intro)]+[b(s)for s in bs]
JOBS=[
('job','上海法至科技有限公司  |  后端与 AI 应用开发  |  2025.04—2026.11'),
p('负责一选后期前后端迭代、招聘 AI 与系统集成；主导模型 API 平台二次开发，持续负责 IM 离线推送与业务工具。'),
('job','上海连尚网络科技有限公司  |  Java 开发  |  2018.08—2025.04'),
p('负责企业机器人平台与 IM 离线推送从 0 到 1 建设；承担房产、问卷业务，参与视频会议与服务迁移。'),
('job','上海图趣信息科技有限公司  |  Java 开发  |  2018.05—2018.08'),p('参与新零售业务数据库、后端接口与部分 React 页面开发。'),
('job','上海视扬信息科技有限公司  |  Java 开发与客户实施  |  2015—2018'),p('广电与 IPTV 数据对接、电视互动、搜索推荐及现场交付；2016—2017 年在河北有线驻场半年多。'),
('job','上海德邦物流  |  Java 开发  |  2014—2015'),p('参与物流运营系统前后台开发与维护。')]
HIRING='招聘 SaaS，覆盖候选人、面试、背调、Offer 与预入职。两部署半年日志统计：211 个活跃账号、约 3.7 万次人工关键写操作（2026.05—11，剔除草稿自动保存）。'
PLATFORM='基于开源 TokenHub 二次开发，主导商业化模块、前后端改造及上线；国内版与海外 OctRouter 均已上线。'
IM=proj('企业 IM 离线推送','连尚网络建设，法至科技持续负责  |  Java、Spring Boot、Kafka、Redis','负责模块从 0 到 1 建设，并跨两家公司持续承担迭代、厂商适配与维护。',[
'实现设备注册与注销、用户设备关联、Kafka 消息消费和厂商路由，接入华为、小米、OPPO、vivo、荣耀与 APNs 等通道。',
'处理重复推送检查、设备有效性与多端注销；结合消息和设备标识、推送结果日志及链路信息定位消费与厂商通道问题。'])
ROBOT=proj('企业机器人开放平台','连尚网络  |  2020—2021 年起建设并持续维护','面向约 2000 名员工所在企业的通知与告警场景，独立完成需求、原型、开发、部署与迭代。',[
'提供机器人账号、开放接口与权限控制；针对异常高频调用引发的消息拥堵，增加黑名单与按机器人、部门、秒／分钟／天维度的发送限制。'])
JAVA=[h('个人优势'),
b('12 年 Java 后端经验，覆盖企业协同、多租户 SaaS、消息推送及跨系统集成；有独立平台建设与持续维护经历。'),
b('负责一选后期 Java、React / TypeScript 前后端迭代；使用 AI Coding 辅助开发，审查实现、异常路径与交付结果。'),
b('处理过异步任务覆盖业务状态、推送重复检查、会议多端状态与支付回调补偿等实际问题。'),
h('专业技能'),p('Java、Spring Boot / MVC / Security、JPA、MyBatis Plus；MySQL、Redis / Redisson、Kafka、Dubbo、Nacos。'),p('接口与权限、设备与消息状态、异步任务、回调幂等、支付补偿、租户上下文；Docker、Kubernetes 与 Kibana。'),p('Go、Next.js / React、TypeScript 项目开发；LLM 结构化输出、业务 CLI 与 Skills、AI Coding。'),
h('工作经历'),*JOBS,h('项目经历'),
*proj('一选 多租户招聘系统','法至科技  |  2025.08—2026.11  |  Java / Spring Boot、React / TypeScript、Vite',HIRING,[
'负责后期后端、PC 与移动端迭代及联调，覆盖面试、背调、Offer 等业务；处理 OA 回调、外链与邮件发送的租户上下文。',
'实现简历解析、异步 AI 初评与第二遍复核；将评分回写改为定向更新 AI 字段，避免旧对象覆盖候选人当前流程状态。']),
('break',''),h('项目经历 续'),*IM,
*proj('大模型 API 开放平台与 OctRouter','法至科技  |  2026.09—2026.11  |  Go、Next.js / React、TypeScript',PLATFORM,[
'开发登录、API Key、钱包、订单、发票及团队权限；接入支付验签与主动查单补偿，共用入账流程，通过幂等和事务防止重复入账。',
'业务事务内写入通知 outbox，后台领取、异步发送与退避重试；维护用户及额度迁移、蓝绿发布与备份。']),
*ROBOT,
*proj('NextIM 视频会议与业务集成','连尚网络及后续维护  |  Spring Boot、Dubbo、Kafka、Redis','负责会议创建、加入、主持人及多端状态业务，对接 RTC 并参与服务迁移。',[
'将主持人离开判断从用户维度改为 RTC 连接维度；完善会议结束时的缓存清理与目标设备校验。']),h('教育与证书'),p(ref.EDU)]
AI=[h('个人优势'),b('12 年后端经验，在企业招聘流程中交付 LLM 简历匹配、结构化风险分析与背调摘要，并负责后期前后端迭代。'),
b('主导 Go 模型 API 平台的商业化二次开发与上线；开发 Hire CLI 和 Skills，把现有业务能力接入 Agent 使用流程。'),
b('具备企业消息平台与跨系统交付基础；使用 Claude、Codex、DimAgent 辅助开发，有 RAG 和个人全栈作品。'),
h('专业技能'),p('LLM API、Prompt 与结构化输出、异步评分及复核、业务工具接入；RAG、LangGraph 固定工作流、MCP 用于个人演示。'),p('Java / Spring Boot；Go、Next.js / React、TypeScript；Python / FastAPI、PostgreSQL / pgvector；Vue3 用于个人作品。'),p('MySQL、Redis、Kafka；回调幂等、事务 outbox、日志排障；Docker、Kubernetes 部署维护。'),h('工作经历'),*JOBS,h('项目经历'),
*proj('一选 AI 招聘与前后端迭代','法至科技  |  2025.08—2026.11  |  Java / Spring Boot、React / TypeScript、Vite',HIRING,[
'负责后期后端、PC 与移动端功能迭代及联调，将 AI 评分、风险展示与背调摘要接入既有 HR 流程。',
'实现 JD 匹配项、简历初评与第二遍复核、证据和缺失信息展示；修复评分回写覆盖流程状态，限定更新 AI 字段。',
'接入 PDF、Word 与图片简历解析；按租户路由 AI 配置，对齐背调问题与转写回答生成摘要。']),
('break',''),h('项目经历 续'),
*proj('大模型 API 开放平台与 OctRouter','法至科技  |  2026.09—2026.11  |  Go、Next.js / React、TypeScript',PLATFORM,[
'开发登录、API Key、钱包订单、发票与团队权限；接入支付验签、主动查单和幂等入账，通过事务 outbox 投递通知。',
'开发旧平台用户、额度与 API Key 迁移工具；处理国内外版本差异，维护蓝绿发布与备份。']),
*proj('Hire CLI 与排障工具','法至科技  |  2026.06—2026.11  |  TypeScript、Skills、Kibana','将招聘 API 与操作规范封装为可供现有 Agent 调用的业务工具。',[
'覆盖业务查询、简历解析评分及授权范围内写入；提供 dry-run、本地生产写入限制与确认，统一过滤敏感字段并沉淀跨系统排障步骤。']),
*IM,
*proj('RAG 与个人全栈作品','个人项目  |  2026.11  |  github.com/hswzhigao','简历检索演示：resume-agent-demo；另有选片与酒店订单等实际需求工具。',[
'以 pgvector 与 pg_trgm 混合召回、RRF 融合及可选重排提供引用解释；LangGraph 编排固定流程，以 MCP 暴露检索工具。',
'用 12 条合成查询做演示环境 hit@k / MRR 回归，支持本地 hash 降级、可选 trace 与自动化测试；个人全栈工具覆盖页面、接口、数据与部署。']),h('教育与证书'),p(ref.EDU)]
DELIVERY=[h('个人优势'),b('12 年后端与业务交付经验，能推进需求、方案、开发、部署和维护；有企业平台从 0 到 1 建设及客户长期驻场经历。'),
b('以 Java 为基础，负责一选后期 React / TypeScript 前后端迭代；主导 Go 模型 API 平台二次开发，结合 AI Coding 推进交付。'),
b('能直接对接业务和客户研发负责人，收集需求、演示培训并跟进上线问题；求职方向为小团队核心技术与交付岗位。'),
h('专业技能'),p('需求梳理、接口与权限、跨系统集成、部署维护、现场演示与培训；多租户 SaaS、消息平台与业务 AI 接入。'),p('Java / Spring Boot、Go、Next.js / React、TypeScript；MySQL、Redis、Kafka；Docker、Kubernetes、Kibana。'),p('LLM 评分与摘要、业务 CLI / Skills；Claude、Codex、DimAgent 辅助工程开发与证据核对。'),h('工作经历'),*JOBS,h('项目经历'),
*proj('一选 招聘业务与 AI 全栈迭代','法至科技  |  2025.08—2026.11  |  Java / Spring Boot、React / TypeScript、Vite',HIRING,[
'接手既有系统，负责后期后端、PC 与移动端迭代及联调，对接 OA、邮件、短信、日程与会议服务。',
'将 JD 匹配、简历评分、复核与背调摘要接入招聘流程；处理租户配置差异，修复异步回写覆盖业务状态的问题。']),
('break',''),h('项目经历 续'),
*proj('大模型 API 平台 国内版与海外版','法至科技  |  2026.09—2026.11  |  Go、Next.js / React、TypeScript',PLATFORM,[
'承担账号、API Key、钱包、支付、发票及团队权限的前后端改造；补充主动查单、幂等入账与通知重试。',
'开发用户和额度迁移工具，维护国内外差异化配置、蓝绿发布与备份，持续处理登录、支付及权限问题。']),
*IM,*ROBOT,
*proj('广电 IPTV 对接与客户驻场','上海视扬相关业务及后续创业协作  |  2015—2018','服务东方有线、河北有线及河北 IPTV；2016—2017 年在河北有线连续驻场半年多。',[
'直接对接客户研发负责人，承担数据接口、现场部署、演示与培训；2018 年原团队解散后，组织两名前同事恢复遗留系统并完成培训收尾。']),
h('教育与证书'),p(ref.EDU)]
SPECS=[('Java后端版','资深 Java 后端工程师',ref.JAVA,JAVA),('AI应用与Agent版','AI 应用工程师  /  Agent 应用工程师',ref.AI,AI),('核心技术与交付版','核心后端工程师  /  技术交付负责人',ref.DELIVERY,DELIVERY)]
def paragraph_text(node):return ''.join(node.itertext())
def fill(pattern,text):
 node=deepcopy(pattern)
 for child in list(node):
  if child.tag!=tag('pPr'):node.remove(child)
 run=E.SubElement(node,tag('r'));original=pattern.find('w:r/w:rPr',NS)
 if original is not None:run.append(deepcopy(original))
 t=E.SubElement(run,tag('t'));t.set('{http://www.w3.org/XML/1998/namespace}space','preserve');t.text=text
 return node

def build(name,target,oldrows,rows):
 src=OLD/f'廖志高-{name}-2026-11-15.docx';dst=OUT/f'廖志高-{name}-2026-11-20.docx'
 with zipfile.ZipFile(src)as z:parts={n:z.read(n)for n in z.namelist()}
 doc=E.fromstring(parts['word/document.xml']);body=doc.find('w:body',NS);paras=body.findall('w:p',NS)
 assert len(paras[4:])==len(oldrows),(name,len(paras),len(oldrows))
 patterns={}
 for node,(kind,text)in zip(paras[4:],oldrows):patterns.setdefault(kind,node)
 keep=[deepcopy(x)for x in paras[:4]];section=deepcopy(body.find('w:sectPr',NS))
 for child in list(body):body.remove(child)
 for node in keep:body.append(node)
 for kind,text in rows:
  if kind=='break':body.append(deepcopy(patterns[kind]))
  else:body.append(fill(patterns[kind],('• 'if kind=='b'else'')+text))
 body.append(section)
 parts['word/document.xml']=E.tostring(doc,xml_declaration=True,encoding='UTF-8',standalone=True)
 settings=E.fromstring(parts['word/settings.xml']);field=settings.find('w:updateFields',NS)
 if field is None:field=E.SubElement(settings,tag('updateFields'))
 field.set(tag('val'),'true');parts['word/settings.xml']=E.tostring(settings,xml_declaration=True,encoding='UTF-8',standalone=True)
 core=E.fromstring(parts['docProps/core.xml'])
 ns={'dc':'http://purl.org/dc/elements/1.1/','dcterms':'http://purl.org/dc/terms/'}
 el=core.find('dc:subject',ns)
 if el is not None:el.text='求职简历 2026年11月20日'
 parts['docProps/core.xml']=E.tostring(core,xml_declaration=True,encoding='UTF-8',standalone=True)
 with zipfile.ZipFile(dst,'w',zipfile.ZIP_DEFLATED)as z:
  for n,data in parts.items():z.writestr(n,data)
 with zipfile.ZipFile(src)as old,zipfile.ZipFile(dst)as new:
  changed=[n for n in old.namelist()if old.read(n)!=new.read(n)]
 assert set(changed)<= {'word/document.xml','word/settings.xml','docProps/core.xml'}
 md=['# 廖志高','',f'求职意向：{target} ｜ 上海','','12 年后端开发经验 ｜ 本科 软件工程','',ref.CONTACT,'']
 for kind,text in rows:
  if kind=='break' or (kind=='h'and text.endswith(' 续')):continue
  prefix={'h':'## ','project':'### ','b':'- '}.get(kind,'')
  md += [('**'+text+'**')if kind=='job'else prefix+text,'']
 dst.with_suffix('.md').write_text('\n'.join(md))
 return {'name':name,'characters':sum(len(t)for _,t in rows),'reference':str(src),'reference_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'changed_parts':changed}
if __name__=='__main__':
 report=[build(*s)for s in SPECS];(OUT/'核验材料/包结构校验.json').write_text(json.dumps(report,ensure_ascii=False,indent=2));print(json.dumps([{k:v for k,v in r.items()if k in ['name','characters','changed_parts']}for r in report],ensure_ascii=False))
