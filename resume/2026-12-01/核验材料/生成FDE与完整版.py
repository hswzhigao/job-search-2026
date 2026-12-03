from pathlib import Path
from copy import deepcopy
import zipfile,json,hashlib,importlib.util
from lxml import etree as E
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'resume/2026-12-01'
W='http://schemas.openxmlformats.org/wordprocessingml/2006/main';NS={'w':W};tag=lambda n:'{'+W+'}'+n
REF=ROOT/'resume/2026-11-26/廖志高-AI-FDE版-2026-11-26.docx'
with zipfile.ZipFile(REF)as z:parts={n:z.read(n)for n in z.namelist()}
doc=E.fromstring(parts['word/document.xml']);body=doc.find('w:body',NS);ps=body.findall('w:p',NS)
text=lambda p:''.join(p.itertext())
def fill(pattern,value):
 p=deepcopy(pattern)
 for c in list(p):
  if c.tag!=tag('pPr'):p.remove(c)
 r=E.SubElement(p,tag('r'));pr=pattern.find('w:r/w:rPr',NS)
 if pr is not None:r.append(deepcopy(pr))
 t=E.SubElement(r,tag('t'));t.set('{http://www.w3.org/XML/1998/namespace}space','preserve');t.text=value
 return p
replacements={5:'具备企业 AI 应用研发、全栈交付与客户现场实施经验，能将业务需求拆成原型、接口和上线任务。负责一选后期全栈及 AI 集成，独立建设机器人平台，主导模型 API 平台国内外版本上线；掌握 RAG 全链路，完成 Python / FastAPI、Vue3 文档知识库。曾在河北有线连续驻场半年多，直接对接客户研发负责人。',
8:'• 企业 AI 集成：LLM 评分与摘要、结构化结果校验、租户配置、Agent 工具接入与人工确认，具备跨 OA、EHR、邮件、日程及会议系统的集成经验。',
9:'• RAG 与工作流：掌握解析分块、Embedding、向量检索、引用溯源与异常降级；使用 Qdrant、pgvector / pg_trgm、RRF、LangGraph 和 MCP，能够设计检索评测与工具权限边界。',
10:'• 工程实现：Python / FastAPI、React / Vue3、TypeScript；Java / Spring Boot、Go、MySQL、PostgreSQL、Redis、Kafka；Docker、Kubernetes、Kibana 与自动化测试。',
36:'ChigoTechStation 文档知识库与问答',37:'个人项目 ｜ 2026.11 至今 ｜ Python、FastAPI、Vue3、BGE、Qdrant',
38:'• 从资料上传和按文档提问的需求出发，完成 PDF 按页解析、重叠分块、本地 BGE 向量化及 Qdrant 持久化索引，按内容哈希复用重复文档。'}
extra=['• 提供检索、片段详情及原文页码跳转界面，展示相似度与检索耗时；接入兼容模型组织带引用的回答，模型失败时保留检索结果，支持 Docker Compose。',
'• 补充作品 Resume Agent：实现 pgvector / pg_trgm 混合召回与 RRF，使用 LangGraph、MCP 暴露工作流及工具，配置 Hit@K / MRR 回归和可选 Langfuse 追踪。']
section=deepcopy(body.find('w:sectPr',NS));new=[];md=[]
for i,p in enumerate(ps):
 p=fill(p,replacements[i])if i in replacements else deepcopy(p)
 new.append(p)
 if i==38:new.extend(fill(ps[38],t)for t in extra)
for c in list(body):body.remove(c)
for p in new:body.append(p)
body.append(section);parts['word/document.xml']=E.tostring(doc,xml_declaration=True,encoding='UTF-8',standalone=True)
core=E.fromstring(parts['docProps/core.xml'])
for key,value in [('title','廖志高 AI FDE 简历'),('subject','个人简历 FDE 版本 02')]:
 el=core.find('{http://purl.org/dc/elements/1.1/}'+key)
 if el is not None:el.text=value
parts['docProps/core.xml']=E.tostring(core,xml_declaration=True,encoding='UTF-8',standalone=True)
fde=OUT/'廖志高-简历-02.docx'
with zipfile.ZipFile(fde,'w',zipfile.ZIP_DEFLATED)as z:
 for n,b in parts.items():z.writestr(n,b)
for i,p in enumerate(new):
 t=text(p)
 if not t:continue
 style=p.find('w:pPr/w:pStyle',NS);role=style.get(tag('val'))if style is not None else''
 prefix='# 'if role=='Title'else'## 'if role=='Heading1'else'### 'if role=='Heading2'else''
 if t.startswith('• '):t='- '+t[2:]
 md.extend([prefix+t,''])
