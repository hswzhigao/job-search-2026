from pathlib import Path
from copy import deepcopy
import zipfile,json,hashlib
from lxml import etree as E
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'resume/2026-12-03';REF=ROOT/'resume/2026-12-01/廖志高-简历-01.docx';NAME='廖志高-简历-05'
W='http://schemas.openxmlformats.org/wordprocessingml/2006/main';NS={'w':W};tag=lambda n:'{'+W+'}'+n
PAGES=[[
('h','个人简介'),('p','具备 12 年软件研发经验，掌握 Python / FastAPI 后端开发，完成文档知识库、混合检索及 AI 自适应模拟面试等应用。能够独立实现 API、数据模型、参数与结果校验、模型服务集成、异常处理、测试和部署；具备企业业务系统交付、跨服务集成及线上排障经验。'),
('h','核心技能'),
('b','Python 后端：Python、FastAPI、Uvicorn、Pydantic、SQLAlchemy、httpx；RESTful API、文件上传、输入校验、结构化输出、错误处理及 HTTP 超时与重试。'),
('b','数据与异步：MySQL / PyMySQL、PostgreSQL、Redis；数据库模型与事务、会话持久化、版本冲突控制；asyncio 任务调度、并发限制、内容哈希缓存及任务状态恢复。'),
('b','AI 与检索：LLM API、Prompt、Embedding、Qdrant、pgvector / pg_trgm、混合召回、RRF、可选重排、引用溯源、LangGraph 和 MCP；使用 Hit@K / MRR 做检索回归。'),
('b','测试与部署：pytest、数据库集成测试、GitHub Actions、Linux、Git、Docker Compose、日志排障；具备接口鉴权、数据脱敏及异常降级实践。'),
('b','前后端联调：React / Vue3、TypeScript、JavaScript；能够完成文档上传、检索与问答、任务进度和错误状态等交互，独立推进页面与 Python API 联调。'),
('h','Python 项目经历'),
('project','ChigoTechStation 文档知识库与问答'),('meta','个人项目 ｜ 2026.11 至今 ｜ Python、FastAPI、Pydantic、httpx、Qdrant、FastEmbed、Vue3'),
('b','接口与数据接入：实现 PDF 上传、资料列表、原文件访问和问答 API；校验文件类型、大小、页数与请求参数，按内容哈希识别重复文件并复用索引。'),
('b','解析与检索：用 pypdf 按页提取文本，LangChain 递归分块并保留重叠和页码；本地 BGE 向量化，Qdrant 持久化索引，支持文档过滤、Top-K、技术词项加权与阈值过滤。'),
('b','生成与异常：通过 httpx 接入 OpenAI 兼容模型，以片段组织上下文和引用；区分无命中、纯检索、生成成功及失败状态，模型失败时保留检索结果；Vue3 展示相似度、耗时及 PDF 页码跳转，支持 Docker Compose。'),
('project','Resume Agent 混合检索服务'),('meta','个人开源项目 ｜ 2026.11 至今 ｜ Python、FastAPI、SQLAlchemy、PostgreSQL、LangGraph、MCP'),
('b','实现文档入库、检索及匹配 API；结合 pgvector 向量召回与 pg_trgm 关键词召回，通过 RRF 融合排序，支持可选重排、异常降级与带来源的匹配解释。'),
('b','用 LangGraph 编排查询、检索、评分和解释，通过 MCP 暴露检索及解释工具；对手机号和邮箱打码，配置 Hit@K / MRR 回归、可选 Langfuse 追踪、pytest、数据库集成测试与 CI。'),
('p','项目代码：github.com/hswzhigao/resume-agent-demo')],
[
('h','Python 项目经历 续'),
('project','AI 自适应模拟面试与笔记服务'),('meta','个人项目 ｜ 2026.11 至今 ｜ Python、FastAPI、Pydantic、SQLAlchemy、MySQL、asyncio'),
('b','LLM 服务：基于 JD 与简历生成逐题提问、追问和复盘；封装可配置模型客户端，用 Pydantic 校验模型 JSON 和业务状态，处理返回格式异常、超时及重试。'),
('b','数据与会话：设计会话、作答、轮次及技术笔记模型，通过 SQLAlchemy / MySQL 持久化；以 revision 条件更新识别并发冲突，支持中途续练、失败重试及报告生成。'),
('b','异步任务：使用 asyncio 组织音频合成、并发限制和状态查询，以内容哈希复用缓存；通过 FFmpeg 合并连续 MP3，支持生成任务恢复及 HTTP Range / HEAD 音频访问。'),
('b','部署与验证：配置受保护 API、日志和服务部署，编写接口、状态转换及音频任务测试；前端展示进度和错误反馈，已部署个人站点并持续维护。'),
('h','企业系统交付'),
('b','招聘 AI 与全栈：在一选招聘 SaaS 中交付 JD 匹配、异步复核、结构化证据和背调摘要，负责后期 PC / 移动端迭代，联调 OA、邮件、日程、会议与 EHR。该系统后端为 Java / Spring Boot。'),
('b','平台与可靠性：主导 Go 模型 API 平台商业化二次开发及国内外版本上线，处理支付回调验签、主动查单、幂等入账、事务 outbox、迁移、蓝绿发布与备份。'),
('b','工具与排障：开发 Hire CLI / Skills，封装招聘业务查询和受控写入，提供 dry-run、生产确认及敏感字段过滤；结合 Kibana、请求时间、部署版本和多仓源码定位跨服务问题。'),
('h','工作经历'),
('job','上海法至科技有限公司 ｜ 后端与 AI 应用开发 ｜ 2025.04–2026.11'),
('p','负责招聘 AI 与后期全栈迭代、模型 API 平台商业化改造和业务系统集成，维护招聘工具与企业协同服务。'),
('job','上海连尚网络科技有限公司 ｜ Java 开发 ｜ 2018.08–2025.04'),
('p','建设机器人开放平台及 IM 离线推送，承担会议、问卷与房产业务后端开发、跨系统集成和持续维护。'),
('job','上海图趣信息科技有限公司 ｜ 2018.05–2018.08'),('p','参与新零售数据库、后端接口与部分 React 页面开发。'),
('job','上海视扬信息科技有限公司 ｜ 2015–2018'),('p','参与广电 IPTV 数据接口、客户现场联调及培训；2016–2017 年在河北有线连续驻场半年多。'),
('job','上海德邦物流 ｜ 2014–2015'),('p','参与物流运营系统开发、接口联调与维护。'),
('h','教育与证书'),('p','长春大学 ｜ 软件工程本科 ｜ 2010–2014'),('p','上海市中级职称 工程师 ｜ 2024.11')]]
with zipfile.ZipFile(REF)as z:parts={n:z.read(n)for n in z.namelist()}
doc=E.fromstring(parts['word/document.xml']);body=doc.find('w:body',NS);ps=body.findall('w:p',NS);tx=lambda p:''.join(p.itertext())
patterns={'h':next(p for p in ps if p.find('w:pPr/w:pStyle[@w:val="Heading1"]',NS)is not None),'project':next(p for p in ps if p.find('w:pPr/w:pStyle[@w:val="Heading2"]',NS)is not None),'p':ps[5],'b':next(p for p in ps if tx(p).startswith('• ')),'meta':next(p for p in ps if tx(p).startswith('个人项目 ｜')),'job':next(p for p in ps if tx(p).startswith('上海法至科技有限公司')),'break':next(p for p in ps if p.find('w:r/w:br[@w:type="page"]',NS)is not None)}
def fill(pattern,value):
 p=deepcopy(pattern)
 for c in list(p):
  if c.tag!=tag('pPr'):p.remove(c)
 r=E.SubElement(p,tag('r'));pr=pattern.find('w:r/w:rPr',NS)
 if pr is not None:r.append(deepcopy(pr))
 t=E.SubElement(r,tag('t'));t.set('{http://www.w3.org/XML/1998/namespace}space','preserve');t.text=value
 return p
