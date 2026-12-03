from pathlib import Path
from copy import deepcopy
import zipfile,hashlib,json
from lxml import etree as E
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'resume/2026-12-02';REF=ROOT/'resume/2026-12-01/廖志高-简历-02.docx';NAME='廖志高-简历-04'
W='http://schemas.openxmlformats.org/wordprocessingml/2006/main';NS={'w':W};tag=lambda n:'{'+W+'}'+n
with zipfile.ZipFile(REF)as z:parts={n:z.read(n)for n in z.namelist()}
doc=E.fromstring(parts['word/document.xml']);body=doc.find('w:body',NS);ps=body.findall('w:p',NS);tx=lambda p:''.join(p.itertext())
patterns={'h':ps[4],'p':ps[5],'b':ps[14],'project':ps[12],'meta':ps[13],'job':next(p for p in ps if tx(p).startswith('上海法至科技有限公司')),'break':next(p for p in ps if p.find('w:r/w:br[@w:type="page"]',NS)is not None)}
PAGES=[[
('h','个人简介'),('p','具备 12 年软件研发与业务交付经验，长期承担企业业务系统开发、跨服务集成和客户实施。曾在河北有线连续驻场半年多，直接对接客户研发负责人，整理需求、协调内部开发并完成部署、演示与培训。独立交付企业机器人平台，主导模型 API 平台二次开发及国内外版本上线，能够结合技术实现推进业务落地。'),
('h','核心能力'),
('b','需求与方案：能够与业务、客户研发负责人沟通，梳理功能、业务流程和接口依赖，把需求转为可执行的开发与联调事项；具备原型、系统集成方案和技术问题分析经验。'),
('b','交付与质量：承担从开发、联调到部署维护的工作，关注租户权限、异步任务、支付回调和数据状态等风险，结合日志与代码定位问题，跟进修复及发布验证。'),
('b','客户与协同：有长期驻场、跨团队需求转达、现场问题沟通、演示培训经历；曾协调原团队成员恢复遗留系统并完成客户培训收尾。'),
('b','技术基础：Java / Spring Boot、Python / FastAPI、Go、React / Vue3、TypeScript；MySQL、Redis、Kafka；Docker、Kubernetes、Kibana；掌握 AI 应用、RAG 与工具集成，能够与研发讨论实现及异常处理。'),
('h','工作经历')],
[('h','重点交付经历'),
('project','河北有线与广电 IPTV 客户实施'),('meta','上海视扬相关业务及后续协作 ｜ 2015–2018 ｜ 技术开发、现场对接与实施'),
('b','需求与协同：2016–2017 年在河北有线连续驻场半年多，直接对接客户研发负责人，收集并整理现场需求，转为开发事项并协调内部研发处理。'),
('b','现场交付：负责节目数据接口、搜索推荐及手机与电视互动相关开发，参与部署、联调、问题定位、演示和用户培训，持续跟进使用反馈。'),
('b','遗留项目收尾：2018 年原团队解散后，协调两名前同事协助恢复原系统，并赴现场完成培训，承担原客户遗留交付事项。'),
('project','模型 API 平台与 OctRouter 国内外版本交付'),('meta','法至科技 ｜ 2026.09–2026.11 ｜ 主导二次开发、迁移及上线'),
('b','范围与实现：基于 TokenHub 组织商业化功能改造，承担账号、API Key、钱包订单、发票和团队权限的前后端开发，将既有网关扩展为可使用的业务流程。'),
('b','质量与风险：补充支付验签、主动查单、幂等入账及 outbox 通知重试，处理交易和外部服务之间的异常；维护迁移工具、蓝绿发布检查与备份。'),
('b','版本与维护：适配国内外充值规则及部署配置，推动国内版和海外 OctRouter 上线，持续处理登录、权限、支付等问题。'),
('project','一选 招聘 SaaS 迭代与 AI 业务集成'),('meta','法至科技 ｜ 2025.08–2026.11 ｜ 后期全栈迭代及跨系统集成'),
('b','业务落地：接手既有系统，负责后期后端、PC 与移动端迭代；将 JD 匹配、评分证据、风险和背调摘要接入 HR 工作台，处理客户配置差异。'),
('b','多系统联调：对接 OA 审批、日程、会议、邮件与 EHR，处理回调和异步任务的租户上下文；修复 AI 旧对象整体回写覆盖候选人流程状态的问题，限定更新 AI 字段。'),
('project','企业机器人开放平台 独立交付'),('meta','连尚网络 ｜ 2020–2021 年起建设并持续维护'),
('b','面向企业内部通知、活动和告警需求，独立完成需求沟通、最小原型、接口与权限方案、开发和部署；提供机器人账号、统一发送接口和接入管理。'),
('b','针对异常高频调用引起的消息拥堵，补充黑名单及按机器人、部门和时间窗口的频控，与调用方共同排查异常来源并持续维护。'),
('h','补充工程实践'),
('b','跨系统排障：开发 Hire CLI / Skills，把截图、请求时间、部署版本、Kibana 日志和多仓代码关联，沉淀用于招聘、OA、EHR 与会议的排障流程及工具。'),
('b','AI 全栈实践：完成 ChigoTechStation 文档知识库与问答，覆盖资料上传、BGE / Qdrant 索引、检索、PDF 页码引用及异常降级；个人项目采用 Python / FastAPI 与 Vue3，支持 Docker Compose。')]]
# 保留五段任职记录及真实工作头衔。
a=next(i for i,p in enumerate(ps)if tx(p)=='工作经历');e=next(i for i,p in enumerate(ps)if tx(p)=='教育与证书')
for p in ps[a+1:e]:
 t=tx(p)
 if t:PAGES[0].append(('job'if t.startswith(('上海法至','上海连尚','上海图趣','上海视扬','上海德邦'))else'p',t))