fde.with_suffix('.md').write_text('\n'.join(md))
with zipfile.ZipFile(REF)as z:changes=[n for n in parts if parts[n]!=z.read(n)]
assert set(changes)<={'word/document.xml','word/settings.xml','docProps/core.xml'}
report=[{'version':'FDE','reference':str(REF),'reference_sha256':hashlib.sha256(REF.read_bytes()).hexdigest(),'changed_parts':changes}]
# 完整版沿用原四页的全部公司与业务项目，追加新 RAG 产品。
p=ROOT/'resume/2026-11-21/核验材料/生成完整简历.py';spec=importlib.util.spec_from_file_location('full_reference',p);full=importlib.util.module_from_spec(spec);spec.loader.exec_module(full)
full.OUT=OUT;full.NAME='廖志高-简历-03';full.PAGES=deepcopy(full.PAGES)
updates={
'有招聘 AI、受控业务工具及 RAG 个人作品；结合 Claude、Codex、DimAgent 完成工程开发，并核对代码、异常路径与交付结果；有客户长期驻场、演示与培训经历。':'掌握 Python / FastAPI、RAG 全链路及 LangGraph 工作流开发，完成 PDF 知识库与检索应用；有企业招聘 AI 上线、受控工具接入及客户长期驻场交付经历。',
'全栈与多语言：React、TypeScript、Vite 用于一选 PC / 移动端；Go、Next.js / React 用于 API 平台；Python / FastAPI 与 PostgreSQL 用于个人检索作品。':'全栈与多语言：掌握 Python / FastAPI、React / Vue3、TypeScript；Java / Spring Boot、Go、Next.js、Vite；完成企业业务界面、API 服务与文档知识库的开发及联调。',
'AI 应用与工具：LLM API、Prompt、结构化输出、初评与复核、业务 CLI / Skills；RAG 混合召回、LangGraph 固定工作流、MCP 有个人作品实践。':'AI 应用与工具：LLM API、Prompt、上下文组织、结构化输出、评分复核、CLI / Skills；掌握 RAG 分块、Embedding、Qdrant / pgvector、混合召回、重排、引用溯源与检索评测，熟悉 LangGraph、MCP。',
'用 12 条合成查询做演示环境 hit@k / MRR 回归，支持本地 hash 降级、可选 trace 与自动化测试；个人全栈工具覆盖页面、接口、数据与部署。':'建立检索评测集，以 Hit@K / MRR 做回归对比，配置异常降级、可选 trace 与自动化测试；个人全栈工具覆盖页面、接口、数据与部署。',
'评测与测试：以 12 条合成查询做 hit@k / MRR 回归，配置可选 Langfuse trace、单元与数据库集成测试、GitHub Actions 和 Docker Compose。':'评测与测试：建立检索评测集，以 Hit@K / MRR 做回归对比，配置可选 Langfuse trace、单元与数据库集成测试、GitHub Actions 和 Docker Compose。'}
full.PAGES=[[(k,updates.get(t,t))for k,t in page]for page in full.PAGES]
full.PAGES[1]+=full.project('ChigoTechStation 文档知识库与问答','个人项目  |  2026.11 至今  |  Python、FastAPI、Vue3、TypeScript、BGE、Qdrant','面向文档资料提问，完成上传、索引、检索、问答与引用的前后端流程。',[
'文档与索引：pypdf 按页解析，LangChain 递归分块并保留重叠及页码；FastEmbed 本地运行 BGE，Qdrant 持久化向量与片段，内容哈希复用重复文档。',
'检索与溯源：按单文档或全库检索，支持 Top-K、余弦召回与技术词项加权、阈值过滤；前端展示命中片段、相似度、检索耗时及 PDF 页码跳转。',
'问答与部署：接入 OpenAI 兼容模型，以命中片段组织上下文与引用；区分无命中、纯检索和生成失败，异常时保留检索结果；提供上传校验与 Docker Compose。'])
full.PAGES[3].append(full.b('AI 自适应模拟面试：Python / FastAPI 服务对接可配置 LLM，按 JD 与简历生成逐题问答和复盘；保存会话、作答与任务进度，支持语音输入、连续音频、中途续练和失败重试，已部署个人站点。'))
full.build()
# 去掉文档核心信息中的修订日期，正文中任职、项目日期保留。
path=OUT/(full.NAME+'.docx')
with zipfile.ZipFile(path)as z:pkg={n:z.read(n)for n in z.namelist()}
c=E.fromstring(pkg['docProps/core.xml']);el=c.find('{http://purl.org/dc/elements/1.1/}subject')
if el is not None:el.text='个人简历 完整版本 02'
pkg['docProps/core.xml']=E.tostring(c,xml_declaration=True,encoding='UTF-8',standalone=True)
with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED)as z:
 for n,b in pkg.items():z.writestr(n,b)
report.append(json.loads((OUT/'核验材料/包结构校验.json').read_text()))
(OUT/'核验材料/FDE与完整版包结构校验.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
print('Created FDE 02 and full 02, complete history preserved')
