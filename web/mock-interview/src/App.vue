<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, reactive, ref } from 'vue';
import MaterialField from './MaterialField.vue';
import SessionView from './SessionView.vue';
import { extractAttachment, interviewPath, legacy, loadConnection, materialLimits, prefix, read, request, write } from './api.js';
import { useSpeech } from './useSpeech.js';

const choices = [
  ['coach', '教学陪练', '每题评分，讲解后继续追问'],
  ['assistant', '问题助手', '语音或文字输入题目，结合本场材料和上文生成回答'],
  ['mock', '真实模拟', '连续作答，结束后统一看讲解'],
];
const blankSetup = () => ({title:'', provider:'', level:'高级', max_turns:8, mode:'coach', jd:'', resume:'', notes:''});
const blankSupplements = (destination = 'jd') => ({jd:'', resume:'', notes:'', destination});
const setup = reactive(blankSetup());
const initialConnection = loadConnection();
const connection = ref(initialConnection);
const connectionDraft = reactive({...initialConnection});
const connectionOpen = ref(legacy && !initialConnection.token);
const providers = ref([]);
const resumes = ref([]);
const resumeChoice = ref('');
const saveResume = ref(false);
const historyList = ref([]);
const current = ref(null);
const busy = ref(false);
const pendingAttachments = ref(0);
const locked = computed(() => busy.value || pendingAttachments.value > 0);
const draft = ref('');
const openedQuestion = ref('');
const materialsOpen = ref(false);
const drafts = new Map();
const supplements = ref(reactive(blankSupplements()));
const logs = reactive({jd:[], resume:[], 'assistant-jd':[], 'assistant-resume':[]});
const statusText = ref('');
const statusError = ref(false);
const audio = ref(null);
const setupHeading = ref(null);
let logId = 0;
let queue = Promise.resolve();
const api = (path, body, options) => request(connection.value, path, body, options);
const {supportsRecognition, dictating, stopping, micMessage, speechMessage, playerVisible, audioVisible,
  play, stopPlayback, toggleDictation, cancelDictation} = useSpeech(api, audio);

function status(message = '', error = false) {
  statusText.value = message;
  statusError.value = error;
}

function draftKey(session) {
  if (!session) return '';
  const assistant = session.mode === 'assistant';
  const count = assistant ? (session.assistant_turns || []).length : session.turns.length;
  return `interview:${session.id}:${assistant ? 'question' : 'answer'}:${count + 1}`;
}

const continueKey = (id) => `interview:${id}:continue`;
const coachOpen = computed(() => current.value && (
  openedQuestion.value === `${current.value.id}:${current.value.revision}` ||
  read(sessionStorage, continueKey(current.value.id)) === String(current.value.revision)
));

function updateDraft(value, persist = true) {
  draft.value = value;
  if (persist && current.value) write(sessionStorage, draftKey(current.value), value);
}

function showSession(session) {
  const previous = current.value;
  current.value = session;
  if (draftKey(previous) !== draftKey(session)) draft.value = read(sessionStorage, draftKey(session));
  if (previous?.id !== session.id) {
    if (!drafts.has(session.id)) drafts.set(session.id, reactive(blankSupplements()));
    supplements.value = drafts.get(session.id);
    logs['assistant-jd'] = [];
    logs['assistant-resume'] = [];
    materialsOpen.value = Boolean(supplements.value.jd || supplements.value.resume || supplements.value.notes);
  }
  micMessage.value = '';
  historyList.value = [session, ...historyList.value.filter((item) => item.id !== session.id)]
    .sort((a, b) => b.created_at.localeCompare(a.created_at));
}

function selectSession(id) {
  const url = new URL(location.href);
  if (id) url.searchParams.set('session', id);
  else url.searchParams.delete('session');
  window.history.replaceState(null, '', url);
}

const focusPhase = () => nextTick(() => document.getElementById('phase-title')?.focus());

async function run(message, job, focus = false) {
  if (locked.value) return;
  busy.value = true;
  cancelDictation();
  stopPlayback();
  status(message);
  try {
    await job();
    status();
  } catch (error) {
    if (error.status === 409 && current.value) {
      try { showSession(await api(`${interviewPath}/${current.value.id}`)); } catch {}
    }
    status(error.message || '请求失败，请重试。', true);
    focus = false;
  } finally {
    busy.value = false;
    if (focus) await focusPhase();
  }
}

