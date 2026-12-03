from pathlib import Path
from copy import deepcopy
import zipfile,hashlib,json,re
from lxml import etree as E
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'resume/2026-12-01';REF=ROOT/'resume/2026-11-26/廖志高-AI应用与Agent开发版-2026-11-26.docx';NAME='廖志高-简历-01'
W='http://schemas.openxmlformats.org/wordprocessingml/2006/main';NS={'w':W};tag=lambda s:'{'+W+'}'+s
# 复用现有文档的段落角色；下列内容也是 Markdown 的唯一来源。
rows=[('h','个人简介'),('p','具备企业 AI 应用、模型 API 平台与前后端交付经验，已在招聘 SaaS 中落地简历匹配、信息提取、异步复核及背调摘要，并主导模型 API 平台二次开发与上线。掌握 Python / FastAPI、React / TypeScript、RAG 全链路及 LangGraph 工作流开发，能够承担 AI 服务、业务工具与现有企业系统的集成。'),
('h','核心技能'),
('b','AI 应用：掌握大模型 API 集成、Prompt Engineering、上下文组织、结构化输出与结果校验，具备文档处理、信息提取、异步评分和摘要生成的项目经验。'),
('b','RAG 知识库：掌握文档解析与清洗分块、Embedding、向量索引、混合检索、RRF 融合、重排序和引用溯源；使用 Qdrant、PostgreSQL / pgvector、pg_trgm 构建检索服务，以 Hit@K / MRR 做检索评测。'),
('b','Agent 与工作流：熟悉 LangGraph 状态与多步骤编排、Function Calling 工具定义与参数校验、MCP 工具接入；能够设计结果回填、异常处理、权限边界及人工确认流程。'),
('b','全栈开发：掌握 Python / FastAPI 与 RESTful API 开发，具备 React / Vue3、TypeScript、Next.js 前端开发与联调经验；长期使用 Java / Spring Boot，具备 Go 项目交付经验。'),
('b','工程与安全：MySQL、PostgreSQL、Redis、Kafka；Linux、Docker、Kubernetes、Git、单元及接口测试、CI/CD、Kibana。具备租户隔离、鉴权与脱敏实践，理解提示词注入、越权和敏感信息泄露的防护要求。'),
('h','AI 应用与 RAG 项目'),('project','ChigoTechStation 文档知识库与问答'),('meta','个人项目 ｜ 2026.11 至今 ｜ Python、FastAPI、Vue3、TypeScript、Qdrant、BGE'),
('p','面向学习与面试资料的 PDF 知识库，实现文档上传、索引、检索、问答与原文引用的前后端流程。'),
('b','文档与向量化：用 pypdf 按页解析，LangChain 按段落递归切分并保留重叠及页码；通过 FastEmbed 本地运行 BGE 模型，使用 Qdrant 保存向量及片段，按内容哈希复用重复上传的文档索引。'),
('b','检索与引用：支持单文档或全库检索、Top-K 调整、余弦召回与技术词项加权、阈值过滤；前端展示命中片段、相似度及检索耗时，引用可跳转 PDF 对应页。'),
('b','问答与工程化：接入 OpenAI 兼容模型，以检索片段组装上下文并要求引用来源；区分无命中、纯检索、生成成功和生成失败状态，模型异常时保留检索结果；提供上传校验、持久化索引与 Docker Compose。'),
('project','一选 多租户招聘 AI 应用'),('meta','法至科技 ｜ 2025.08–2026.11 ｜ Java、Spring Boot、React、TypeScript'),
('b','AI 评估：从 JD 提取匹配项，支持 HR 调整权重，输出逐项分数、理由、匹配证据与缺失信息；实现异步初评、第二遍复核、结构化结果校验和评分日志。'),
('b','文档处理：接入 PDF、Word 与图片简历解析，按租户路由 AI 配置；将第三方通话转写与 HR 自定义背调问题对齐，生成可复核摘要。'),
('b','全栈与集成：负责后期后端、PC 与移动端迭代，联调 OA、日程、会议与 EHR；修复异步评分整体回写覆盖流程状态的问题，限定更新 AI 字段。'),
('break',''),('h','业务工具与工程交付'),('project','Hire CLI 与 Agent 业务工具'),('meta','法至科技 ｜ 2026.06–2026.11 ｜ TypeScript、Skills、招聘 API、Kibana'),
('b','将候选人、职位、面试及 Offer 查询、简历解析和 AI 评分封装为 CLI / Skills，供 Codex、DimAgent 等现有 Agent 调用，与企业业务系统集成。'),
('b','区分环境及读写权限，提供 dry-run、生产写入限制与人工确认，过滤薪酬、证件等敏感字段；结合请求、日志、版本及多仓代码定位问题。'),
('project','大模型 API 开放平台与 OctRouter'),('meta','法至科技 ｜ 2026.09–2026.11 ｜ Go、Next.js、TypeScript、Docker Compose'),
('b','基于开源 TokenHub 主导商业化模块与前后端二次开发，交付登录、API Key、团队权限、模型可见性、钱包及订单，推动国内与海外版上线。'),
('b','将回调验签、主动查单接入同一入账流程，以幂等控制和事务防止重复入账；通过 outbox 异步投递通知并重试，维护迁移工具、蓝绿发布与备份。'),
('project','AI 自适应模拟面试'),('meta','个人项目 ｜ 2026.11 至今 ｜ Python、FastAPI、JavaScript'),
('b','基于 JD 与简历生成逐题问答和复盘，支持可配置 LLM、语音输入及连续音频；持久化会话、作答与任务进度，支持中途续练、失败重试和报告生成，已部署个人站点。'),
('project','Resume Agent 检索与工具编排'),('meta','个人开源项目 ｜ 2026.11 至今 ｜ github.com/hswzhigao/resume-agent-demo'),
('b','以 pgvector 与 pg_trgm 做混合召回和 RRF 融合，支持可选重排；用 LangGraph 编排检索、评分和引用解释，以 MCP 暴露工具，建立 Hit@K / MRR 回归、可选 Langfuse 追踪及数据库集成测试。'),
('h','工作经历')]
with zipfile.ZipFile(REF)as z:parts={n:z.read(n)for n in z.namelist()}
doc=E.fromstring(parts['word/document.xml']);body=doc.find('w:body',NS);paras=body.findall('w:p',NS)
text=lambda n:''.join(n.itertext())
for i in range(40,53):
 kind='h'if i==50 else'job'if i in [40,42,44,46,48]else'p'
 rows.append((kind,text(paras[i])))
