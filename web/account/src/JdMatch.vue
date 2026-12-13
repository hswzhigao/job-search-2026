<script setup>
import {guides,projectFor} from './practice-help.js';
import { loadBrief, storeBrief } from "../../shared/match-brief.js";
import { computed, nextTick, onMounted, reactive, ref, watch } from 'vue';
import { workspaceRequest } from './workspace-api.js';

const resumes = ref([]);
const providers = ref([]);
const props = defineProps({accountId:String});
const form = reactive({resume_id:'',provider:'',jd:''});
const result = ref(null);
const reportPanel = ref(null);
const errorPanel = ref(null);
const handoff = ref('');
const notice = ref('');
const baseline = ref(null);
const delta = computed(() => {
  const prev = baseline.value;
  const current = result.value;
  if (!current || !Number.isFinite(prev?.score) || current.resume_id !== params.get('resume')
      || prev.provider !== form.provider || prev.jd !== current.jd || prev.revision === current.resume_revision) return null;
  return current.score - prev.score;
});
const params = new URLSearchParams(location.search);
const pinned = ref(null);
const revision = computed(() => pinned.value?.revision || resumes.value.find(row => row.id === form.resume_id)?.revision);
watch(form, () => {
  if (result.value) notice.value = '材料或模型已变更，请重新分析。';
  result.value = null;
}, {flush:'sync'});
const busy = ref(false);
const error = ref('');
const importing = ref(false);
const attachmentStatus = ref('');
const attachmentError = ref(false);
const jdLimit = 20000;
const attachmentTypes = {
  pdf:'application/pdf', png:'image/png', jpg:'image/jpeg', jpeg:'image/jpeg', webp:'image/webp',
};
const axes = [
  ['role_fit','岗位职责',40],
  ['technical_fit','技术实践',35],
  ['evidence_quality','项目证据',25],
];

onMounted(async () => {
  try {
    const [list,models] = await Promise.all([
      workspaceRequest('/resumes'),workspaceRequest('/providers'),
    ]);
    resumes.value = list;
    providers.value = models;
    const id = params.get('resume');
    const row = id ? list.find(item => item.id === id) : list[0];
    form.resume_id = row?.id || '';
    const brief = loadBrief(props.accountId, id, params.get('brief'));
    form.provider = models.find(item => item.name === brief?.provider)?.name || models[0]?.name || '';
    if (id && !row) notice.value = '原简历已不可用，请重新选择。';
    else if (row) {
      if (brief) {
        baseline.value = brief;
        form.jd = brief.jd;
        notice.value = '已带回上次的 JD，确认简历版本后重新分析。';
      } else if (params.has('brief')) notice.value = '上次的 JD 已失效，请重新粘贴。';
      const version = Number(params.get('revision'));
      if (version > 0 && version !== row.revision) {
        form.resume_id = '';
        const data = await workspaceRequest('/resumes/' + encodeURIComponent(id) + '?revision=' + version);
        pinned.value = data.selected;
        form.resume_id = id;
      }
    }
  } catch (failure) {
    error.value = failure.message;
  }
});

async function reloadProviders() {
  busy.value = true;
  try {
    providers.value = await workspaceRequest('/providers');
    form.provider = providers.value[0]?.name || '';
    error.value = form.provider ? '' : '仍未找到模型，请先保存配置。';
  } catch (failure) {
    error.value = failure.message;
  } finally {
    busy.value = false;
  }
}

async function analyze() {
  if (importing.value || busy.value) return;
  result.value = null;
  busy.value = true;
  error.value = '';
  try {
    notice.value = '';
    const data = await workspaceRequest('/jd-match','POST',{...form,resume_revision:revision.value});
    result.value = {...data,resume_id:form.resume_id,jd:form.jd};
    handoff.value = storeBrief(props.accountId, result.value, form.provider);
    await nextTick();
    reportPanel.value?.focus({preventScroll:true});
    reportPanel.value?.scrollIntoView({block:'start'});
  } catch (failure) {
    error.value = failure.message;
    await nextTick();
    errorPanel.value?.scrollIntoView({block:'center'});
  } finally {
    busy.value = false;
  }
}

