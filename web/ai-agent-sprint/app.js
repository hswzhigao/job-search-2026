import {learningScope} from '../shared/workspace-account.js';

const accountScope = await learningScope();
const $ = (selector) => document.querySelector(selector);
const key = `jobsearch:ai-agent-sprint:v1:${accountScope}`;
const lesson = $('#lesson');
const initial = () => ({
  daily: days.map(() => ({checks: [false, false, false, false], evidence: ''})),
  baseline: {scores: rubric.map(() => null), evidence: ''},
  retest: {scores: rubric.map(() => null), evidence: ''},
  drills: {},
  final: {checks: graduationChecks.map(() => false), evidence: ''},
});

let state = initial();
try {
  const saved = JSON.parse(localStorage.getItem(key));
  if (saved?.daily?.length === days.length && saved.baseline && saved.retest && saved.final) state = saved;
} catch {}

const escapeHTML = (value) => String(value ?? '').replace(/[&<>"']/g, (char) => ({
  '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;',
}[char]));
const checked = (items) => items.filter(Boolean).length;
const hasEvidence = (entry) => Boolean(entry.evidence.trim());
const dailyPass = (entry) => entry.checks[0] && checked(entry.checks) >= 3 && hasEvidence(entry);
const filled = (entry) => entry.scores.every((number) => number !== null);
const total = (entry) => entry.scores.reduce((sum, number) => sum + (number ?? 0), 0);
let current = 0;
let phase = 'study';
let timerId;
let deadline;
let remaining;

function save() {
  try {
    localStorage.setItem(key, JSON.stringify(state));
  } catch {
    $('#storage-info').textContent = '当前浏览器无法保存记录。关闭前请下载 Markdown。';
  }
  updateProgress();
}

function roadmap() {
  const links = days.map((day, i) => `<a href="#day-${i + 1}" data-day="${i}">
    <span>第 ${i + 1} 天</span><b>${day.title}</b><span class="state" data-indicator="${i}"></span>
  </a>`);
  $('#days').innerHTML = links.join('') + '<a href="#final" data-day="final"><span>总验收</span><b>基线与复测</b></a>';
}

function updateProgress() {
  const complete = state.daily.filter(dailyPass).length;
  $('#passed-days').textContent = complete;
  $('#progress').value = complete;
  let next = state.daily.findIndex((item) => !dailyPass(item));
  const jump = $('#continue');
  jump.href = next < 0 ? '#final' : `#day-${next + 1}`;
  jump.textContent = next < 0 ? '进入总验收' : `${complete || state.daily.some(hasEvidence) ? '继续' : '开始'}第 ${next + 1} 天`;
  try {
    localStorage.setItem(`jobsearch:learning-progress:advanced:${accountScope}`, JSON.stringify({completed: complete, resume: jump.hash}));
  } catch {}
  $('#progress-caption').textContent = next < 0 ? '七天均通过。查看结业结果。' : `下一项待验收是第 ${next + 1} 天。`;
  state.daily.forEach((entry, i) => {
    const indicator = $(`[data-indicator="${i}"]`);
    indicator.textContent = dailyPass(entry) ? '通过' : `${checked(entry.checks)}/4`;
    indicator.dataset.pass = dailyPass(entry);
  });

  const status = $('#assessment-status');
  if (current === 'final') {
    const base = state.baseline;
    const post = state.retest;
    const ready = filled(base) && filled(post) && hasEvidence(base) && hasEvidence(post);
    const allSkills = checked(state.final.checks) === graduationChecks.length && hasEvidence(state.final);
    const met = ready && allSkills && total(post) >= 8 && post.scores.every((score) => score > 0);
    $('#baseline-total').textContent = filled(base) ? `${total(base)} / 10` : '待评分';
    $('#retest-total').textContent = filled(post) ? `${total(post)} / 10` : '待评分';
    const diff = total(post) - total(base);
    $('#change-score').textContent = filled(base) && filled(post) ? (diff > 0 ? `+${diff} 分` : `${diff} 分`) : '待对比';
    status.dataset.pass = met;
    status.textContent = met ? '达到本周首轮面试验收线。' : !ready ?
      '先完成两次同题评分，并填写两份证据。' : total(post) < 8 || post.scores.includes(0) ?
      '先补复测为 0 或 1 分的维度，换场景重答，复测至少 8 分且各项至少 1 分。' :
      '请逐项核对四条实战证据，完成或补齐后再验收。';
  } else {
    const entry = state.daily[current];
    status.dataset.pass = dailyPass(entry);
    const nextAction = !entry.checks[0] ? '先完成第 1 项硬指标。' : checked(entry.checks) < 3 ? '至少勾中 3 项。' :
      !hasEvidence(entry) ? '补记可核对的证据。' : '可以进入下一项训练。';
    status.textContent = `${dailyPass(entry) ? '本日通过' : '待验收'} · ${checked(entry.checks)}/4 项。${nextAction}`;
  }
}

