const all = selector => [...document.querySelectorAll(selector)];
const one = selector => document.querySelector(selector);
const tabs = all('.switches button');
let current = 0;

function choose(buttons, show) {
  function select(index) {
    buttons.forEach((button, i) => button.setAttribute('aria-pressed', String(i === index)));
    show(index);
  }
  buttons.forEach((button, i) => button.onclick = () => select(i));
  return select;
}

const step = choose(tabs, index => {
  current = index;
  all('.sheet section').forEach((panel, i) => panel.hidden = i !== index);
  one('#next').textContent = ['下一步 · 简历改写 →','下一步 · 模拟面试 →','重新看岗位匹配 ↺'][index];
});
one('#next').onclick = () => step((current + 1) % tabs.length);

choose(all('.options button'), index => {
  all('mark').forEach((mark, i) => mark.classList.toggle('active',i === index));
  const result = one('.finding');
  result.classList.toggle('gap', index === 2);
  result.textContent = [
    '有证据 · 写明了去重依据，也说明了要避免的重复操作。',
    '有证据 · 有热点预热实践，未提供命中率或耗时数据。',
    '证据不足 · 负责一个服务，不能据此推断带过团队。',
  ][index];
})(0);

const accept = one('.sheet input');
accept.onchange = () => {
  one('#merged').textContent = accept.checked
    ? '改写后 · 在订单服务中按订单号去重，避免 Kafka 重试导致重复发券。'
    : one('.sheet section:nth-child(2) .excerpt').textContent;
};
accept.onchange();
choose(all('.answers button'), index => {
  one('#follow').hidden = false;
  one('#follow').textContent = index === 0
    ? '追问 · 如果两个请求都在写入前查到“未发券”，你会把并发控制放在哪里？'
    : '追问 · 唯一约束能防止重复写入。如果写入成功后调用发券服务超时，如何核实结果并安全重试？';
});

one('#print').onclick = () => window.print();
one('#copy').onclick = async event => {
  const button = event.currentTarget;
  const role = new URL(location.href).searchParams.get('role');
  const url = location.origin + '/about/' + (roles.some(b => b.dataset.key === role) ? '?role=' + role : '');
  try {
    await navigator.clipboard.writeText(url);
    button.textContent = '作品链接已复制';
  } catch {
    window.prompt('复制作品链接', url);
  }
};
const entry = {'/demo/':'demo','/architecture/':'engineering'}[location.pathname];
if (entry && !location.hash) document.getElementById(entry).scrollIntoView();

const roles = all('.rolebar button');
const route = new URL(location.href);
const initial = roles.findIndex(button => button.dataset.key === route.searchParams.get('role'));
const summaries = [
  '我在连尚网络和原团队独立后的法至科技连续工作了 8 年多。用 Java 和 Spring Boot 建设企业 IM 与多租户招聘系统，处理过 设备事件乱序、JVM 内存泄漏和异步任务覆盖业务状态等问题。',
  '我在企业招聘系统里做过简历初筛、异步评分和 Agent 工具。个人作品「求职研习」用 Python、FastAPI 和 LangGraph 组织检索、评分与引用校验，下面可以体验并查看源码。',
  '我负责过多租户招聘系统的 Java 后端和 React 前端，也主导过 Go 与 Next.js 模型平台的商业化改造，从支付、钱包到数据迁移和发布。这里可以直接体验我用 Vue 和 FastAPI 开发的求职工作台。',
];
function showCase(index) {
  one('.intro p').textContent = summaries[index];
  all('.story').forEach((item,i) => item.hidden = i !== index);
  roles.forEach((button,i) => button.setAttribute('aria-pressed', String(i === index)));
  one('.intro h2').textContent = ['Java 高级后端工程师','AI 应用开发工程师','全栈开发工程师'][index];
}
if (initial >= 0) showCase(initial);
roles.forEach((button,index) => button.onclick = () => {
  showCase(index);
  const url = new URL(location.href);
  url.searchParams.set('role',button.dataset.key);
  history.replaceState(null,'',url);
});
one('.story:last-child a').onclick = () => step(1);