async function importAttachments(files) {
  if (!files.length || importing.value || busy.value) return;
  importing.value = true;
  attachmentError.value = false;
  const failures = [];
  let imported = 0;
  try {
    for (const file of files) {
      const name = file.name || '剪贴板图片';
      attachmentStatus.value = `正在识别 ${name}…`;
      try {
        const mime = attachmentTypes[file.name.split('.').at(-1).toLowerCase()] || file.type;
        if (!Object.values(attachmentTypes).includes(mime)) throw new Error('请使用 PDF、PNG、JPEG 或 WebP 格式。');
        if (file.size > 10 * 1024 * 1024) throw new Error('单个附件最多 10 MB。');
        const {text} = await workspaceRequest('/interviews/materials/extract','POST',file,{'Content-Type':mime});
        const recognized = text.trim();
        if (!recognized) throw new Error('未识别到文字，请换一份清晰的附件。');
        const combined = [form.jd.trim(),recognized].filter(Boolean).join('\n\n');
        if (combined.length > jdLimit) throw new Error('加入后超过 20,000 字，请精简文本框内容后重试。');
        form.jd = combined;
        imported++;
      } catch (failure) {
        failures.push(`${name}：${failure.message}`);
      }
    }
    attachmentError.value = failures.length > 0;
    attachmentStatus.value = [
      imported ? `已将 ${imported} 份附件的识别文字追加到 JD，请核对后再分析。` : '',
      ...failures,
    ].filter(Boolean).join(' ');
  } finally {
    importing.value = false;
  }
}

function pasteJd(event) {
  const clipboard = event.clipboardData;
  const files = Array.from(clipboard?.files || []);
  const images = (files.length ? files : Array.from(clipboard?.items || [])
    .filter((item) => item.kind === 'file').map((item) => item.getAsFile()).filter(Boolean))
    .filter((file) => file.type.startsWith('image/'));
  if (!images.length) return;
  event.preventDefault();
  void importAttachments(images);
}

function chooseAttachments(event) {
  const files = Array.from(event.target.files);
  event.target.value = '';
  void importAttachments(files);
}
function nextUrl(edit) {
  const base = edit ? '/?view=resumes&id=' : '/mock-interview/?resume=';
  return base + encodeURIComponent(result.value.resume_id) + '&from=match&revision=' +
    result.value.resume_revision + '&brief=' + encodeURIComponent(handoff.value);
}
function showSource(id) {
  const source = document.getElementById('match-source-' + id);
  if (source) {
    source.open = true;
    source.scrollIntoView({block:'center'});
  }
}
</script>