async function connect() {
  await run('正在连接服务器…', async () => {
    providers.value = await api('/providers');
    if (!legacy) resumes.value = await api('/resumes');
    historyList.value = await api(interviewPath);
    if (!providers.value.some((item) => item.name === setup.provider)) setup.provider = providers.value[0]?.name || '';
    const params = new URLSearchParams(location.search);
    const id = params.get('session');
    const resumeId = params.get('resume');
    if (!legacy && !id && resumes.value.some((row) => row.id === resumeId)) {
      resumeChoice.value = resumeId;
      setup.resume = (await api('/resumes/' + resumeId)).text;
      if (params.get('from') === 'match') {
        const {user} = await api('/home');
        const handoff = `jobsearch:match-jd:${user.id}:${resumeId}`;
        setup.jd = read(sessionStorage,handoff);
        write(sessionStorage,handoff,'');
      }
    }
    if (id && historyList.value.some((item) => item.id === id)) showSession(await api(`${interviewPath}/${id}`));
    connectionOpen.value = false;
  });
  if ((!legacy || connection.value.token) && !providers.value.length && !statusText.value) {
    status('服务器还未配置面试模型，请检查 LLM_PROVIDERS。', true);
  }
}

function applyConnection() {
  if (locked.value) return;
  let base;
  try { base = new URL(connectionDraft.base.trim()); } catch {}
  if (!base || !['https:', 'http:'].includes(base.protocol) || base.username || base.password || base.search || base.hash) {
    status('请输入完整的 HTTP 或 HTTPS API 地址。', true);
    return;
  }
  cancelDictation();
  stopPlayback();
  connection.value = {base:base.href.replace(/\/+$/, ''), token:connectionDraft.token.trim()};
  write(localStorage, prefix + 'api', connection.value.base);
  write(localStorage, prefix + 'auth', JSON.stringify({token: connection.value.token}));
  current.value = null;
  selectSession(null);
  historyList.value = [];
  providers.value = [];
  void connect();
}

function newSession() {
  if (locked.value) return;
  cancelDictation();
  stopPlayback();
  current.value = null;
  selectSession(null);
  status();
  nextTick(() => setupHeading.value?.focus());
}

function loadSession(id) {
  if (current.value?.id === id) return;
  return run('正在载入面试…', async () => {
    showSession(await api(`${interviewPath}/${id}`));
    selectSession(id);
  }, true);
}

function applyResume() {
  if (!resumeChoice.value) return;
  return run('正在载入简历…', async () => {
    const row = await api('/resumes/' + resumeChoice.value);
    setup.resume = row.text;
    saveResume.value = false;
    logs.resume = [];
  });
}

function start() {
  const data = {...setup, ...(!legacy && saveResume.value && setup.resume.trim() ? {save_resume:true} : {})};
  return run(data.mode === 'assistant' ? '正在创建问题助手会话…' : '正在分析 JD 和简历，准备第一题…', async () => {
    showSession(await api(interviewPath, data));
    selectSession(current.value.id);
    Object.assign(setup, blankSetup(), {provider:data.provider});
    logs.jd = [];
    logs.resume = [];
    resumeChoice.value = '';
    saveResume.value = false;
    if (data.save_resume) resumes.value = await api('/resumes');
  }, true);
}

function queueAttachments(key, files) {
  if (busy.value || !files.length) return;
  const field = key.replace('assistant-', '');
  const target = key.startsWith('assistant-') ? supplements.value : setup;
  const limit = materialLimits[field];
  const activeConnection = connection.value;
  for (const file of files) {
    const entry = reactive({id:++logId, name:file.name, status:'等待提取…', error:false});
    logs[key].push(entry);
    pendingAttachments.value++;
    queue = queue.then(async () => {
      entry.status = '正在提取文字…';
      try {
        const text = await extractAttachment(file, limit, activeConnection);
        if (!text) throw new Error('附件里没有可用文字。');
        const combined = [target[field].trimEnd(), text].filter(Boolean).join('\n\n');
        if (combined.length > limit) throw new Error(`合并后超过 ${limit} 字，请删减现有文字再导入。`);
        target[field] = combined;
        entry.status = `已加入 ${text.length} 字`;
      } catch (error) {
        entry.error = true;
        entry.status = error.message || '提取失败，请重试。';
      } finally {
        pendingAttachments.value--;
      }
    });
  }
}

