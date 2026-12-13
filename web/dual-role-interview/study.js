'use strict';

const $ = (id) => document.getElementById(id);
const audio = $('audio');
const title = $('now-title');
const notice = $('notice');
const search = $('query');
const storageKey = () => 'dual-role-interview:' + (data?.audio?.revision || 'v1');
const labels = { B: '达观数据二面', G: '技术词解', C: '简历追问', S: '项目与经历口述', A: '通用 AI 研发', all: '全部' };
let data;
let group = 'B';
let current = -1;
let saved = 0;
let lastSaved = 0;
let pendingSeek;

function node(tag, text, className) {
  const element = document.createElement(tag);
  if (text) element.textContent = text;
  if (className) element.className = className;
  return element;
}

function inline(parent, source) {
  const parts = source.split(/(\*\*[^*]+\*\*|\[[^\]]+\]\(https:\/\/[^)]+\))/g);
  for (const part of parts) {
    if (part.startsWith('**')) {
      parent.append(node('strong', part.slice(2, -2)));
    } else {
      const match = part.match(/^\[([^\]]+)\]\((https:\/\/[^)]+)\)$/);
      if (match) {
        const link = node('a', match[1]);
        link.href = match[2];
        link.rel = 'noopener noreferrer';
        parent.append(link);
      } else if (part) {
        parent.append(document.createTextNode(part));
      }
    }
  }
}

function clock(value) {
  const seconds = Math.floor(value);
  return Math.floor(seconds / 60) + ':' + String(seconds % 60).padStart(2, '0');
}

function indexAt(time) {
  let low = 0;
  let high = data.entries.length;
  while (low + 1 < high) {
    const mid = Math.floor((low + high) / 2);
    if (data.entries[mid].start <= time) low = mid;
    else high = mid;
  }
  return low;
}

function save() {
  if (!Number.isFinite(audio.currentTime) || audio.currentTime <= 0) return;
  saved = audio.currentTime;
  try { localStorage.setItem(storageKey(), JSON.stringify({ time: saved, rate: audio.playbackRate })); } catch {}
}

function updateChapter() {
  if (!data?.audio) return;
  const index = indexAt(audio.currentTime);
  if (index === current) return;
  current = index;
  const entry = data.entries[index];
  title.textContent = entry.id + ' · ' + entry.title;
  $('prev').disabled = index === 0;
  $('next').disabled = index === data.entries.length - 1;
  if ('mediaSession' in navigator && 'MediaMetadata' in window) {
    navigator.mediaSession.metadata = new MediaMetadata({ title: entry.title, album: '达观数据二面备考' });
  }
}

async function start(time) {
  if (!data?.audio) return;
  if (audio.readyState >= 1) audio.currentTime = time;
  else pendingSeek = time;
  try {
    await audio.play();
    notice.textContent = '可切后台连续听。语音由系统合成。';
  } catch {
    notice.textContent = '请点原生播放器的播放键。';
  }
}

function renderCards() {
  const needle = search.value.trim().toLocaleLowerCase();
  const visible = data.entries.filter(e =>
    (group === 'all' || e.group === group) &&
    (!needle || [e.id, e.title, e.section, ...e.sections.flat()].join(' ').toLocaleLowerCase().includes(needle)));
  const fragment = document.createDocumentFragment();
  let last;
  for (const entry of visible) {
    if (entry.section !== last) {
      fragment.append(node('h2', entry.section, 'group-title'));
      last = entry.section;
    }
    const card = node('details', '', 'card');
    card.id = entry.id;
    const headline = node('summary');
    headline.append(node('span', entry.id, 'code'), node('span', entry.title, 'card-title'));
    const body = node('div', '', 'card-body');
    for (const [label, value] of entry.sections) {
      const paragraph = node('p');
      inline(paragraph, value);
      body.append(node('h3', label), paragraph);
    }
    if (entry.terms?.length) {
      const glossary = node('div', '', 'question-glossary');
      glossary.append(node('h3', '这题涉及的技术词'));
      for (const id of entry.terms) {
        const term = data.entries.find(item => item.id === id);
        const detail = node('details');
        detail.append(node('summary', term.title));
        for (const [label, value] of term.sections) {
          const paragraph = node('p');
          paragraph.append(node('strong', label + '　'));
          inline(paragraph, value);
          detail.append(paragraph);
        }
        glossary.append(detail);
      }
      body.append(glossary);
    }
    if (data.audio) {
      const button = node('button', '从这里连续听 · ' + clock(entry.start));
      button.type = 'button';
      button.addEventListener('click', () => void start(entry.start));
      body.append(button);
    }
    card.append(headline, body);
    fragment.append(card);
  }
  $('cards').replaceChildren(fragment);
  $('summary').textContent = visible.length ? visible.length + ' 条内容' : '没有匹配项，试试其他关键词。';
}

