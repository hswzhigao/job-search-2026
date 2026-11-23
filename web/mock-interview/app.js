const $ = (id) => document.getElementById(id);
const prefix = 'jobprep:v1:';
const interviewPath = '/interviews';
const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
const modes = {coach: '教学陪练', mock: '真实模拟'};
const nextActions = {
  FOLLOW_UP: '继续追问', DEEPEN: '提高难度', TEACH_AND_RETRY: '讲解后巩固', SWITCH_TOPIC: '切换主题'
};
const esc = (value) => String(value ?? '').replace(/[&<>"]/g, (c) => ({
  '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'
}[c]));

function read(storage, key) {
  try { return storage.getItem(key) || ''; } catch { return ''; }
}

function write(storage, key, value) {
  try {
    if (value) storage.setItem(key, value);
    else storage.removeItem(key);
  } catch {}
}

const localHost = ['localhost', '127.0.0.1', '[::1]'].includes(location.hostname);
const defaultBase = localHost || location.origin === 'null'
  ? 'http://127.0.0.1:8501/api' : new URL('/api', location.origin).href;
let connection = {base: read(localStorage, prefix + 'api') || defaultBase, token: ''};
try { connection.token = JSON.parse(read(localStorage, prefix + 'auth')).token || ''; } catch {}
let providers = [];
let history = [];
let current = null;
let busy = false;
let dictation = null;
let playback = null;
let audioUrl = '';
let openedQuestion = '';

$('base').value = connection.base;
$('token').value = connection.token;

class ApiError extends Error {
  constructor(status, message) {
    super(message);
    this.status = status;
  }
}

async function request(path, body, {audio = false, signal} = {}) {
  const res = await fetch(connection.base + path, {
    method: body === undefined ? 'GET' : 'POST',
    headers: {'X-Token': connection.token, ...(body === undefined ? {} : {'Content-Type': 'application/json'})},
    body: body === undefined ? undefined : JSON.stringify(body),
    signal,
    cache: 'no-store',
  });
  if (!res.ok) {
    const data = await res.json().catch(() => null);
    const message = res.status === 401 ? '访问令牌无效，请检查服务器连接。' :
      typeof data?.detail === 'string' ? data.detail : `请求失败（HTTP ${res.status}）`;
    throw new ApiError(res.status, message);
  }
  return audio ? res.blob() : res.json();
}

function status(message = '', error = false) {
  $('status').textContent = message;
  $('status').dataset.error = error;
  $('status').hidden = !message;
}

function speechStatus(message = '') {
  $('speech-status').textContent = message;
  $('speech-status').hidden = !message;
}

function showSession(session) {
  current = session;
  history = [session, ...history.filter((item) => item.id !== session.id)]
    .sort((a, b) => b.created_at.localeCompare(a.created_at));
}

function draftKey() {
  return `interview:${current.id}:answer:${current.turns.length + 1}`;
}

function nextKey() {
  return `interview:${current.id}:continue`;
}

function renderHistory() {
  $('history').innerHTML = history.length ? history.map((session) => {
    const date = new Date(session.created_at).toLocaleDateString('zh-CN');
    return `<button type="button" data-session="${esc(session.id)}" aria-current="${session.id === current?.id}" ${busy ? 'disabled' : ''}>${esc(session.title)}<small>${esc(date)} · ${session.finished_at ? '已结束' : '进行中'}</small></button>`;
  }).join('') : '<small>暂无面试记录</small>';
}

function list(title, items) {
  return items.length ? `<h3>${title}</h3><ul>${items.map((item) => `<li class="text">${esc(item)}</li>`).join('')}</ul>` : '';
}

function feedback(turn) {
  const data = turn.feedback;
  return `<div class="feedback">
    <span class="score">${data.score} / 10</span>
    ${list('答对的部分', data.correct_points)}
    ${list('错误与遗漏', data.missing_points)}
    <h3>讲解</h3><p class="text">${esc(data.explanation)}</p>
    <h3>参考回答</h3><p class="text">${esc(data.reference_answer)}</p>
    <button type="button" data-feedback="${turn.number}">▶ 听讲解</button>
  </div>`;
}