async function generateReport() {
  const session = current.value;
  if (session.turns.some((turn) => turn.feedback) && !session.report) {
    status('正在生成面试复盘…');
    showSession(await api(`${interviewPath}/${session.id}/report`, {}));
  }
}

function change(action, answer) {
  const session = current.value;
  const key = draftKey(session);
  const body = {revision:session.revision};
  if (action === 'answer') body.answer = answer;
  const messages = {answer:'正在分析回答…', skip:'正在准备新题…', finish:'正在结束面试…', report:'正在生成面试复盘…'};
  return run(messages[action], async () => {
    if (action !== 'report') {
      showSession(await api(`${interviewPath}/${session.id}/${action}`, body));
      write(sessionStorage, key, '');
      if (draftKey(current.value) === key) draft.value = '';
    }
    if (current.value.finished_at && current.value.mode !== 'assistant') await generateReport();
  }, true);
}

function submit() {
  const answer = draft.value.trim();
  if (!answer || dictating.value || locked.value) return;
  const session = current.value;
  if (session.mode !== 'assistant') return change('answer', answer);
  const key = draftKey(session);
  const {jd, resume, notes, destination} = supplements.value;
  return run('正在结合本场材料和历史生成回答…', async () => {
    showSession(await api(`${interviewPath}/${session.id}/ask`, {
      revision:session.revision, question:answer, additions:{jd, resume, notes},
    }));
    Object.assign(supplements.value, blankSupplements(destination));
    logs['assistant-jd'] = [];
    logs['assistant-resume'] = [];
    materialsOpen.value = false;
    write(sessionStorage, key, '');
  }, true);
}

function handleAction(action) {
  if (action === 'mic') {
    const assistant = current.value.mode === 'assistant';
    toggleDictation(draft.value, assistant ? 2000 : 8000, assistant, updateDraft);
    return;
  }
  if (locked.value) return;
  if (action === 'continue') {
    stopPlayback();
    openedQuestion.value = `${current.value.id}:${current.value.revision}`;
    write(sessionStorage, continueKey(current.value.id), String(current.value.revision));
    void focusPhase();
    return;
  }
  if (action === 'unknown') void change('answer', '这题我不会。');
  else void change(action);
}

function cleanMedia() {
  cancelDictation();
  stopPlayback();
}

onMounted(() => {
  window.addEventListener('pagehide', cleanMedia);
  if (!legacy || connection.value.token) void connect();
});
onBeforeUnmount(() => {
  window.removeEventListener('pagehide', cleanMedia);
  cleanMedia();
});
</script>