function checkboxes(labels, entry, section) {
  return labels.map((title, i) => `<label class="check">
    <input type="checkbox" data-check="${i}" data-section="${section}" ${entry.checks[i] ? 'checked' : ''}>
    <span>${i === 0 && section === 'daily' ? '<strong>必过</strong>　' : ''}${title}</span>
  </label>`).join('');
}

function evidence(section, entry, label, hint) {
  return `<label for="evidence-${section}"><strong>${label}</strong></label>
    <textarea id="evidence-${section}" data-evidence="${section}" rows="3" maxlength="3000" placeholder="${hint}">${escapeHTML(entry.evidence)}</textarea>`;
}

function formatTime(seconds) {
  return `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, '0')}`;
}

function engineeringContent(item, index) {
  const answer = (state.drills || {})[index];
  return `<section class="panel">
    <h3>工程推演</h3>
    <p class="goal"><strong>任务</strong>　${item.spec}</p>
    <dl class="engineering-terms">${item.topics.map(([label, text]) => `<dt>${label}</dt><dd>${text}</dd>`).join('')}</dl>
    <h4>动手步骤</h4>
    <ol>${item.procedure.map((step) => `<li>${step}</li>`).join('')}</ol>
    <p><strong>要交的证据</strong>　${item.artifact}</p>
    <form id="engineering-quiz">
      <fieldset><legend>${item.prompt}</legend>
      ${item.choices.map((choice, i) => `<label class="check"><input type="radio" name="decision" value="${i}" required ${answer === i ? 'checked' : ''}><span>${choice}</span></label>`).join('')}
      </fieldset>
      <button class="plain-button" type="submit">查看推演解析</button>
    </form>
    <p class="status" id="engineering-result" role="status" ${answer === undefined ? 'hidden' : ''} data-pass="${answer === item.correct}">${answer === undefined ? '' : (answer === item.correct ? '判断正确。' : '再检查一次工程约束。') + item.reason}</p>
    <div class="lesson-actions"><button class="plain-button" data-phase="check" type="button">去闭卷验收 →</button>${index === 2 ? '<a href="../java-learning/#jmm">配套 Java 并发实验 →</a>' : ''}</div>
  </section>`;
}

function guideContent(guide, item) {
  return `<section class="panel guide" aria-labelledby="guide-title">
    <h3 id="guide-title">跟学资料</h3>
    <p>${guide.intro}</p>
    <p class="goal"><strong>工程目标</strong>　${item.goal}</p>
    <details id="guide-body" open><summary>讲解、口述示范和提词卡</summary>
    ${guide.lessons.map((item) => `<article class="guide-lesson">
      <h4>${item.title}</h4>
      <div class="guide-explain">${item.explain.map((line) => `<p>${line}</p>`).join('')}</div>
      ${item.flow ? `<p class="guide-flow">${item.flow}</p>` : ''}
      <div class="spoken-example">
        <h5>口述示范</h5>
        ${item.example.map((line) => `<p>${line}</p>`).join('')}
      </div>
      <h5>复述提词卡</h5>
      <ul>${item.cues.map((line) => `<li>${line}</li>`).join('')}</ul>
      ${item.answer ? `<details><summary>展开追问示范</summary><p>${item.answer}</p></details>` : ''}
    </article>`).join('')}
    <h4>照着练一遍</h4>
    <ol>${guide.imitate.map((line) => `<li>${line}</li>`).join('')}</ol>
    <button type="button" id="start-recall" class="plain-button">合上示范，开始复述</button>
    </details>
    <button type="button" data-phase="lab" class="plain-button">打开工程推演 →</button>
  </section>`;
}