function review() {
  if (!current.turns.length) return '';
  return `<section class="panel"><h2>逐题记录</h2>${[...current.turns].reverse().map((turn) => `
    <details class="turn" ${current.finished_at && turn.number === current.turns.length ? 'open' : ''}>
      <summary>第 ${turn.number} 题 · ${esc(turn.question.knowledge_point)}
        ${turn.skipped ? ' · 已换题' : turn.feedback ? ` · ${turn.feedback.score} / 10` : ''}</summary>
      <p class="text"><strong>题目</strong>　${esc(turn.question.text)}</p>
      <p class="text"><strong>回答</strong>　${esc(turn.answer || '已换题')}</p>
      ${turn.feedback ? feedback(turn) : ''}
    </details>`).join('')}</section>`;
}

function report() {
  const evaluated = current.turns.filter((turn) => turn.feedback);
  const skipped = current.turns.length - evaluated.length;
  const mean = (turns) => (turns.reduce((sum, turn) => sum + turn.feedback.score, 0) / turns.length).toFixed(1);
  const data = current.report;
  const gaps = evaluated.filter((turn) => turn.feedback.missing_points.length)
    .sort((a, b) => a.feedback.score - b.feedback.score)
    .slice(0, 5)
    .map((turn) => `第 ${turn.number} 题 · ${turn.question.knowledge_point} — ${turn.feedback.missing_points.join('；')}`);
  const coverage = current.topics.map((topic) => {
    const turns = evaluated.filter((turn) => turn.question.topic === topic);
    return turns.length ? `${topic} · ${turns.length} 题 · 均分 ${mean(turns)}` : `${topic} · 暂无已评分回答`;
  });
  return `<section class="panel report">
    <h2 tabindex="-1" id="phase-title">面试复盘</h2>
    <p>已作答 ${evaluated.length} 题 · 换题 ${skipped} 次</p>
    ${evaluated.length ? `<p class="score">作答均分 ${mean(evaluated)} / 10</p>` : '<p>本场没有已评分的作答。</p>'}
    ${data ? `<p class="text">${esc(data.overview)}</p>${list('表现亮点', data.strengths)}${list('岗位能力差距', data.gaps)}${list('下一步练习', data.practice)}` :
    evaluated.length ? `<button type="button" data-action="report" ${busy ? 'disabled' : ''}>生成 AI 复盘</button>` : ''}
    ${list('优先回看', gaps)}
    ${list('主题覆盖', coverage)}
  </section>`;
}

function activeView() {
  const last = current.turns.at(-1);
  const isOpen = openedQuestion === `${current.id}:${current.revision}` ||
    read(sessionStorage, nextKey()) === String(current.revision);
  if (current.mode === 'coach' && last?.feedback && !isOpen) {
    return `<section class="panel">
      <h2 tabindex="-1" id="phase-title">第 ${last.number} 题讲解</h2>
      <p class="text muted">${esc(last.question.text)}</p>
      ${feedback(last)}
      <div class="actions">
        <button class="primary" type="button" data-action="continue" ${busy ? 'disabled' : ''}>继续下一题 →</button>
        <small>${nextActions[last.next_action] || ''}</small>
      </div>
    </section>`;
  }
  const question = current.current_question;
  return `<section class="panel">
    <small>第 ${current.turns.length + 1} / ${current.max_turns} 题 · ${esc(question.topic)} · ${esc(question.knowledge_point)}</small>
    <h2 class="question text" tabindex="-1" id="phase-title">${esc(question.text)}</h2>
    <button type="button" data-action="question">▶ 听题</button>
    <form id="answer-form" class="answer-form">
      <label>你的回答<textarea id="answer" rows="6" maxlength="8000" required placeholder="输入回答，或使用麦克风转成文字" ${busy ? 'disabled' : ''}>${esc(read(sessionStorage, draftKey()))}</textarea></label>
      <button type="button" id="mic" data-action="mic" ${busy || !Recognition ? 'disabled' : ''}>语音输入</button>
      <small id="mic-status" class="mic-status" role="status">${Recognition ? '开始后允许麦克风，转写可编辑，确认后提交。' : '当前浏览器不支持语音转写，可以直接打字。'}</small>
      <div class="actions">
        <button id="submit-answer" type="submit" class="primary" ${busy ? 'disabled' : ''}>提交回答 →</button>
        <button id="unknown" type="button" data-action="unknown" ${busy ? 'disabled' : ''}>这题不会</button>
        <button id="skip" type="button" data-action="skip" ${busy ? 'disabled' : ''}>换一题</button>
      </div>
    </form>
  </section>`;
}

