'use strict';

const $ = (id) => document.getElementById(id);
const fde = document.body.dataset.bank === 'fde';
const key = fde ? 'jobsearch:fde-review:v1' : 'jobsearch:java-ai-review:v1';
const reviewTitle = fde ? 'FDE 专项模拟面试' : 'Java 全栈 + AI';
const labels = {unknown: '不会', review: '需巩固', mastered: '已掌握'};
const views = {bank: '全部题目', mistakes: '错题本', stars: '收藏'};
const sections = fde ? {} : {OA: 'OA 与工程交付', DB: 'MySQL', SP: 'Spring', KF: 'Kafka', RL: 'Redis 与可靠任务', TP: 'Java 线程池', AI: 'AI 评分'};
const interviewOrders = fde ? {
  original: {title: '手册顺序'},
  solution: {title: 'AI 方案与集成优先', modules: ['M2', 'M3', 'M4', 'M1', 'M5', 'M6']},
  delivery: {title: '客户交付场景优先', modules: ['M1', 'M5', 'M4', 'M6', 'M2', 'M3']}
} : {
  original: {title: '原面试顺序'},
  backend: {title: 'Java 后端面试', modules: ['DB', 'SP', 'TP', 'KF', 'RL', 'OA', 'AI']},
  delivery: {title: 'OA 全栈交付面试', modules: ['OA', 'DB', 'SP', 'RL', 'KF', 'TP', 'AI']},
  ai: {title: 'AI 应用开发面试', modules: ['AI', 'RL', 'TP', 'KF', 'SP', 'DB', 'OA']}
};
const answerFields = fde ? [
  ['考察点', 'focus'], ['参考回答', 'reference_answer'], ['易错点', 'pitfalls'],
  ['可能追问', 'follow_up'], ['可关联的既有经历', 'project_anchor']
] : [
  ['当时回答要点', 'user_answer'], ['核心答案', 'correct'],
  ['容易踩坑', 'pitfalls'], ['自测题', 'review']
];

let questions = [];
let byId = new Map();
let groups = new Map();
let tracks = {};
let view = 'bank';
let moduleId = 'all';
let visible = [];
let records = {};
try { records = JSON.parse(localStorage.getItem(key) || '{}') || {}; } catch {}
let interviewOrder = 'original';
try {
  const saved = localStorage.getItem(key + ':order');
  if (Object.hasOwn(interviewOrders, saved)) interviewOrder = saved;
} catch {}

const esc = (value) => String(value).replace(/[&<>"']/g, (ch) =>
  ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[ch]));
