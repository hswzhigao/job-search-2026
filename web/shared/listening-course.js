'use strict';

const player = window.BackgroundAudio;
const jump = document.getElementById('chapter-jump');
const list = document.getElementById('lessons');
const all = document.getElementById('listen-all');
const notice = document.getElementById('notice');
const launcher = document.getElementById('bg-launch');
const clock = (seconds) => {
  const whole = Math.round(seconds);
  return Math.floor(whole / 60) + ':' + String(whole % 60).padStart(2, '0');
};
const course = document.body.dataset.course;

if (launcher) launcher.hidden = true;

function node(tag, text, className) {
  const el = document.createElement(tag);
  if (text) el.textContent = text;
  if (className) el.className = className;
  return el;
}

async function getJson(path) {
  const res = await fetch(path, {credentials: 'same-origin'});
  if (!res.ok) throw Error('资源加载失败');
  return res.json();
}

function play(track, start) {
  player.playStatic({...track, src: new URL(track.src, location.href).href}, start);
}

function listenButton(label, track, start, accessibleLabel = label) {
  const button = node('button', label, 'listen-lesson');
  button.type = 'button';
  button.setAttribute('aria-label', accessibleLabel);
  button.onclick = () => play(track, start);
  return button;
}

function continueButton(track, id, label, accessibleLabel = label) {
  const chapter = player && track?.chapters.find((item) => item.id === id);
  return chapter ? listenButton(label, track, chapter.start, accessibleLabel) : null;
}

function openFromHash() {
  const id = location.hash.slice(1);
  const target = document.getElementById(id);
  if (target?.classList.contains('lesson')) {
    target.querySelector('details').open = true;
    target.scrollIntoView({block: 'start'});
  } else if (['plan', 'agent-engineering', 'learning-roadmap'].includes(id) && target && !target.hidden) {
    target.scrollIntoView({block: 'start'});
  }
}

function answerDetails(title, html, className, action) {
  const details = node('details', '', className);
  const body = node('div', '', 'answer-copy');
  body.innerHTML = html;
  details.append(node('summary', title), body);
  if (action) body.before(action);
  return details;
}

function renderRoadmap(roadmap, full) {
  const section = document.getElementById('learning-roadmap');
  if (!roadmap || !section) return;
  const header = node('header', '', 'answer-head');
  const heading = node('h2', roadmap.title);
  heading.id = 'roadmap-title';
  header.append(heading);
  const overview = continueButton(full, 'roadmap', '▶ 从学习路线开始听');
  if (overview) header.append(overview);
  const intro = node('div', '', 'answer-copy');
  intro.innerHTML = roadmap.intro;
  const steps = node('div', '', 'answer-layers roadmap-steps');
  roadmap.steps.forEach((step, index) => {
    const action = continueButton(full, 'roadmap-' + (index + 1), '▶ 从本步连续听', '从学习路线第 ' + (index + 1) + ' 步连续听');
    steps.append(answerDetails(step.title, step.html, 'answer-layer', action));
  });
  section.append(header, intro, steps);
  section.hidden = false;
}

function renderInterviewAnswer(answer, track, full) {
  const section = document.getElementById('agent-engineering');
  if (!answer || !section) return;
  const header = node('header', '', 'answer-head');
  const heading = node('h2', answer.title);
  heading.id = 'answer-title';
  const actions = node('div', '', 'listen-actions');
  const overview = continueButton(full, 'agent-engineering', '▶ 从五层工程开始听');
  if (overview) actions.append(overview);
  if (track && player) actions.append(listenButton('▶ 听口述示范 · ' + clock(track.duration), track, 0));
  header.append(heading, actions);
  const framework = node('div', '', 'answer-copy');
  framework.innerHTML = answer.framework;
  const layers = node('div', '', 'answer-layers');
  answer.layers.forEach((layer, index) => {
    const action = continueButton(full, 'agent-engineering-' + (index + 1), '▶ 从这里连续听', '从' + layer.title.split('｜')[0] + '连续听');
    layers.append(answerDetails(layer.title, layer.html, 'answer-layer', action));
  });
  section.append(header, framework, layers, answerDetails(answer.sampleTitle, answer.sample, 'answer-sample'));
  section.hidden = false;
}

function renderLesson(module, track, full) {
  const section = node('article', '', 'lesson');
  section.id = 'lesson-' + module.id;
  const header = node('header', '', 'lesson-head');
  const heading = node('div');
  const number = node('span', '第 ' + module.id + ' 节', 'lesson-index');
  heading.append(number, node('h2', module.title));
  if (module.summary) heading.append(node('p', module.summary, 'lesson-summary'));
  header.append(heading);
  const actions = node('div', '', 'listen-actions');
  if (track && player) {
    actions.append(listenButton('▶ 听本节 · ' + clock(track.duration), track, 0, '播放第 ' + module.id + ' 节：' + module.title));
  }
  const continuous = continueButton(full, track?.chapters[0]?.id || module.id, '▶ 从本节连续听', '从第 ' + module.id + ' 节连续听');
  if (continuous) actions.append(continuous);
  if (actions.childElementCount) header.append(actions);
  const body = node('details');
  const content = node('div', '', 'lesson-text');
  content.innerHTML = module.html;
  wrapTables(content);
  body.append(node('summary', '展开讲解与练习'), content);
  section.append(header, body);
  return section;
}

function wrapTables(root) {
  root.querySelectorAll('table').forEach((table) => {
    const viewport = node('div', '', 'table-scroll');
    viewport.tabIndex = 0;
    viewport.setAttribute('role', 'region');
    viewport.setAttribute('aria-label', '可横向滚动的表格');
    table.before(viewport);
    viewport.append(table);
  });
}

async function init() {
  let data;
  let tracks;
  try {
    [data, tracks] = await Promise.all([
      getJson('content.json'),
      getJson('audio-manifest.json').catch(() => null),
    ]);
  } catch {
    notice.textContent = '暂时无法载入讲义。可以先下载 Markdown。';
    notice.hidden = false;
    return;
  }
  if (!tracks?.all || !player) {
    notice.textContent = '讲义已载入。音频暂时无法加载，可刷新后重试。';
    notice.hidden = false;
  } else {
    all.textContent += ' · ' + clock(tracks.all.duration);
    all.disabled = false;
    all.onclick = () => play(tracks.all);
    player.setReader(() => ({...tracks.all, src: new URL(tracks.all.src, location.href).href}));
    launcher.hidden = false;
  }

  renderRoadmap(data.roadmap, tracks?.all);
  renderInterviewAnswer(data.interviewAnswer, tracks?.['sample-answer'], tracks?.all);
  const lessonLinks = document.createDocumentFragment();
  const cards = document.createDocumentFragment();
  for (const module of data.modules) {
    const label = course === 'podcast' && module.start !== undefined
      ? clock(module.start) + '　' + module.title : module.id + '　' + module.title;
    const link = node('a', label);
    link.href = '#lesson-' + module.id;
    lessonLinks.append(link);
    cards.append(renderLesson(module, tracks?.[module.id], tracks?.all));
  }
  jump.replaceChildren(lessonLinks);
  list.replaceChildren(cards);
  if (data.plan) {
    const plan = document.getElementById('plan');
    const planText = document.getElementById('plan-text');
    planText.innerHTML = data.plan;
    wrapTables(planText);
    plan.hidden = false;
  }
  document.getElementById('course-body').hidden = false;
  openFromHash();
}

window.addEventListener('hashchange', openFromHash);
jump.addEventListener('click', (event) => {
  if (event.target.closest('a')?.hash === location.hash) openFromHash();
});
void init();