function render() {
  renderHistory();
  $('new').disabled = busy;
  $('connection-form').querySelector('button').disabled = busy;
  $('setup').hidden = Boolean(current);
  $('session').hidden = !current;
  $('intro').hidden = Boolean(current);
  $('setup-fields').disabled = busy;
  const selected = $('provider').value;
  $('provider').replaceChildren(...(providers.length
    ? providers.map(({name, model}) => new Option(`${name} · ${model}`, name))
    : [new Option(connection.token ? '暂无可用模型' : '请先连接服务器', '')]));
  if (providers.some((item) => item.name === selected)) $('provider').value = selected;
  $('start').disabled = !providers.length;
  if (!current) {
    $('session').replaceChildren();
    return;
  }
  $('session').innerHTML = `<div class="session-header panel">
    <div><h2 class="text">${esc(current.title)}</h2>
    <small>${modes[current.mode]} · ${esc(current.level)} · ${esc(current.provider)}</small>
    <ul class="topic-list" aria-label="考察范围">${current.topics.map((topic) => `<li class="text">${esc(topic)}</li>`).join('')}</ul></div>
    ${current.finished_at ? '<small>已结束</small>' : `<button type="button" data-action="finish" ${busy ? 'disabled' : ''}>结束面试</button>`}
    </div>
    <div class="session-grid">${current.finished_at ? report() : activeView()}${review()}</div>`;
}

async function run(message, job, focus = false) {
  if (busy) return;
  busy = true;
  cancelDictation();
  stopPlayback();
  status(message);
  render();
  try {
    await job();
    status();
  } catch (error) {
    if (error.status === 409 && current) {
      try { showSession(await request(`${interviewPath}/${current.id}`)); } catch {}
    }
    status(error.message || '请求失败，请重试。', true);
    focus = false;
  } finally {
    busy = false;
    render();
    if (focus) $('phase-title')?.focus();
  }
}

function connect() {
  return run('正在连接服务器…', async () => {
    providers = await request('/providers');
    history = await request(interviewPath);
    const id = new URLSearchParams(location.search).get('session');
    if (id && history.some((item) => item.id === id)) {
      showSession(await request(`${interviewPath}/${id}`));
    }
    $('connection').open = false;
  }).then(() => {
    if (connection.token && !providers.length && $('status').hidden) {
      status('服务器还未配置面试模型，请检查 LLM_PROVIDERS。', true);
    }
  });
}

function selectSession(id) {
  const url = new URL(location.href);
  if (id) url.searchParams.set('session', id);
  else url.searchParams.delete('session');
  window.history.replaceState(null, '', url);
}

async function generateReport() {
  if (current.turns.some((turn) => turn.feedback) && !current.report) {
    status('正在生成面试复盘…');
    showSession(await request(`${interviewPath}/${current.id}/report`, {}));
  }
}

function change(action, answer) {
  const key = current.current_question ? draftKey() : '';
  const payload = {revision: current.revision};
  if (action === 'answer') payload.answer = answer;
  const messages = {answer: '正在分析回答…', skip: '正在准备新题…', finish: '正在结束面试…', report: '正在生成面试复盘…'};
  return run(messages[action], async () => {
    if (action !== 'report') {
      showSession(await request(`${interviewPath}/${current.id}/${action}`, payload));
      if (key) write(sessionStorage, key, '');
    }
    if (current.finished_at) {
      render();
      await generateReport();
    }
  }, true);
}