function lessonContent(day, i) {
  const entry = state.daily[i];
  const next = i === days.length - 1 ? ['#final', '总验收 →'] : [`#day-${i + 2}`, `第 ${i + 2} 天 →`];
  const tabs = [['study', '课文与示范'], ['lab', '工程推演'], ['check', '闭卷验收']];
  return `<section class="panel">
    <p class="lesson-kicker">第 ${i + 1} 天 · ${day.topic} · ${day.time} 分钟</p>
    <h2>${day.title}</h2>
    <p class="goal"><strong>今日产出</strong>　${day.outcome}</p>
    ${i === 0 ? '<p class="muted">想比较一周进步，先留一段 90 秒基线，再看下方样例。</p>' : ''}
    ${i === 0 || i === 6 ? '<p><a href="#final">打开同题评分表 →</a></p>' : ''}
    <nav class="sprint-tabs" aria-label="本课训练阶段">
      ${tabs.map(([id, label]) => `<button type="button" data-phase="${id}" aria-pressed="${id === phase}">${label}</button>`).join('')}
    </nav>
  </section>
  <div id="phase-study" ${phase !== 'study' ? 'hidden' : ''}>
  ${guideContent(guides[i], engineering[i])}
  <section class="panel">
    <h3>按步骤练习</h3>
    <ol class="steps">${day.steps.map(([mins, title, detail]) => `<li><span class="step-time">${mins} 分钟</span><div><strong>${title}</strong><p>${detail}</p></div></li>`).join('')}</ol>
    ${i === 5 ? '<p><a href="../mock-interview/">打开模拟面试 →</a></p>' : ''}
  </section></div>
  <div id="phase-lab" ${phase !== 'lab' ? 'hidden' : ''}>${engineeringContent(engineering[i], i)}</div>
  <div id="phase-check" ${phase !== 'check' ? 'hidden' : ''}><section class="panel">
    <h3 id="recall-title" tabindex="-1">闭卷验收</h3>
    <p class="muted">看完前面的示范后，合上讲解独立作答，再对照参考要点。</p>
    <p class="prompt">${day.prompt}</p>
    <ul>${day.follow.map((line) => `<li>${line}</li>`).join('')}</ul>
    <div class="timer">
      <output id="timer-readout" aria-live="off" aria-label="剩余时间">${formatTime(day.timer)}</output>
      <button class="plain-button" type="button" id="timer-start">开始计时</button>
      <button class="plain-button" type="button" id="timer-reset">重置</button>
      <span id="timer-status" role="status"></span>
    </div>
    <details><summary>展开参考要点</summary><p>${day.reference}</p></details>
    <fieldset><legend>逐项核对</legend>
      <p class="muted">第 1 项必过。勾中至少 3 项并留下可核对证据即通过。</p>
      ${checkboxes(day.checks, entry, 'daily')}
    </fieldset>
    ${evidence('daily', entry, '验收证据', day.proof)}
    <p class="status" id="assessment-status" role="status"></p>
    <details><summary>卡住后的补练</summary><p>${day.retry} 建议第二天开练前闭卷复测一遍。</p></details>
  </section></div>
  <nav class="footnav" aria-label="相邻练习">
    ${i > 0 ? `<a href="#day-${i}">← 第 ${i} 天</a>` : '<span></span>'}
    <a href="${next[0]}">${next[1]}</a>
  </nav>`;
}

function rating(kind, i) {
  const currentScore = state[kind].scores[i];
  const label = kind === 'baseline' ? '第 1 天' : '第 7 天';
  return `<label>${label}<select data-score="${kind}" data-index="${i}" aria-label="${label} · ${rubric[i][0]}">
    <option value="">待评分</option>
    ${['0 · 未讲出或明显有误', '1 · 部分正确', '2 · 完整且可验证'].map((name, n) => `<option value="${n}" ${currentScore === n ? 'selected' : ''}>${name}</option>`).join('')}
  </select></label>`;
}

