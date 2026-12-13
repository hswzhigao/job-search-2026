'use strict';

(() => {
  const byId = id => document.getElementById(id);
  const form = byId('ask-form');
  const status = byId('ask-status');
  const token = byId('ask-token');
  const result = byId('ask-result');
  const voice = byId('ask-audio');
  const speak = byId('ask-speak');
  const key = 'daguan-study-api-token';
  let reply = '';
  let mediaUrl;
  try {
    const cached = sessionStorage.getItem(key);
    const existingApi = new URL(localStorage.getItem('jobprep:v1:api') || '/api', location.origin);
    const sameApi = existingApi.origin === location.origin && existingApi.pathname.replace(/\/$/, '') === '/api';
    const existingAuth = sameApi ? JSON.parse(localStorage.getItem('jobprep:v1:auth') || '{}') : {};
    token.value = cached || existingAuth.token || '';
  } catch {}

  async function post(path, body) {
    const response = await fetch(path, {
      method: 'POST',
      headers: {'Content-Type': 'application/json', 'X-Token': token.value.trim()},
      body: JSON.stringify(body),
      cache: 'no-store',
    });
    if (!response.ok) {
      if (response.status === 401) throw Error('API 令牌有误，请核对原资料库的令牌。');
      const error = await response.json().catch(() => ({}));
      throw Error(typeof error.detail === 'string' && response.status < 500 ? error.detail : '服务暂时未能返回结果，请稍后重试。');
    }
    return response;
  }

  function clearAudio() {
    voice.pause();
    voice.removeAttribute('src');
    voice.load();
    voice.hidden = true;
    if (mediaUrl) URL.revokeObjectURL(mediaUrl);
    mediaUrl = undefined;
  }

  form.addEventListener('submit', async event => {
    event.preventDefault();
    const question = byId('ask-question').value.trim();
    if (question.length < 2 || !token.value.trim()) return;
    try { sessionStorage.setItem(key, token.value.trim()); } catch {}
    clearAudio();
    result.hidden = true;
    reply = '';
    const submit = byId('ask-submit');
    submit.disabled = true;
    status.textContent = '正在检索备考手册并生成回答…';
    try {
      const response = await post('/api/study/ask', {question});
      const answer = await response.json();
      byId('ask-short').textContent = answer.short;
      byId('ask-detail').textContent = answer.detail;
      byId('ask-detail-box').hidden = !answer.detail;
      const sources = byId('ask-sources');
      sources.textContent = answer.sources.length
        ? '参考题目　' + answer.sources.map(item => item.id + ' ' + item.title).join('；')
        : '';
      reply = answer.speakable ? answer.short : '';
      speak.hidden = !reply;
      result.hidden = false;
      status.textContent = '';
    } catch (error) {
      status.textContent = error.message;
    } finally {
      submit.disabled = false;
    }
  });

  speak.addEventListener('click', async () => {
    if (!reply) return;
    speak.disabled = true;
    const submit = byId('ask-submit');
    submit.disabled = true;
    status.textContent = '正在合成这条回答的语音…';
    try {
      const response = await post('/api/tts', {text: reply, voice: 'yunjian', rate: -9, cache: false});
      clearAudio();
      mediaUrl = URL.createObjectURL(await response.blob());
      voice.src = mediaUrl;
      voice.hidden = false;
      byId('audio').pause();
      const playing = await voice.play().then(() => true, () => false);
      status.textContent = playing ? '' : '音频已就绪，请点播放器的播放键。';
    } catch (error) {
      status.textContent = error.message;
    } finally {
      speak.disabled = false;
      submit.disabled = false;
    }
  });

  voice.addEventListener('play', () => byId('audio').pause());
  byId('audio').addEventListener('play', () => voice.pause());
})();