$('connection-form').addEventListener('submit', (event) => {
  event.preventDefault();
  if (busy) return;
  const base = new URL($('base').value.trim());
  if (!['https:', 'http:'].includes(base.protocol) || base.username || base.password || base.search || base.hash) {
    status('请输入完整的 HTTP 或 HTTPS API 地址。', true);
    return;
  }
  connection = {base: base.href.replace(/\/+$/, ''), token: $('token').value.trim()};
  write(localStorage, prefix + 'api', connection.base);
  write(localStorage, prefix + 'auth', JSON.stringify({token: connection.token}));
  current = null;
  selectSession(null);
  history = [];
  providers = [];
  void connect();
});

$('new').addEventListener('click', () => {
  cancelDictation();
  stopPlayback();
  current = null;
  selectSession(null);
  status();
  render();
  $('setup-form').elements.title.focus();
});

$('history').addEventListener('click', (event) => {
  const id = event.target.closest('[data-session]')?.dataset.session;
  if (!id || current?.id === id) return;
  void run('正在载入面试…', async () => {
    showSession(await request(`${interviewPath}/${id}`));
    selectSession(id);
  }, true);
});

$('setup-form').addEventListener('submit', (event) => {
  event.preventDefault();
  const data = Object.fromEntries(new FormData(event.target));
  data.max_turns = Number(data.max_turns);
  void run('正在分析 JD 和简历，准备第一题…', async () => {
    showSession(await request(interviewPath, data));
    selectSession(current.id);
    event.target.reset();
  }, true);
});

document.querySelectorAll('input[type="file"]').forEach((input) => input.addEventListener('change', async () => {
  const file = input.files[0];
  if (!file) return;
  const target = $(input.dataset.target);
  input.value = '';
  try {
    if (!/\.(txt|md)$/i.test(file.name) || file.size > target.maxLength * 4 + 3) throw new Error();
    const contents = new TextDecoder('utf-8', {fatal: true}).decode(await file.arrayBuffer());
    if (contents.length > target.maxLength) throw new Error();
    if (busy || current) return;
    target.value = contents;
    status();
  } catch {
    status(`请选择不超过 ${target.maxLength} 字的 UTF-8 .txt 或 .md 文件。`, true);
  }
}));

$('session').addEventListener('input', (event) => {
  if (event.target.id === 'answer') write(sessionStorage, draftKey(), event.target.value);
});

$('session').addEventListener('submit', (event) => {
  event.preventDefault();
  const answer = $('answer').value.trim();
  if (answer) void change('answer', answer);
});

$('session').addEventListener('click', (event) => {
  const button = event.target.closest('button');
  if (!button || busy) return;
  if (button.dataset.feedback) {
    const turn = current.turns.find((item) => item.number === Number(button.dataset.feedback));
    if (turn?.feedback) void play(turn.feedback.spoken_feedback);
    return;
  }
  switch (button.dataset.action) {
    case 'question': void play(current.current_question.text); break;
    case 'mic': toggleDictation(); break;
    case 'unknown': void change('answer', '这题我不会。'); break;
    case 'skip': void change('skip'); break;
    case 'finish': void change('finish'); break;
    case 'report': void change('report'); break;
    case 'continue':
      stopPlayback();
      openedQuestion = `${current.id}:${current.revision}`;
      write(sessionStorage, nextKey(), String(current.revision));
      render();
      $('phase-title').focus();
      break;
  }
});

function stopPlayback() {
  const previous = playback;
  playback = null;
  previous?.controller.abort();
  if (previous?.utterance) window.speechSynthesis.cancel();
  const audio = $('audio');
  audio.pause();
  audio.removeAttribute('src');
  audio.load();
  audio.hidden = false;
  $('speech-player').hidden = true;
  if (audioUrl) URL.revokeObjectURL(audioUrl);
  audioUrl = '';
  speechStatus();
}

