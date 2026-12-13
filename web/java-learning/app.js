import {attachWorkspaceListening} from '../shared/workspace-listening.js?v=3';
import {learningScope} from '../shared/workspace-account.js';

const accountScope = await learningScope();
const $ = (selector) => document.querySelector(selector);
const chapter = $('#chapter');
const storageKey = `jobsearch:java-learning:v1:${accountScope}`;
const esc = (value) => String(value ?? '').replace(/[&<>"']/g, (c) => ({
  '&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;',
}[c]));

let records = {};
try { records = JSON.parse(localStorage.getItem(storageKey)) || {}; } catch {}
let selected = 0;
let phase = 'study';
const phases = [['study','机制与故障'],['lab','动手实验'],['check','闭卷自测']];
const status = (id) => records[id] || {choice:null, evidence:'', judged:false};
const isPassed = (course) => {
  const result = status(course.id);
  return result.judged && result.choice === course.correct && Boolean(result.evidence.trim());
};

function save() {
  try { localStorage.setItem(storageKey, JSON.stringify(records)); }
  catch { $('#save-note').textContent = '当前浏览器无法保留记录。'; }
  progress();
}

function progress() {
  const count = modules.filter(isPassed).length;
  $('#passed').textContent = count;
  $('#progress').value = count;
  const next = modules.find((course) => !isPassed(course)) || modules[0];
  $('#continue').href = `#${next.id}`;
  try {
    localStorage.setItem(`jobsearch:learning-progress:java:${accountScope}`, JSON.stringify({completed: count, resume: '#' + next.id}));
  } catch {}
  $('#continue').textContent = count === modules.length ? '复习 · ' + next.title : (count ? '继续 · ' : '开始 · ') + next.title;
  const track = modules[selected].track;
  $('#tracks').innerHTML = tracks.map((item) => {
    const group = modules.filter((course) => course.track === item.id);
    const next = group.find((course) => !isPassed(course)) || group[0];
    return `<a href="#${next.id}" data-current="${track === item.id}"><strong>${item.name}</strong>
      <p>${item.text} · ${group.filter(isPassed).length}/${group.length} 课</p></a>`;
  }).join('');
  renderCatalog();
}

function renderCatalog() {
  const query = $('#find').value.trim().toLowerCase();
  const result = modules.filter((course) => [course.title, course.objective, course.scenario].join(' ').toLowerCase().includes(query));
  $('#catalog').innerHTML = result.map((course) => `<a href="#${course.id}" ${course === modules[selected] ? 'aria-current="page"' : ''}>
    ${course.title}${isPassed(course) ? '<span>已通过</span>' : ''}</a>`).join('') || '<p>没有匹配课题。</p>';
}

function listenButton(key, label) {
  return `<button class="lesson-listen" type="button" data-listen="${key}">▶ ${label}</button>`;
}

function listeningItem(key, course) {
  if (key.startsWith('concept-')) return course.concepts[Number(key.slice(8))];
  return {
    scenario:['线上故障',course.scenario],
    lab:['实验步骤',course.lab.join('。')],
    question:['自测题',[course.question,...course.choices.map((choice,index) => `${'ABC'[index]}，${choice}`)].join('。')],
    answer:['自测解析',course.answer],
    follow:['进阶追问',course.follow],
  }[key];
}

function studyPanel(course) {
  return `<h3>按机制理解</h3>
    ${course.concepts.map(([title, note], index) => `<section class="mechanism"><h4>${title}</h4><p>${note}</p>${listenButton('concept-' + index,'播放知识点')}</section>`).join('')}
    <div class="scenario"><strong>线上故障</strong><p>${course.scenario}</p>${listenButton('scenario','播放案例')}</div>
    ${course.source ? `<p><a href="${course.source[1]}">${course.source[0]}</a></p>` : ''}
    <div class="actions"><button type="button" data-phase="lab">开始实验 →</button></div>`;
}

function labPanel(course, result) {
  return `<h3>按步骤验证</h3>
    ${course.file ? `<details class="lab-example" open><summary>本课 Java 实验（JDK 17+）</summary>
      <p>下载源码，在文件所在目录用 JDK 的单文件运行方式执行。</p>
      <pre><code>java ${course.file}</code></pre><a href="labs/${course.file}" download>下载 ${course.file}</a></details>` : ''}
    <ol>${course.lab.map((line) => `<li>${line}</li>`).join('')}</ol>
    ${listenButton('lab','播放实验步骤')}
    <label for="lab-notes"><strong>实验记录</strong></label><p class="muted">${course.proof}</p>
    <textarea id="lab-notes" rows="5" maxlength="4000" placeholder="记下测试输入、预期、实际结果和你如何证明结论。">${esc(result.evidence)}</textarea>
    <div class="actions"><button type="button" data-phase="check">开始闭卷自测 →</button></div>`;
}