sec=deepcopy(body.find('w:sectPr',NS));head=[deepcopy(p)for p in ps[:4]];head[1]=fill(head[1],'Python 开发工程师 ｜ 后端服务与 AI 应用 ｜ 上海');head[2]=fill(head[2],'12 年软件研发经验 ｜ 软件工程本科')
for c in list(body):body.remove(c)
for p in head:body.append(p)
for i,rows in enumerate(PAGES):
 if i:body.append(deepcopy(patterns['break']))
 for k,t in rows:body.append(fill(patterns[k],('• 'if k=='b'else'')+t))
body.append(sec);parts['word/document.xml']=E.tostring(doc,xml_declaration=True,encoding='UTF-8',standalone=True)
core=E.fromstring(parts['docProps/core.xml'])
for key,value in [('title','廖志高 简历'),('subject','个人简历')]:
 el=core.find('{http://purl.org/dc/elements/1.1/}'+key)
 if el is not None:el.text=value
parts['docProps/core.xml']=E.tostring(core,xml_declaration=True,encoding='UTF-8',standalone=True)
with zipfile.ZipFile(OUT/(NAME+'.docx'),'w',zipfile.ZIP_DEFLATED)as z:
 for n,b in parts.items():z.writestr(n,b)
md=['# 廖志高','','Python 开发工程师 ｜ 后端服务与 AI 应用 ｜ 上海','','12 年软件研发经验 ｜ 软件工程本科','','13611643209 | ccuzhigao@163.com | github.com/hswzhigao','']
for rows in PAGES:
 for k,t in rows:md.extend([('**'+t+'**')if k=='job'else{'h':'## ','project':'### ','b':'- '}.get(k,'')+t,''])
(OUT/(NAME+'.md')).write_text('\n'.join(md))
with zipfile.ZipFile(REF)as z:changed=[n for n in parts if z.read(n)!=parts[n]]
assert set(changed)<={'word/document.xml','word/settings.xml','docProps/core.xml'}
(OUT/'核验材料/包结构校验.json').write_text(json.dumps({'reference':str(REF),'reference_sha256':hashlib.sha256(REF.read_bytes()).hexdigest(),'changed_parts':changed,'page_characters':[sum(len(t)for _,t in rows)for rows in PAGES]},ensure_ascii=False,indent=2))
print('Created',NAME,[sum(len(t)for _,t in rows)for rows in PAGES])
