import { ref } from 'vue';
import { prefix, read } from './api.js';

const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
const issues = {
  'not-allowed': '麦克风或语音识别权限未开启，可以直接打字。',
  'audio-capture': '未检测到可用麦克风，可以直接打字。',
  'no-speech': '没有识别到语音，可以重试或直接打字。',
  network: '语音识别服务连接失败，可以重试或直接打字。',
};

export function useSpeech(api, audio) {
  const dictating = ref(false);
  const stopping = ref(false);
  const micMessage = ref('');
  const speechMessage = ref('');
  const playerVisible = ref(false);
  const audioVisible = ref(true);
  let dictation;
  let playback;
  let audioUrl = '';

  function stopPlayback() {
    const item = playback;
    playback = null;
    item?.controller.abort();
    if (item?.utterance) window.speechSynthesis.cancel();
    if (audio.value?.hasAttribute('src')) {
      audio.value.pause();
      audio.value.removeAttribute('src');
      audio.value.load();
    }
    if (audioUrl) URL.revokeObjectURL(audioUrl);
    audioUrl = '';
    playerVisible.value = false;
    audioVisible.value = true;
    speechMessage.value = '';
  }

  function finishDictation(item, message) {
    dictation = null;
    dictating.value = false;
    stopping.value = false;
    item.update(item.final, true);
    micMessage.value = message;
  }

  function cancelDictation() {
    if (!dictation) return;
    const item = dictation;
    finishDictation(item, '转写可编辑，确认后提交。');
    try { item.recognition.abort(); } catch {}
  }

  function toggleDictation(initial, limit, assistant, update) {
    if (dictation) {
      stopping.value = true;
      micMessage.value = '正在完成转写…';
      try { dictation.recognition.stop(); } catch { cancelDictation(); }
      return;
    }
    if (!Recognition) return;
    stopPlayback();
    const recognition = new Recognition();
    const start = initial.trimEnd();
    const item = {recognition, update, final:start, error:''};
    dictation = item;
    recognition.lang = 'zh-CN';
    recognition.continuous = true;
    recognition.interimResults = true;
    dictating.value = true;
    micMessage.value = '正在开启麦克风…';
    recognition.onstart = () => {
      if (dictation === item) micMessage.value = '正在聆听…';
    };
    recognition.onresult = (event) => {
      if (dictation !== item) return;
      const results = Array.from(event.results);
      const compose = (list) => [start, list.map((part) => part[0].transcript).join('')].filter(Boolean).join('\n').slice(0, limit);
      item.final = compose(results.filter((part) => part.isFinal));
      update(item.final, true);
      update(compose(results), false);
    };
    recognition.onerror = ({error}) => {
      item.error = issues[error] || '语音识别暂时不可用，可以直接打字。';
    };
    recognition.onend = () => {
      if (dictation === item) finishDictation(item, item.error || (assistant
        ? '请核对题目，再点击生成回答。' : '请核对转写文字，再提交回答。'));
    };
    try { recognition.start(); }
    catch { finishDictation(item, '无法开启麦克风，可以直接打字。'); }
  }

  async function play(text) {
    cancelDictation();
    stopPlayback();
    const item = {controller:new AbortController()};
    playback = item;
    speechMessage.value = '正在准备语音…';
    try {
      let voice = 'yunxi';
      try { voice = JSON.parse(read(localStorage, prefix + 'prefs') || '{}').ttsVoice || voice; } catch {}
      const blob = await api('/tts', {text, voice, cache:false}, {audio:true, signal:item.controller.signal});
      if (playback !== item) return;
      audioUrl = URL.createObjectURL(blob);
      audio.value.src = audioUrl;
      playerVisible.value = true;
      await audio.value.play();
      if (playback === item) speechMessage.value = '';
    } catch (error) {
      if (playback !== item) return;
      if (error.name === 'NotAllowedError' && audioUrl) {
        speechMessage.value = '音频已准备好，请点击播放器的播放按钮。';
        return;
      }
      stopPlayback();
      if (!window.speechSynthesis || !window.SpeechSynthesisUtterance) {
        speechMessage.value = '语音暂时不可用，请稍后重试。';
        return;
      }
      const utterance = new SpeechSynthesisUtterance(text);
      item.utterance = utterance;
      playback = item;
      utterance.lang = 'zh-CN';
      playerVisible.value = true;
      audioVisible.value = false;
      speechMessage.value = '正在使用浏览器语音…';
      utterance.onend = () => { if (playback === item) stopPlayback(); };
      utterance.onerror = () => {
        if (playback !== item) return;
        stopPlayback();
        speechMessage.value = '语音暂时不可用，请稍后重试。';
      };
      window.speechSynthesis.speak(utterance);
    }
  }

  return {
    supportsRecognition:Boolean(Recognition), dictating, stopping, micMessage, speechMessage,
    playerVisible, audioVisible, play, stopPlayback, toggleDictation, cancelDictation,
  };
}