<template>
  <aside class="sidebar">
    <a class="back" href="/">← 返回学习首页</a>
    <button type="button" id="new" class="new" :disabled="locked" @click="newSession">＋ 新建面试</button>
    <h2>历史面试</h2>
    <nav id="history" aria-label="历史面试">
      <button v-for="session in historyList" :key="session.id" type="button" :data-session="session.id"
        :aria-current="session.id === current?.id ? 'true' : undefined" :disabled="locked" @click="loadSession(session.id)">
        {{ session.title }}<small>{{ new Date(session.created_at).toLocaleDateString('zh-CN') }} · {{ session.finished_at ? '已结束' : '进行中' }}</small>
      </button>
      <small v-if="!historyList.length">暂无面试记录</small>
    </nav>
    <details v-if="legacy" id="connection" :open="connectionOpen" @toggle="connectionOpen = $event.target.open">
      <summary>服务器连接</summary>
      <form id="connection-form" @submit.prevent="applyConnection">
        <label>API 地址<input id="base" type="url" v-model="connectionDraft.base" required></label>
        <label>API 访问令牌<input id="token" type="password" autocomplete="off" v-model="connectionDraft.token" required></label>
        <button type="submit" :disabled="locked">连接</button>
      </form>
    </details>
  </aside>
  <main>
    <header class="page-heading">
      <h1>AI 模拟面试</h1>
      <p v-if="!current" id="intro">带上岗位 JD 和简历，练习贴近真实岗位的问答。</p>
    </header>
    <p id="status" class="status" role="status" aria-live="polite" :hidden="!statusText" :data-error="statusError">{{ statusText }}</p>
    <div id="speech-player" class="speech-player" :hidden="!playerVisible">
      <audio id="audio" ref="audio" controls :hidden="!audioVisible" aria-label="面试语音"></audio>
      <button type="button" id="stop-audio" @click="stopPlayback">停止播放</button>
    </div>
    <p id="speech-status" class="muted speech-status" role="status" :hidden="!speechMessage">{{ speechMessage }}</p>

    <section v-if="!current" id="setup" class="panel" aria-labelledby="setup-title">
      <h2 id="setup-title" tabindex="-1" ref="setupHeading">设置本场面试</h2>
      <form id="setup-form" @submit.prevent="start">
        <fieldset id="setup-fields" :disabled="busy">
          <div class="form-grid">
            <label>目标岗位<input name="title" v-model="setup.title" maxlength="120" placeholder="例如：高级 Java 工程师" required></label>
            <label>面试模型<select name="provider" id="provider" v-model="setup.provider" required>
              <option v-if="!providers.length" value="">{{ connection.token ? '暂无可用模型' : '请先连接服务器' }}</option>
              <option v-for="provider in providers" :key="provider.name" :value="provider.name">{{ provider.label || provider.name }} · {{ provider.model }}</option>
            </select></label>
            <label>面试级别<select name="level" v-model="setup.level">
              <option v-for="level in ['初级','中级','高级','架构师']" :key="level">{{ level }}</option>
            </select></label>
            <label>题目上限<select name="max_turns" v-model.number="setup.max_turns">
              <option v-for="limit in [3,5,8,12,20]" :key="limit" :value="limit">{{ limit }}</option>
            </select></label>
          </div>
          <fieldset class="modes">
            <legend>面试方式</legend>
            <label v-for="[id, label, description] in choices" :key="id">
              <input type="radio" name="mode" v-model="setup.mode" :value="id">
              <span><strong>{{ label }}</strong><small>{{ description }}</small></span>
            </label>
          </fieldset>
          <label v-if="!legacy">从简历库选用
            <select v-model="resumeChoice" @change="applyResume">
              <option value="">选择已保存的简历</option>
              <option v-for="resume in resumes" :key="resume.id" :value="resume.id">{{ resume.title }} · v{{ resume.revision }}</option>
            </select>
            <small><a href="/?view=resumes">管理简历</a> · 选用后可在本场编辑文字</small>
          </label>
          <div class="form-grid materials">
            <MaterialField id="jd" label="招聘 JD" v-model="setup.jd" :limit="materialLimits.jd"
              :log="logs.jd" required placeholder="粘贴岗位职责、任职要求或多张 JD 截图"
              hint="可多选图片，或直接把截图粘贴到上方。也支持 PDF、TXT、MD。" @files="queueAttachments('jd', $event)" />
            <MaterialField id="resume" label="个人简历" v-model="setup.resume" :limit="materialLimits.resume"
              :log="logs.resume" optional placeholder="粘贴简历文字或多张简历截图"
              hint="可多选图片，或直接把截图粘贴到上方。也支持 PDF、TXT、MD。" @files="queueAttachments('resume', $event)" />
          </div>
          <label v-if="!legacy && setup.resume.trim()" style="display:flex;align-items:center;gap:.5rem">
            <input type="checkbox" v-model="saveResume" style="width:auto"> 将本场简历正文同时存入简历库
          </label>
          <label>补充说明 <span class="muted">（选填）</span>
            <textarea name="notes" v-model="setup.notes" rows="3" maxlength="5000" placeholder="例如：优先用 Java 举例，重点追问这个项目的并发设计"></textarea>
          </label>
          <div class="actions">
            <button id="start" type="submit" class="primary" :disabled="locked || !providers.length">开始面试 →</button>
            <small>材料和作答会保存在本站后端，并发送给所选模型。</small>
          </div>
        </fieldset>
      </form>
    </section>
    <SessionView v-else :key="current.id" :session="current" :draft="draft" :supplements="supplements" :logs="logs"
      :busy="busy" :locked="locked" :supports-recognition="supportsRecognition" :dictating="dictating"
      :stopping="stopping" :mic-message="micMessage" :coach-open="coachOpen" :materials-open="materialsOpen"
      @draft="updateDraft" @supplement="(field, value) => supplements[field] = value"
      @open-materials="materialsOpen = $event" @files="queueAttachments" @submit="submit" @action="handleAction" @play="play" />
  </main>
</template>
