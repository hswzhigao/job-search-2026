// Text-only, deterministic checks. Never store the text or send it to a model.
export function checkResume(text) {
  const lines = text.split(/\r?\n/).map(line => line.trim()).filter(Boolean);
  const compact = lines.join('').replace(/\s/g,'');
  const checks = [];
  function check(label, points, pass, issue, tip) {
    checks.push({label, points, pass, issue, tip});
  }
  const dates = /(?:19|20)\d{2}(?:[.年/-](?:0?[1-9]|1[012])月?)?\s*(?:至|到|[-–—~～])\s*(?:至今|现在|present|(?:19|20)\d{2})/i;
  const mobile = /(?:^|\D)1[3-9]\d{9}(?!\d)/;
  const sections = ['工作经历|工作经验|实习经历|职业经历|work experience|employment',
    '项目经验|项目经历|代表项目|个人项目|projects?', '技能|技术栈|专业能力|skills',
    '教育|学历|education', '个人优势|个人简介|自我评价|summary|profile'];
  const sectionCount = sections.filter(pattern => new RegExp(pattern,'i').test(text)).length;
  const outcome = /(?:提升|降低|减少|节省|缩短|覆盖|支持|落地|交付|优化至|增长|提高|节约|服务了|上线|接入|实现|处理|improved|reduced|delivered|served|increased)/i;
  const metric = /\d+(?:\.\d+)?\s*(?:%|％|倍|家|人|个|次|万|天|小时|分钟|秒|毫秒|条|套|ms\b|qps\b|users\b|clients\b)/i;
  check('联系方式',10, /[^\s@]{1,64}@[^\s@]{1,190}\.[a-z]{2,}/i.test(text) || mobile.test(text.replace(/[ -]/g,'')) || /(?:电话|手机|phone|tel)\s*[:：]?\s*\+?[\d ()-]{7,}/i.test(text),
    '未识别到电话或邮箱','单独投递时留一个可联系的渠道。若平台已隐藏联系方式，可忽略。');
  check('岗位方向',10,/求职意向|目标岗位|应聘职位|意向岗位|工程师|开发者|设计师|经理|顾问|分析师|运营|专员|主管|总监|产品负责人|研究员|会计|教师|销售|engineer|developer|designer|manager|analyst/i.test(text),
    '岗位方向不明显','在开头写明目标岗位，再用一句话说明相关经验和擅长解决的问题。');
  check('栏目结构',15,sectionCount>=2,'可识别的栏目不足两个','用独立小标题区分工作经历、项目、技能或教育信息，便于快速浏览。');
  check('经历时间',10,dates.test(text),'未识别到起止时间','给经历补上真实起止年月，例如 2023.05 — 至今。');
  check('个人贡献',15,/(?:负责|独立|推动|带领|主导|设计|实现|开发了|搭建|重构|策划|组织|管理了|参与|built|led|designed|implemented)/i.test(text),
    '个人分工不清晰','挑一段经历，写清自己承担的任务、具体动作和交付物。');
  check('成果描述',15,outcome.test(text),'缺少成果描述','交代最终交付了什么、谁在使用、解决了哪个问题。');
  check('量化证据',10,lines.some(line => outcome.test(line) && metric.test(line)),
    '未识别到带数字的成果','若有可核实的数据，把规模、耗时或前后变化写在同一条经历中。没有数据可写验收结果。');
  check('阅读负担',10,compact.length>=150 && compact.length<=3200 && lines.every(line=>line.length<=220),
    compact.length<150 ? '正文可能提取不完整' : '篇幅或段落偏长',
    compact.length<150 ? '与原件对照，确认项目、工作和教育信息是否已完整提取。' : '检查是否有 PDF 提取时粘连的行。将长段落拆成要点，删掉与目标岗位无关的内容。');
  check('隐私检查',5,!/(?:^|\D)[1-9]\d{5}(?:19|20)\d{9}[\dXx](?!\d)|(?:身份证号|银行卡号|详细住址|家庭住址|护照号码)\s*[:：]?\s*\S{5,}/.test(text),
    '可能包含敏感个人信息','请核对证件号、银行卡号或详细住址，移除不需要公开的内容。上传原件不会随正文修改，请导出修改后的版本。');
  if (!compact) return {score:0,checks:[],issues:[{label:'正文',issue:'还没有正文',points:100,tip:'请粘贴简历或核对文件识别结果。'}]};
  return {score:checks.reduce((sum,c) => sum + (c.pass ? c.points : 0),0),
    checks, issues:checks.filter(c => !c.pass).sort((a,b)=>Number(b.label==='隐私检查')-Number(a.label==='隐私检查'))};
}