patterns={'h':paras[4],'project':paras[11],'meta':paras[12],'p':paras[5],'b':paras[13],'job':paras[40],'break':paras[25]}
def fill(pattern,value):
 node=deepcopy(pattern)
 for c in list(node):
  if c.tag!=tag('pPr'):node.remove(c)
 run=E.SubElement(node,tag('r'));pr=pattern.find('w:r/w:rPr',NS)
 if pr is not None:run.append(deepcopy(pr))
 t=E.SubElement(run,tag('t'));t.set('{http://www.w3.org/XML/1998/namespace}space','preserve');t.text=value
 return node
section=deepcopy(body.find('w:sectPr',NS));head=[deepcopy(p)for p in paras[:4]];head[1]=fill(head[1],'AI 应用开发工程师 ｜ RAG / Agent / 全栈开发 ｜ 上海')
for c in list(body):body.remove(c)
for p in head:body.append(p)
for k,v in rows:body.append(deepcopy(patterns[k])if k=='break'else fill(patterns[k],('• 'if k=='b'else'')+v))
body.append(section);parts['word/document.xml']=E.tostring(doc,xml_declaration=True,encoding='UTF-8',standalone=True)
settings=E.fromstring(parts['word/settings.xml']);f=settings.find('w:updateFields',NS)
if f is None:f=E.SubElement(settings,tag('updateFields'))
f.set(tag('val'),'true');parts['word/settings.xml']=E.tostring(settings,xml_declaration=True,encoding='UTF-8',standalone=True)
core=E.fromstring(parts['docProps/core.xml'])
for key,value in [('title','廖志高 AI应用与RAG开发简历'),('subject','AI应用岗位定向简历 2026年12月1日')]:
 el=core.find('{http://purl.org/dc/elements/1.1/}'+key)
 if el is not None:el.text=value
parts['docProps/core.xml']=E.tostring(core,xml_declaration=True,encoding='UTF-8',standalone=True)
with zipfile.ZipFile(OUT/(NAME+'.docx'),'w',zipfile.ZIP_DEFLATED)as z:
 for n,d in parts.items():z.writestr(n,d)
md=['# 廖志高','','AI 应用开发工程师 ｜ RAG / Agent / 全栈开发 ｜ 上海','','12 年后端开发经验 ｜ 软件工程本科','','13611643209 | ccuzhigao@163.com | github.com/hswzhigao','']
for k,v in rows:
 if k=='break':continue
 md.extend([('**'+v+'**')if k=='job'else{'h':'## ','project':'### ','b':'- '}.get(k,'')+v,''])
(OUT/(NAME+'.md')).write_text('\n'.join(md))
with zipfile.ZipFile(REF)as old:changed=[n for n in parts if old.read(n)!=parts[n]]
assert set(changed)<={'word/document.xml','word/settings.xml','docProps/core.xml'}
(OUT/'核验材料/包结构校验.json').write_text(json.dumps({'reference':str(REF),'sha256':hashlib.sha256(REF.read_bytes()).hexdigest(),'changed_parts':changed,'characters':sum(len(v)for _,v in rows)},ensure_ascii=False,indent=2))
print('Created',NAME,'characters',sum(len(v)for _,v in rows))