<template>
  <main class="workspace-shell tools-shell">
    <h1>JD 匹配分析</h1>
    <p>找出岗位要求在简历中的证据、缺口和最值得先改的内容。</p>
    <p v-if="error" ref="errorPanel" class="status" data-error="true" role="alert">{{ error }}</p>
    <form class="tools-panel" @submit.prevent="analyze">
      <fieldset :disabled="busy">
        <legend>选择简历并添加招聘 JD</legend>
        <div class="match-fields">
          <div><label for="match-resume">简历</label><select id="match-resume" v-model="form.resume_id" @change="pinned = null" required>
            <option value="">选择已有简历</option>
            <option v-for="item in resumes" :key="item.id" :value="item.id">{{ item.id === form.resume_id && pinned ? pinned.title + ' · v' + pinned.revision + '（历史版本）' : item.title + ' · v' + item.revision }}</option>
          </select></div>
          <div><label for="match-provider">分析模型</label><select id="match-provider" v-model="form.provider" required>
            <option value="">选择模型</option>
            <option v-for="provider in providers" :key="provider.name" :value="provider.name">{{ provider.label || provider.name }} · {{ provider.model }}</option>
          </select></div>
        </div>
        <p v-if="!resumes.length"><a href="/?view=resumes">先上传或创建一份简历</a></p>
        <button v-if="pinned" type="button" @click="pinned = null; result = null">切换到最新版本</button>
        <p v-if="!busy && !providers.length">暂时没有可用模型。<a href="/?view=model" target="_blank" rel="noopener">配置模型 ↗</a> 后 <button type="button" @click="reloadProviders">刷新模型列表</button></p>
        <p v-if="notice" class="status" role="status">{{ notice }}</p>
        <label for="match-jd">招聘 JD · {{ form.jd.length }} / 20000</label>
        <textarea id="match-jd" v-model.trim="form.jd" rows="8" minlength="10" :maxlength="jdLimit" required
          aria-describedby="match-jd-hint" placeholder="粘贴岗位描述或截图，也可以上传 PDF" @paste="pasteJd"></textarea>
        <label class="upload-label">上传 JD 附件
          <input type="file" multiple accept="application/pdf,image/png,image/jpeg,image/webp,.pdf,.png,.jpg,.jpeg,.webp"
            :disabled="importing" @change="chooseAttachments">
        </label>
        <small id="match-jd-hint">可直接粘贴文字或截图，也可上传 PDF、PNG、JPEG 和 WebP。附件每份最多 10 MB，PDF 最多 8 页。</small>
        <p v-if="attachmentStatus" class="status" :data-error="attachmentError" role="status">{{ attachmentStatus }}</p>
        <div class="tools-actions">
          <button class="primary" :disabled="importing || !form.resume_id || !form.provider" type="submit">{{ busy ? '正在比对简历和 JD…' : '分析匹配度' }}</button>
          <small>本次简历正文和 JD 会发送给所选模型。</small>
        </div>
      </fieldset>
    </form>
    <div v-if="result" ref="reportPanel" tabindex="-1" class="tools-panel match-result journey-target" aria-live="polite">
      <div class="match-heading">
        <div><strong>{{ result.score }}</strong><span> / 100</span></div>
        <div><h2>匹配度参考</h2><p>简历 v{{ result.resume_revision }} · 根据当前材料估计</p></div>
      </div>
      <p v-if="delta !== null" class="status">同一 JD 和模型选项下，v{{ baseline.revision }} 为 {{ baseline.score }} 分，本次{{ delta === 0 ? '持平' : (delta > 0 ? '提高 ' : '降低 ') + Math.abs(delta) + ' 分' }}。模型评分会有波动，请结合原文核对。</p>
      <p>{{ result.summary }}</p>
      <div class="tools-actions journey-links">
        <a :href="nextUrl(true)">{{ handoff ? '按建议修改简历' : '打开简历' }} →</a>
        <a :href="nextUrl(false)">{{ handoff ? '带着 JD 和追问去面试' : '用此版本模拟面试' }} →</a>
      </div>
      <small v-if="!handoff">浏览器未能暂存材料，请先复制 JD 和建议。</small>
      <ul class="match-axes">
        <li v-for="[key,label,weight] in axes" :key="key">
          <label>{{ label }} <span>{{ result[key] }} / 100 · 权重 {{ weight }}%</span>
            <progress :value="result[key]" max="100"></progress>
          </label>
        </li>
      </ul>
      <div class="match-fields match-findings">
        <section><h3>简历已有的证据</h3>
          <ul v-if="result.matched.length"><li v-for="item in result.matched" :key="item.requirement"><strong>{{ item.requirement }}</strong><p>{{ item.evidence }} <a v-if="item.evidence_id" @click.prevent="showSource(item.evidence_id)" :href="'#match-source-' + item.evidence_id">[{{ item.evidence_id }}]</a></p></li></ul>
          <p v-else>当前简历缺少可对应的证据。</p>
        </section>
        <section><h3>岗位要求的缺口</h3>
          <ul v-if="result.gaps.length"><li v-for="item in result.gaps" :key="item.requirement"><strong>{{ item.requirement }}</strong><p>{{ item.next_step }}</p>
            <a v-if="projectFor(item.requirement)" :href="'/ai-agent-sprint/#project-'+projectFor(item.requirement)">想补这项？练习「{{ guides[projectFor(item.requirement)-1].task }}」 →</a></li></ul>
          <p v-else>当前分析未发现明显缺口。</p>
        </section>
      </div>
      <section v-if="result.sources?.length">
        <h3>本次检索的简历原文</h3>
        <details v-for="source in result.sources" :id="'match-source-' + source.id" :key="source.id">
          <summary>{{ source.id }}</summary>
          <p class="source-text">{{ source.text }}</p>
        </details>
      </section>
      <h3>优先修改</h3>
      <ol><li v-for="edit in result.edits" :key="edit">{{ edit }}</li></ol>
      <h3>可能追问</h3>
      <ul><li v-for="topic in result.interview_topics" :key="topic">{{ topic }}</li></ul>
    </div>
  </main>
</template>