PAGES[0]+=[('h','教育与证书')]+[('p',tx(p))for p in ps[e+1:]if tx(p)]
def fill(pattern,value):
 p=deepcopy(pattern)
 for c in list(p):
  if c.tag!=tag('pPr'):p.remove(c)
 r=E.SubElement(p,tag('r'));pr=pattern.find('w:r/w:rPr',NS)
 if pr is not None:r.append(deepcopy(pr))
 t=E.SubElement(r,tag('t'));t.set('{http://www.w3.org/XML/1998/namespace}space','preserve');t.text=value
 return p
sec=deepcopy(body.find('w:sectPr',NS));head=[deepcopy(p)for p in ps[:4]];head[1]=fill(head[1],'求职意向 软件项目经理 ｜ 技术交付方向 ｜ 上海')
head[2]=fill(head[2],'12 年软件研发与业务交付经验 ｜ 软件工程本科')
for c in list(body):body.remove(c)
for p in head:body.append(p)
for i,rows in enumerate(PAGES):
 if i:body.append(deepcopy(patterns['break']))
 for k,t in rows:body.append(fill(patterns[k],('• 'if k=='b'else'')+t))
body.append(sec);parts['word/document.xml']=E.tostring(doc,xml_declaration=True,encoding='UTF-8',standalone=True)
core=E.fromstring(parts['docProps/core.xml'])
for key,value in [('title','廖志高 简历'),('subject','个人简历')]:
 p=core.find('{http://purl.org/dc/elements/1.1/}'+key)
 if p is not None:p.text=value
parts['docProps/core.xml']=E.tostring(core,xml_declaration=True,encoding='UTF-8',standalone=True)
settings=E.fromstring(parts['word/settings.xml']);f=settings.find('w:updateFields',NS)
if f is None:f=E.SubElement(settings,tag('updateFields'))
f.set(tag('val'),'true');parts['word/settings.xml']=E.tostring(settings,xml_declaration=True,encoding='UTF-8',standalone=True)
with zipfile.ZipFile(OUT/(NAME+'.docx'),'w',zipfile.ZIP_DEFLATED)as z:
 for n,b in parts.items():z.writestr(n,b)
md=['# 廖志高','','求职意向 软件项目经理 ｜ 技术交付方向 ｜ 上海','','12 年软件研发与业务交付经验 ｜ 软件工程本科','','13611643209 | ccuzhigao@163.com | github.com/hswzhigao','']
for rows in PAGES:
 for k,t in rows:md.extend([('**'+t+'**')if k=='job'else{'h':'## ','project':'### ','b':'- '}.get(k,'')+t,''])
(OUT/(NAME+'.md')).write_text('\n'.join(md))
with zipfile.ZipFile(REF)as z:changed=[n for n in parts if z.read(n)!=parts[n]]
assert set(changed)<={'word/document.xml','word/settings.xml','docProps/core.xml'}
(OUT/'核验材料/包结构校验.json').write_text(json.dumps({'reference':str(REF),'reference_sha256':hashlib.sha256(REF.read_bytes()).hexdigest(),'changed_parts':changed,'page_characters':[sum(len(t)for _,t in r)for r in PAGES]},ensure_ascii=False,indent=2))
print('Created',NAME,[sum(len(t)for _,t in r)for r in PAGES])