function finalContent() {
  const tabs = [['study', '课文与示范'], ['lab', '工程推演'], ['check', '闭卷验收']];
  return `<section class="panel">
    <p class="lesson-kicker">第 1 天留基线 · 第 7 天同题复测</p>
    <h2>总验收</h2>
    <p>两次都闭卷，先答 90 秒，再用 60 秒回答同一追问。按下表独立评分，填完第 7 天再回看第一次记录。</p>
    <p class="prompt">${anchorQuestion}</p>
    <p>固定追问：如果同义词几乎没有关键词重合，同时向量检索超时，你如何给用户输出，并验证这一策略？</p>
    <p class="muted">每项给 0–2 分。命中下方整条标准，且能举例或给可查证据，给 2 分。只讲到一部分给 1 分。漏答或关键判断错误给 0 分。</p>
    ${rubric.map(([label, criterion], i) => `<div class="score-grid">
      <div><strong>${label}</strong><span class="muted">${criterion}</span></div>${rating('baseline', i)}${rating('retest', i)}
    </div>`).join('')}
    <div class="score-summary" aria-live="polite">
      <span>基线 <output id="baseline-total"></output></span>
      <span>复测 <output id="retest-total"></output></span>
      <span>变化 <output id="change-score"></output></span>
    </div>
    ${evidence('baseline', state.baseline, '第 1 天证据', '记下录音位置或答题要点，以及最卡的一轮。')}
    ${evidence('retest', state.retest, '第 7 天证据', '记下复测录音位置、具体改进和仍需补的点。')}
  </section>
  <section class="panel">
    <h3>实战门槛</h3>
    <p>两次同题均有评分和证据，第 7 天至少 8/10 且没有 0 分项，再完成以下四条实战验收并留证据。</p>
    <fieldset><legend>实战证据</legend>${checkboxes(graduationChecks, state.final, 'final')}</fieldset>
    ${evidence('final', state.final, '项目与实战记录', '记下项目卡、场景题时间、陌生追问和可复跑结果的位置。')}
    <p class="status" id="assessment-status" role="status"></p>
    <div class="footnav"><a href="#day-7">← 返回第 7 天</a><button type="button" class="plain-button" data-export>下载训练记录</button></div>
  </section>`;
}

function render() {
  clearInterval(timerId);
  deadline = null;
  const hash = location.hash.slice(1);
  const index = /^day-([1-7])$/.exec(hash);
  current = hash === 'final' ? 'final' : index ? Number(index[1]) - 1 : 0;
  phase = 'study';
  remaining = current === 'final' ? null : days[current].timer;
  lesson.innerHTML = current === 'final' ? finalContent() : lessonContent(days[current], current);
  $('#days').querySelectorAll('[data-day]').forEach((link) => {
    if (link.dataset.day === String(current)) link.setAttribute('aria-current', 'page');
    else link.removeAttribute('aria-current');
  });
  updateProgress();
}

function timerTick() {
  if (!deadline) return;
  remaining = Math.max(0, Math.ceil((deadline - Date.now()) / 1000));
  $('#timer-readout').textContent = formatTime(remaining);
  if (remaining) return;
  clearInterval(timerId);
  deadline = null;
  $('#timer-start').textContent = '再计一次';
  $('#timer-status').textContent = '时间到，请对照验收项。';
}

function toggleTimer() {
  const button = $('#timer-start');
  if (deadline) {
    timerTick();
    if (!deadline) return;
    clearInterval(timerId);
    deadline = null;
    button.textContent = '继续计时';
    $('#timer-status').textContent = '已暂停。';
    return;
  }
  if (!remaining) remaining = days[current].timer;
  $('#timer-readout').textContent = formatTime(remaining);
  deadline = Date.now() + remaining * 1000;
  button.textContent = '暂停';
  $('#timer-status').textContent = '计时中。';
  timerId = setInterval(timerTick, 200);
}

function resetTimer() {
  clearInterval(timerId);
  deadline = null;
  remaining = days[current].timer;
  $('#timer-readout').textContent = formatTime(remaining);
  $('#timer-start').textContent = '开始计时';
  $('#timer-status').textContent = '';
}