const inline = (value) => esc(value).replace(/`([^`]+)`/g, '<code>$1</code>').replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');
const speechText = (value) => value.replace(/`([^`]+)`|\*\*([^*]+)\*\*/g, (_, code, bold) => code || bold);
const moduleOf = (q) => q.module_id || q.id.split('-')[0];
const markOf = (id) => records[id]?.mark || '';
const favorite = (id) => !!records[id]?.star;
const weak = (id) => ['unknown', 'review'].includes(markOf(id));

function notify(message = '') {
  $('notice').textContent = message;
  $('notice').hidden = !message;
}

function save(id, changes) {
  records[id] = {...records[id], ...changes};
  try { localStorage.setItem(key, JSON.stringify(records)); }
  catch { notify('浏览器暂时无法保存进度。本次标记在刷新后可能丢失。'); }
}

function moduleButton(id, title, entries) {
  const reviewed = entries.filter((q) => markOf(q.id)).length;
  const mastered = entries.filter((q) => markOf(q.id) === 'mastered').length;
  return `<button class="module" type="button" data-module="${id}" aria-pressed="${moduleId === id}"
    aria-label="${esc(title)}，已复习 ${reviewed} 题，已掌握 ${mastered} 题，共 ${entries.length} 题">
    <span class="module-label"><span>${esc(title)}</span><span>${reviewed}/${entries.length}</span></span>
    <progress max="${entries.length}" value="${reviewed}" aria-hidden="true"></progress>
  </button>`;
}

function renderProgress() {
  const mastered = questions.filter((q) => markOf(q.id) === 'mastered').length;
  $('progress').textContent = `已掌握 ${mastered} / ${questions.length}`;
  $('mistake-count').textContent = questions.filter((q) => weak(q.id)).length;
  $('star-count').textContent = questions.filter((q) => favorite(q.id)).length;
  $('modules').innerHTML = moduleButton('all', '全部模块', questions) +
    [...groups].map(([id, items]) => moduleButton(id, sections[id] || items[0].section, items)).join('');
}

function searchIndex(question) {
  return Object.values(question).join(' ').normalize('NFKC').toLowerCase();
}

function filtered() {
  const tokens = $('search').value.trim().normalize('NFKC').toLowerCase().split(/\s+/).filter(Boolean);
  const priority = $('priority')?.value;
  const difficulty = $('difficulty')?.value;
  const mastery = $('mastery').value;
  const profile = interviewOrders[interviewOrder];
  const contents = groups.get(moduleId) ||
    (profile.modules ? profile.modules.flatMap((id) => groups.get(id) || []) : questions);
  return contents.filter((q) =>
    (view !== 'mistakes' || weak(q.id)) && (view !== 'stars' || favorite(q.id)) &&
    (!priority || q.priority === priority) && (!difficulty || q.difficulty === difficulty) &&
    (!mastery || (markOf(q.id) || 'unmarked') === mastery) &&
    tokens.every((token) => q.search.includes(token))
  );
}

function card(q, open) {
  const id = esc(q.id);
  const marked = markOf(q.id);
  const starred = favorite(q.id);
  const metadata = fde ? q.module : `优先级${q.priority} · 难度${q.difficulty}`;
  return `<article id="q-${id}" data-id="${id}" class="question-card" aria-labelledby="title-${id}">
    <header>
      <div><p class="eyebrow">${id} · ${esc(metadata)}</p>
        <h3 id="title-${id}">${inline(q.title)}</h3></div>
      <button class="star" type="button" data-action="star" aria-pressed="${starred}" aria-label="${starred ? '取消收藏' : '收藏'} ${id}">${starred ? '★' : '☆'}</button>
    </header>
    ${fde ? '' : `<p class="question-text">${inline(q.question)}</p>`}
    <details ${open ? 'open' : ''}>
      <summary>${fde ? '查看参考回答与追问' : '查看回答与讲解'}</summary>
      <dl class="answer-grid">${answerFields.map(([label, field]) =>
        `<div><dt>${label}</dt><dd>${inline(q[field])}</dd></div>`).join('')}</dl>
    </details>
    <div class="actions" role="group" aria-label="${id} 自测标记">
      ${Object.entries(labels).map(([value, name]) =>
        `<button type="button" data-mark="${value}" aria-pressed="${marked === value}">${name}</button>`).join('')}
      <button type="button" data-action="listen">▶ 从本题连续听</button>
    </div>
  </article>`;
}

function renderQuestions() {
  ReviewGlossary.close();
  const opened = new Set([...$('questions').querySelectorAll('details[open]')].map((details) => details.closest('article').dataset.id));
  visible = filtered();
  $('list-title').textContent = moduleId === 'all' ? views[view] : `${sections[moduleId]} · ${views[view]}`;
  $('count').textContent = `共 ${visible.length} 题`;
  $('listen-view').disabled = !visible.length;
  const empty = view === 'mistakes' ? '没有符合条件的错题。标记为「不会」或「需巩固」的题会出现在这里。' :
    view === 'stars' ? '没有符合条件的收藏。点击题卡右上角的星标即可收藏。' : '没有符合当前条件的题目。';
  $('questions').innerHTML = visible.length ? visible.map((q) => card(q, opened.has(q.id))).join('') :
    `<p class="empty">${empty}</p>`;
  $('questions').querySelectorAll('.answer-grid dd').forEach((answer) => {
    const q = byId.get(answer.closest('[data-id]').dataset.id);
    ReviewGlossary.annotate(answer, moduleOf(q));
  });
}

function renderGlossary() {
  const count = ReviewGlossary.renderIndex($('term-list'), sections, $('term-search').value, moduleId === 'all' ? '' : moduleId);
  $('term-count').textContent = `${moduleId === 'all' ? '全部模块' : sections[moduleId]} · ${count} 个术语`;
}

function renderView() {
  ReviewGlossary.close();
  $('bank-panel').hidden = view === 'materials' || view === 'glossary';
  $('materials-panel').hidden = view !== 'materials';
  $('glossary-panel').hidden = view !== 'glossary';
  document.querySelectorAll('[data-view]').forEach((button) => {
    button.setAttribute('aria-pressed', String(button.dataset.view === view));
  });
  if (view === 'glossary') renderGlossary();
  else if (view !== 'materials') renderQuestions();
}

function renderMaterials(appendices) {
  $('materials-panel').innerHTML = appendices.map((item) =>
    `<article class="materials-card" aria-labelledby="material-${esc(item.id)}"><h2 id="material-${esc(item.id)}">${esc(item.title)}</h2>${item.html}</article>`
  ).join('');
  $('materials-panel').querySelectorAll('pre').forEach((pre) => {
    const wrapper = document.createElement('div');
    wrapper.className = 'code-block';
    pre.before(wrapper);
    const copy = document.createElement('button');
    copy.type = 'button';
    copy.textContent = '复制代码';
    copy.onclick = async () => {
      try {
        await navigator.clipboard.writeText(pre.textContent.trimEnd());
        copy.textContent = '已复制';
      } catch { copy.textContent = '请选中复制'; }
    };
    wrapper.append(pre, copy);
    ReviewGlossary.codeTerms(wrapper, pre.textContent);
  });
}

function chapter(q) {
  const label = `${q.id} · ${q.title}`;
  const text = fde ? [label] : [label, '面试题。' + q.question];
  text.push(...answerFields.map(([heading, field]) => heading + '。' + q[field]));
  return {label, text: text.map(speechText).join('\n')};
}

function selection(entries) {
  const whole = entries.length === questions.length && entries.every((q, i) => q === questions[i]);
  const section = moduleOf(entries[0]);
  const matching = groups.get(section) || [];
  const module = entries.length === matching.length && entries.every((q, i) => q === matching[i]);
  const ready = tracks[whole ? 'all' : module ? section : ''];
  if (ready) return ready;
  return {
    title: `${reviewTitle} · ${whole ? '完整复习' : entries.length + ' 题'}`,
    chapters: entries.map(chapter)
  };
}

function play(selected) {
  if (selected.src) BackgroundAudio.playStatic(selected);
  else void BackgroundAudio.play(selected);
}

function listenFrom(question) {
  const index = visible.indexOf(question);
  if (index < 0) return;
  const selected = selection(visible);
  const current = selected.src && selected.chapters.find((item) => item.id === question.id);
  if (current) BackgroundAudio.playStatic(selected, current.start);
  else play(index === 0 ? selected : selection(visible.slice(index)));
}

$('modules').addEventListener('click', (event) => {
  const button = event.target.closest('[data-module]');
  if (!button) return;
  moduleId = button.dataset.module;
  if (view === 'materials') view = 'bank';
  renderProgress();
  renderView();
  $('modules').querySelector(`[data-module="${moduleId}"]`)?.focus({preventScroll: true});
});

document.querySelector('.tabs').addEventListener('click', (event) => {
  const button = event.target.closest('[data-view]');
  if (!button) return;
  view = button.dataset.view;
  renderView();
});

$('search').addEventListener('input', renderQuestions);
for (const id of ['priority', 'difficulty', 'mastery']) $(id)?.addEventListener('change', renderQuestions);
$('term-search').addEventListener('input', renderGlossary);
$('interview-order').addEventListener('change', (event) => {
  interviewOrder = event.target.value;
  try { localStorage.setItem(key + ':order', interviewOrder); } catch {}
  renderQuestions();
});

$('questions').addEventListener('click', (event) => {
  const button = event.target.closest('button');
  const cardElement = button?.closest('article[data-id]');
  if (!cardElement) return;
  const id = cardElement.dataset.id;
  if (button.dataset.action === 'listen') {
    listenFrom(byId.get(id));
    return;
  }
  const status = button.dataset.mark;
  if (status) save(id, {mark: status === markOf(id) ? '' : status});
  else if (button.dataset.action === 'star') save(id, {star: !favorite(id)});
  else return;
  renderProgress();
  renderQuestions();
  const card = $(`q-${id}`);
  const target = status ? card?.querySelector(`[data-mark="${status}"]`) : card?.querySelector('[data-action="star"]');
  (target || $('list-title')).focus({preventScroll: true});
});

$('listen-all').onclick = () => play(selection(questions));
$('listen-view').onclick = () => { if (visible.length) play(selection(visible)); };
$('listen-podcast')?.addEventListener('click', (event) => {
  if (!window.BackgroundAudio || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
  const link = event.currentTarget;
  const title = $('java-podcast-title').textContent;
  const duration = Number(link.dataset.duration);
  event.preventDefault();
  BackgroundAudio.playStatic({
    id: new URL(link.href).pathname,
    title,
    src: link.href,
    duration,
    chapters: [{label: title, index: 0, start: 0, end: duration}],
  });
});

async function getJson(path) {
  const response = await fetch(path, {credentials: 'same-origin'});
  if (!response.ok) throw Error(`加载失败（HTTP ${response.status}）`);
  return response.json();
}

async function init() {
  const manifest = getJson('audio-manifest.json').catch(() => null);
  const glossary = getJson('glossary.json?v=1').catch(() => null);
  try {
    const [bank, appendices, terms] = await Promise.all([getJson('questions.json'), getJson('materials.json'), glossary]);
    if (terms) {
      ReviewGlossary.load(terms);
      document.querySelector('[data-view="glossary"]').hidden = false;
      $('term-hint').hidden = false;
    }
    if (fde) for (const item of bank.modules) sections[item.id] = item.name;
    questions = bank.questions.map((q) => ({...q, title: q.title || q.question, search: searchIndex(q)}));
    byId = new Map(questions.map((q) => [q.id, q]));
    for (const q of questions) {
      const id = moduleOf(q);
      if (!groups.has(id)) groups.set(id, []);
      groups.get(id).push(q);
    }
    for (const [field, order] of [['priority', ['极高', '高', '中']], ['difficulty', ['低', '中', '中高', '高']]]) {
      for (const value of order) if (questions.some((q) => q[field] === value)) $(field)?.add(new Option(value, value));
    }
    for (const [value, text] of Object.entries({unmarked: '未复习', ...labels})) $('mastery').add(new Option(text, value));
    for (const [id, order] of Object.entries(interviewOrders)) $('interview-order').add(new Option(order.title, id));
    $('interview-order').value = interviewOrder;
    renderMaterials(appendices);
    renderProgress();
    renderView();
    $('workspace').hidden = false;
  } catch {
    notify('题库加载失败，请刷新页面，或下载上方原始文件。');
    return;
  }
  tracks = await manifest || {};
  for (const track of Object.values(tracks)) track.src = new URL(track.src, location.href).href;
  if (!tracks.all) $('audio-hint').textContent = '音频按所选范围生成，开始播放后可切后台。';
  $('listen-all').disabled = false;
  BackgroundAudio.setReader(() => selection($('bank-panel').hidden || !visible.length ? questions : visible));
}

void init();