function checkPanel(course, result) {
  return `<h3>闭卷检验</h3>
    <form id="quiz"><fieldset><legend>${course.question}</legend>
    ${course.choices.map((choice, i) => `<label class="choice"><input type="radio" name="choice" value="${i}" ${result.choice === i ? 'checked' : ''} required>${choice}</label>`).join('')}
    </fieldset><div class="actions">${listenButton('question','播放题目')}<button type="submit">提交并看解析</button></div></form>
    ${result.judged ? `<div class="feedback" role="status" data-pass="${result.choice === course.correct}">
      <strong>${result.choice === course.correct ? '回答正确' : '再推演一次'}</strong>　${course.answer}
      <p>${isPassed(course) ? '本课通过。' : '答对并提交实验记录后通过。'}</p>${listenButton('answer','播放解析')}</div>` : ''}
    <div class="scenario"><strong>进阶追问</strong><p>${course.follow}</p>${listenButton('follow','播放追问')} <a href="../mock-interview/">去模拟面试练口述 →</a></div>`;
}

function renderChapter() {
  const course = modules[selected];
  const track = tracks.find((item) => item.id === course.track);
  const result = status(course.id);
  const content = {study:studyPanel, lab:labPanel, check:checkPanel};
  chapter.innerHTML = `<p class="muted">${track.name} · ${course.time} 分钟</p>
    <h2>${course.title}</h2><p>${course.objective}</p>
    <nav class="lesson-nav" aria-label="本课步骤">${phases.map(([id,name]) => `<button type="button" data-phase="${id}" aria-pressed="${id === phase}">${name}</button>`).join('')}</nav>
    <div id="chapter-content" tabindex="-1">${content[phase](course,result)}</div>
    <nav class="chapter-footer" aria-label="相邻课程">
      ${selected ? `<a href="#${modules[selected-1].id}">← 上一课</a>` : '<span></span>'}
      ${selected < modules.length-1 ? `<a href="#${modules[selected+1].id}">下一课 →</a>` : '<a href="../ai-agent-sprint/">继续 Agent 架构实战 →</a>'}
    </nav>`;
}

function route() {
  const index = modules.findIndex((course) => course.id === location.hash.slice(1));
  selected = index < 0 ? 0 : index;
  phase = 'study';
  renderChapter();
  progress();
}

chapter.addEventListener('click', async ({target}) => {
  const key = target.closest('button')?.dataset.listen;
  if (key) {
    const [label,text] = listeningItem(key,modules[selected]);
    const player = await javaPlayer;
    if (player) void player.playSelection({title:label,chapters:[{label,text}]});
    return;
  }
  const next = target.closest('button')?.dataset.phase;
  if (!next) return;
  phase = next;
  renderChapter();
  $('#chapter-content').focus();
});
chapter.addEventListener('input', ({target}) => {
  if (target.id !== 'lab-notes') return;
  const id = modules[selected].id;
  records[id] = {...status(id), evidence:target.value};
  save();
});
chapter.addEventListener('change', ({target}) => {
  if (target.name !== 'choice') return;
  const id = modules[selected].id;
  records[id] = {...status(id), choice:Number(target.value), judged:false};
  chapter.querySelector('.feedback')?.remove();
  save();
});
chapter.addEventListener('submit', (event) => {
  if (event.target.id !== 'quiz') return;
  event.preventDefault();
  const id = modules[selected].id;
  records[id] = {...status(id), judged:true};
  save();
  renderChapter();
  $('#chapter-content').focus();
});
$('#find').addEventListener('input', renderCatalog);
window.addEventListener('hashchange', () => {
  route();
  chapter.focus();
});
route();
if (location.hash) requestAnimationFrame(() => chapter.scrollIntoView({block: 'start'}));

const javaPlayer = attachWorkspaceListening(accountScope, () => [{
  label: chapter.querySelector('h2')?.innerText || document.title,
  section: chapter.querySelector('#chapter-content:not([hidden])') || chapter,
}]).catch(() => {
  $('#save-note').textContent = '播放器加载失败，请刷新页面后重试。';
});