function download() {
  const mark = (done) => done ? '[x]' : '[ ]';
  const lines = ['# AI 应用与 Agent · 七天面试训练', '', `通过 ${state.daily.filter(dailyPass).length} / 7 天`];
  days.forEach((day, i) => {
    const entry = state.daily[i];
    lines.push('', `## 第 ${i + 1} 天 ${day.title}`, '', dailyPass(entry) ? '已通过' : '待验收', '',
      ...day.checks.map((label, j) => `- ${mark(entry.checks[j])} ${label}`), '', entry.evidence || '暂无证据');
  });
  for (const [name, entry] of [['第 1 天基线', state.baseline], ['第 7 天复测', state.retest]]) {
    lines.push('', `## ${name}`, '', filled(entry) ? `总分 ${total(entry)} / 10` : '待评分', '',
      ...rubric.map(([label], i) => `- ${label}：${entry.scores[i] ?? '待评分'}`), '', entry.evidence || '暂无证据');
  }
  lines.push('', '## 实战验收', '',
    ...graduationChecks.map((label, i) => `- ${mark(state.final.checks[i])} ${label}`),
    '', state.final.evidence || '暂无证据');
  const url = URL.createObjectURL(new Blob([lines.join('\n') + '\n'], {type: 'text/markdown;charset=utf-8'}));
  const link = document.createElement('a');
  link.href = url;
  link.download = 'AI-Agent-七天训练记录.md';
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

lesson.addEventListener('input', ({target}) => {
  if (!target.dataset.evidence) return;
  const entry = target.dataset.evidence === 'daily' ? state.daily[current] : state[target.dataset.evidence];
  entry.evidence = target.value;
  save();
});

lesson.addEventListener('change', ({target}) => {
  if (target.dataset.check !== undefined) {
    const entry = target.dataset.section === 'daily' ? state.daily[current] : state.final;
    entry.checks[Number(target.dataset.check)] = target.checked;
    save();
  }
  if (target.dataset.score) {
    state[target.dataset.score].scores[Number(target.dataset.index)] = target.value === '' ? null : Number(target.value);
    save();
  }
});

function showPhase(next) {
  phase = next;
  for (const id of ['study', 'lab', 'check']) {
    $(`#phase-${id}`).hidden = id !== phase;
    $(`.sprint-tabs [data-phase="${id}"]`).setAttribute('aria-pressed', id === phase);
  }
  const heading = $(`#phase-${phase} h3`);
  heading.tabIndex = -1;
  heading.focus();
}

lesson.addEventListener('submit', (event) => {
  if (event.target.id !== 'engineering-quiz') return;
  event.preventDefault();
  const value = new FormData(event.target).get('decision');
  if (value === null) return;
  const item = engineering[current];
  const answer = Number(value);
  state.drills ??= {};
  state.drills[current] = answer;
  save();
  const result = $('#engineering-result');
  result.hidden = false;
  result.dataset.pass = answer === item.correct;
  result.textContent = (answer === item.correct ? '判断正确。' : '再检查一次工程约束。') + item.reason;
});

lesson.addEventListener('click', ({target}) => {
  const next = target.closest('button')?.dataset.phase;
  if (next) showPhase(next);
  if (target.id === 'start-recall') {
    $('#guide-body').open = false;
    showPhase('check');
  }
  if (target.id === 'timer-start') toggleTimer();
  if (target.id === 'timer-reset') resetTimer();
  if (target.matches('[data-export]')) download();
});

$('#export').addEventListener('click', download);
window.addEventListener('hashchange', () => {
  render();
  lesson.focus({preventScroll: true});
  lesson.scrollIntoView({block: 'start'});
});
roadmap();
render();
if (location.hash) requestAnimationFrame(() => lesson.scrollIntoView({block: 'start'}));

import {attachWorkspaceListening} from '../shared/workspace-listening.js';
void attachWorkspaceListening(accountScope, () => [{
  label: lesson.querySelector('h2')?.innerText || document.title,
  section: lesson.querySelector('#phase-study:not([hidden])') || lesson,
}]).catch(console.error);