function renderNotes(block, parent, open) {
  const box = node('details');
  box.open = open;
  box.append(node('summary', block.title));
  const list = node('ul');
  for (const line of block.text.split('\n').filter(Boolean)) {
    const item = node('li');
    inline(item, line.replace(/^-\s+/, ''));
    list.append(item);
  }
  box.append(list);
  parent.append(box);
}

function setupAudio() {
  if (!data.audio) return;
  audio.src = data.audio.src;
  $('download').href = data.audio.src;
  $('player').hidden = false;
  $('listen-focus').hidden = false;
  $('listen-focus').onclick = () => start(data.entries[0].start);
  try {
    const state = JSON.parse(localStorage.getItem(storageKey()) || '{}');
    if (Number.isFinite(state.time) && state.time > 0 && state.time < data.audio.duration - 2) saved = state.time;
    if ([0.85, 1, 1.25, 1.5, 1.75].includes(state.rate)) $('speed').value = String(state.rate);
  } catch {}
  audio.playbackRate = Number($('speed').value);
  $('resume').textContent = saved > 0 ? '继续上次 · ' + clock(saved) : '从头听';
  $('resume').onclick = () => start(saved);
  $('prev').onclick = () => start(data.entries[Math.max(0, current - 1)].start);
  $('next').onclick = () => start(data.entries[Math.min(data.entries.length - 1, current + 1)].start);
  $('speed').onchange = () => { audio.playbackRate = Number($('speed').value); save(); };
  audio.addEventListener('loadedmetadata', () => {
    if (pendingSeek !== undefined) { audio.currentTime = pendingSeek; pendingSeek = undefined; }
  });
  audio.addEventListener('timeupdate', () => {
    updateChapter();
    if (Math.abs(audio.currentTime - lastSaved) >= 4) { lastSaved = audio.currentTime; save(); }
  });
  audio.addEventListener('pause', () => {
    save();
    $('resume').textContent = saved > 0 ? '继续上次 · ' + clock(saved) : '从头听';
  });
  audio.addEventListener('error', () => { notice.textContent = '音频加载失败，可下载音频后离线听。'; });
  window.addEventListener('pagehide', save);
  if ('mediaSession' in navigator) {
    const jump = (offset) => start(data.entries[Math.max(0, Math.min(data.entries.length - 1, current + offset))].start);
    for (const [action, handler] of Object.entries({previoustrack: () => jump(-1), nexttrack: () => jump(1)})) {
      try { navigator.mediaSession.setActionHandler(action, handler); } catch {}
    }
  }
  updateChapter();
}

async function init() {
  try {
    const response = await fetch('content.json', { cache: 'no-cache' });
    if (!response.ok) throw Error('Content request failed');
    data = await response.json();
    for (const block of data.intro) renderNotes(block, $(block.title === '二面冲刺路线' ? 'roadmap' : 'reference'), block.title === '二面冲刺路线');
    for (const [key, label] of Object.entries(labels)) {
      const count = key === 'all' ? data.entries.length : data.counts[key];
      const button = node('button', label + ' ' + count);
      button.type = 'button';
      button.setAttribute('aria-pressed', key === group);
      button.onclick = () => {
        group = key;
        for (const control of $('filters').children) control.setAttribute('aria-pressed', control === button);
        renderCards();
        if (data.audio && key !== 'all') {
          const chapter = data.entries.find(entry => entry.group === key);
          notice.textContent = '可展开任一题，从该题连续听。当前组从 ' + clock(chapter.start) + ' 开始。';
        }
      };
      $('filters').append(button);
    }
    search.addEventListener('input', renderCards);
    renderCards();
    setupAudio();
  } catch {
    $('summary').textContent = '网页内容加载失败，请下载完整手册。';
  }
}

void init();