async function play(text) {
  cancelDictation();
  stopPlayback();
  const item = {controller: new AbortController()};
  playback = item;
  speechStatus('正在准备语音…');
  try {
    const prefs = JSON.parse(read(localStorage, prefix + 'prefs') || '{}');
    const blob = await request('/tts', {text, voice: prefs.ttsVoice || 'yunxi', cache: false}, {
      audio: true, signal: item.controller.signal
    });
    if (playback !== item) return;
    audioUrl = URL.createObjectURL(blob);
    const audio = $('audio');
    audio.src = audioUrl;
    $('speech-player').hidden = false;
    await audio.play();
    if (playback === item) speechStatus();
  } catch (error) {
    if (playback !== item) return;
    if (error.name === 'NotAllowedError' && audioUrl) {
      speechStatus('音频已准备好，请点击播放器的播放按钮。');
      return;
    }
    stopPlayback();
    if (!window.speechSynthesis || !window.SpeechSynthesisUtterance) {
      speechStatus('语音暂时不可用，请稍后重试。');
      return;
    }
    const utterance = new SpeechSynthesisUtterance(text);
    item.utterance = utterance;
    playback = item;
    utterance.lang = 'zh-CN';
    $('speech-player').hidden = false;
    $('audio').hidden = true;
    speechStatus('正在使用浏览器语音…');
    utterance.onend = () => { if (playback === item) stopPlayback(); };
    utterance.onerror = () => {
      if (playback !== item) return;
      stopPlayback();
      speechStatus('语音暂时不可用，请稍后重试。');
    };
    window.speechSynthesis.speak(utterance);
  }
}
$('stop-audio').addEventListener('click', stopPlayback);

function finishDictation(message) {
  const answer = $('answer');
  if (!answer) return;
  answer.readOnly = false;
  $('mic').textContent = '语音输入';
  $('mic').disabled = false;
  $('submit-answer').disabled = false;
  $('unknown').disabled = false;
  $('skip').disabled = false;
  $('mic-status').textContent = message;
}

function cancelDictation() {
  if (!dictation) return;
  const {recognition} = dictation;
  if ($('answer')) $('answer').value = dictation.final;
  dictation = null;
  recognition.abort();
  finishDictation('转写可编辑，确认后提交。');
}

function toggleDictation() {
  if (dictation) {
    $('mic').disabled = true;
    $('mic-status').textContent = '正在完成转写…';
    dictation.recognition.stop();
    return;
  }
  if (!Recognition) return;
  stopPlayback();
  const recognition = new Recognition();
  const answer = $('answer');
  const initial = answer.value.trimEnd();
  const item = {recognition, final: initial, error: ''};
  dictation = item;
  recognition.lang = 'zh-CN';
  recognition.continuous = true;
  recognition.interimResults = true;
  answer.readOnly = true;
  $('submit-answer').disabled = true;
  $('unknown').disabled = true;
  $('skip').disabled = true;
  $('mic').textContent = '停止语音输入';
  $('mic-status').textContent = '正在开启麦克风…';
  recognition.onstart = () => {
    if (dictation === item) $('mic-status').textContent = '正在聆听…';
  };
  recognition.onresult = (event) => {
    if (dictation !== item) return;
    const results = Array.from(event.results);
    const compose = (items) => [initial, items.map((result) => result[0].transcript).join('')].filter(Boolean).join('\n').slice(0, answer.maxLength);
    answer.value = compose(results);
    item.final = compose(results.filter((result) => result.isFinal));
    write(sessionStorage, draftKey(), item.final);
  };
  recognition.onerror = ({error}) => {
    const issues = {
      'not-allowed': '麦克风或语音识别权限未开启，可以直接打字。',
      'audio-capture': '未检测到可用麦克风，可以直接打字。',
      'no-speech': '没有识别到语音，可以重试或直接打字。',
      network: '语音识别服务连接失败，可以重试或直接打字。',
    };
    item.error = issues[error] || '语音识别暂时不可用，可以直接打字。';
  };
  recognition.onend = () => {
    if (dictation !== item) return;
    dictation = null;
    answer.value = item.final;
    finishDictation(item.error || '请核对转写文字，再提交回答。');
  };
  try {
    recognition.start();
  } catch {
    dictation = null;
    finishDictation('无法开启麦克风，可以直接打字。');
  }
}

window.addEventListener('pagehide', () => { cancelDictation(); stopPlayback(); });
render();
if (connection.token) void connect();
else $('connection').open = true;
