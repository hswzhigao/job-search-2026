<script setup>
import { loadBrief } from '../../shared/match-brief.js';
import {FileText, Plus, Upload, Search, Ellipsis, ScanSearch, Eye, Download, Trash2, PenLine, Sparkles, EyeOff, Activity, Check, X, Paperclip} from '@lucide/vue';
import ResumeCheck from './ResumeCheck.vue';
import { defineAsyncComponent, computed, onMounted, onBeforeUnmount, nextTick, reactive, ref } from 'vue';
import PdfUploadQueue from './PdfUploadQueue.vue';
import { workspaceRequest } from './workspace-api.js';

const props = defineProps({accountId:String});
const params = new URLSearchParams(location.search);
const brief = ref(null);
const editor = ref(null);
const feedback = ref(null);
const suggestions = ref(null);
const rows = ref([]);
const quota = reactive({maximum:20,used:0});
const providers = ref([]);
const record = ref(null);
const form = reactive({title:'',text:''});
const rewrite = reactive({instruction:'',template:'',provider:''});
const candidate = ref('');
const busy = ref(false);
const ready = ref(false);
const failure = ref(false);
const message = ref('');
const PdfPreview = defineAsyncComponent(() => import('./PdfPreview.vue'));
const pdfPreview = ref(false);
const panel = ref('edit');
const search = ref('');
const showUpload = ref(false);
const more = ref(null);
const list = computed(() => rows.value.filter(row => row.title.toLowerCase().includes(search.value.trim().toLowerCase())));
const uploading = ref(false);
const lock = computed(() => busy.value || uploading.value || !ready.value);
const checkKey = 'jobsearch:hide-check:' + props.accountId;
const hidden = ref(false);
try { hidden.value = localStorage.getItem(checkKey) === '1'; } catch {}
function toggleCheck() {
  hidden.value = !hidden.value;
  try { localStorage.setItem(checkKey,hidden.value ? '1' : '0'); } catch {}
}
function closeMore(event) {
  if (!more.value?.contains(event.target)) more.value?.removeAttribute('open');
}
onMounted(() => document.addEventListener('click',closeMore));
onBeforeUnmount(() => document.removeEventListener('click',closeMore));
function useChecks(issues) {
  const request = '请核对以下问题，仅按原文事实修改，不虚构成果、数字或经历。无法确认的内容请标为待核实。\n' + issues.join('\n');
  const next = [rewrite.instruction,request].filter(Boolean).join('\n\n');
  panel.value = 'ai';
  if (!rewrite.instruction.includes(request)) {
    if (next.length <= 5000) rewrite.instruction = next;
    else window.alert('修改要求已接近 5000 字，请精简后再带入建议。');
  }
  nextTick(() => suggestions.value?.querySelector('textarea')?.focus());
}
function focusText() {
  panel.value = 'edit';
  nextTick(() => editor.value?.querySelector('textarea')?.focus());
}
const changed = computed(() => form.title !== (record.value?.selected.title || '') || form.text !== (record.value?.text || ''));
const dirty = computed(() => changed.value || !!candidate.value);
const matchLink = computed(() => '/?view=match&resume=' + encodeURIComponent(record.value.id)
  + '&revision=' + record.value.selected.revision + (brief.value ? '&brief=' + encodeURIComponent(brief.value.token) : ''));
function protect(event) {
  if (!dirty.value) return;
  event.preventDefault();
  event.returnValue = '';
}
function beforeLogout(event) {
  if (dirty.value && !window.confirm('退出将放弃未保存的简历和草稿，继续吗？')) event.preventDefault();
}
function stopProtecting() {
  window.removeEventListener('beforeunload',protect);
  window.removeEventListener('workspace:beforelogout',beforeLogout);
  window.removeEventListener('workspace:logout',stopProtecting);
}
onMounted(() => {
  window.addEventListener('beforeunload',protect);
  window.addEventListener('workspace:beforelogout',beforeLogout);
  window.addEventListener('workspace:logout',stopProtecting);
});
onBeforeUnmount(stopProtecting);
function switchTo(id, select, version = select?.value) {
  if (select) select.value = record.value.selected.revision;
  if (dirty.value && !window.confirm('简历或 AI 草稿尚未保存。放弃这些修改并切换？')) return;
  return run(async () => {
    if (id) await open(id, version);
    else draft();
    showUpload.value = false;
    await nextTick();
    editor.value?.scrollIntoView({block:'start'});
  });
}
function rememberSelection() {
  const query = new URLSearchParams({view:'resumes'});
  if (record.value) {
    query.set('id',record.value.id);
    query.set('revision',record.value.selected.revision);
    if (brief.value) query.set('brief',brief.value.token);
  }
  history.replaceState(null,'','/?' + query);
}
function resetInstructions() {
  brief.value = null;
  rewrite.instruction = rewrite.template = '';
}
function useCandidate() {
  if (changed.value && !window.confirm('载入 AI 草稿将替换编辑区的正文，继续吗？')) return;
  panel.value = 'edit';
  form.text = candidate.value;
  candidate.value = '';
  editor.value?.scrollIntoView({block:'start'});
}
const pdfVersion = computed(() => record.value
  ? '/api/workspace/resumes/' + record.value.id + '/pdf?revision=' + record.value.selected.revision
  : '');
const originalPdf = computed(() => record.value?.has_original_pdf
  ? '/api/workspace/resumes/' + record.value.id + '/pdf?original=true'
  : '');
function imported(id, allDone) {
  return run(async () => {
    search.value = '';
    if (allDone) showUpload.value = false;
    await loadList();
    await open(id);
  }, '简历已入库，可查看体检建议或预览 PDF。');
}

async function run(action, success = '') {
  busy.value = true;
  failure.value = false;
  message.value = '';
  try {
    await action();
    if (success) message.value = success;
  } catch (error) {
    failure.value = true;
    message.value = error.message;
    await nextTick();
    feedback.value?.scrollIntoView({block:'center'});
  } finally {
    busy.value = false;
  }
}
async function loadList() {
  const [list, limit] = await Promise.all([workspaceRequest('/resumes'), workspaceRequest('/resume-quota')]);
  rows.value = list;
  Object.assign(quota,limit);
}
async function open(id, revision) {
  const data = await workspaceRequest('/resumes/' + encodeURIComponent(id) + (revision ? '?revision=' + encodeURIComponent(revision) : ''));
  if (id !== record.value?.id) resetInstructions();
  panel.value = 'edit';
  record.value = data;
  rememberSelection();
  form.title = record.value.selected.title;
  form.text = record.value.text;
  candidate.value = '';
}
function draft() {
  record.value = null;
  panel.value = 'edit';
  resetInstructions();
  rememberSelection();
  candidate.value = '';
  form.title = form.text = '';
}
async function reloadProviders() {
  providers.value = await workspaceRequest('/providers');
  rewrite.provider = providers.value[0]?.name || '';
}
onMounted(() => run(async () => {
  await Promise.all([loadList(), reloadProviders()]);
  ready.value = true;
  const requested = params.get('id');
  if (!requested) {
    if (rows.value.length) await open(rows.value[0].id);
    else showUpload.value = true;
    return;
  }
  if (!rows.value.some(item => item.id === requested)) throw new Error('该简历已不可用，请选择其他简历。');
  await open(requested,params.get('revision'));
  if (params.has('brief')) {
    const data = loadBrief(props.accountId, requested, params.get('brief'));
    if (!data) {
      message.value = '匹配建议已失效，仍可直接编辑简历。';
      return;
    }
    brief.value = data;
    rememberSelection();
    if (providers.value.some(item => item.name === data.provider)) rewrite.provider = data.provider;
    rewrite.instruction = '请根据以下建议调整简历，仅使用已有事实，缺少数据请标注待核实。\n' + data.edits.join('\n');
    if (params.get('from') === 'match') {
      panel.value = 'ai';
      await nextTick();
      suggestions.value?.scrollIntoView({block:'start'});
    }
  }
}));
function save() {
  if (candidate.value && !window.confirm('本次只保存编辑区的正文，未载入的 AI 草稿会被丢弃，继续吗？')) return;
  return run(async () => {
    const current = record.value;
    const result = await (current
      ? workspaceRequest('/resumes/' + current.id,'PUT',{...form,revision:current.revision})
      : workspaceRequest('/resumes','POST',form));
    search.value = '';
    await open(result.id, result.revision);
    await loadList();
  }, '简历版本已保存。');
}
function upload(event) {
  const file = event.target.files[0];
  event.target.value = '';
  if (!file) return;
  if (file.size > 10 * 1024 * 1024) {
    failure.value = true;
    message.value = '文件最大 10 MB。';
    return;
  }
  const types = {png:'image/png', jpg:'image/jpeg', jpeg:'image/jpeg', webp:'image/webp', txt:'text/plain', md:'text/markdown'};
  const mime = types[file.name.split('.').at(-1).toLowerCase()];
  return run(async () => {
    const created = await workspaceRequest('/resumes/upload','POST',file,{
      'Content-Type':mime || file.type || 'application/octet-stream','X-Resume-Filename':encodeURIComponent(file.name),
    });
    search.value = '';
    showUpload.value = false;
    await open(created.id);
    await loadList();
  }, '简历已导入并保存为 v1，请核对提取的文字。');
}
function remove() {
  if (!record.value || !window.confirm('删除这份简历及其所有版本？已开始的面试仍保留当时的材料。')) return;
  return run(async () => {await workspaceRequest('/resumes/' + record.value.id,'DELETE');draft();await loadList();}, '简历已删除。');
}
function generate() {
  if (candidate.value && !window.confirm('重新生成后会替换待确认的草稿，继续吗？')) return;
  return run(async () => {
    const result = await workspaceRequest('/resumes/' + record.value.id + '/rewrite','POST',{
      ...rewrite,text:form.text,revision:record.value.revision,
    });
    candidate.value = result.draft;
    await nextTick();
    suggestions.value?.querySelector('[readonly]')?.focus();
  });
}
async function readTemplate(event) {
  const file = event.target.files[0];
  event.target.value = '';
  if (!file) return;
  await run(async () => {
    if (file.size > 10 * 1024 * 1024) throw new Error('模板文件最大 10 MB。');
    const types = {pdf:'application/pdf',png:'image/png',jpg:'image/jpeg',jpeg:'image/jpeg',webp:'image/webp'};
    const ext = file.name.split('.').at(-1).toLowerCase();
    const text = ['txt','md'].includes(ext) ? await file.text() : (await workspaceRequest(
      '/interviews/materials/extract','POST',file,{'Content-Type':types[ext] || 'application/octet-stream'},
    )).text;
    if (text.length > 10000) throw new Error('模板文字超过 10,000 字，请截取需要参考的部分。');
    rewrite.template = text;
  });
}
function fileVersion() {
  const blob = URL.createObjectURL(new Blob([form.text], {type:'text/markdown;charset=utf-8'}));
  const link = document.createElement('a');
  link.href = blob;
  link.download = (form.title || '简历') + '.md';
  link.click();
  setTimeout(() => URL.revokeObjectURL(blob), 1000);
}
</script>

<template>
  <main class="studio">
    <header class="studio-head">
      <h1>简历管理</h1>
      <button :disabled="lock" @click="switchTo(null)"><Plus/>新建简历</button>
      <button class="solid" :disabled="lock || dirty" :aria-expanded="showUpload" @click="showUpload=!showUpload"><Upload/>上传简历</button>
    </header>
    <p v-if="message && (failure || !record)" ref="feedback" class="status" :data-error="failure" role="status">{{ message }}</p>
    <section v-show="showUpload" class="paper upload-box">
      <div class="paper-title"><h2>导入简历</h2><button class="plain" aria-label="收起上传" :disabled="uploading" @click="showUpload=false"><X/></button></div>
      <PdfUploadQueue :disabled="busy || !ready || dirty" @busy="uploading = $event" @imported="imported"/>
      <label class="file-pick"><Paperclip/>选择图片或文本
        <input type="file" :disabled="lock || dirty" accept=".png,.jpg,.jpeg,.webp,.txt,.md" @change="upload">
      </label>
      <small>支持 PNG、JPG、WebP、TXT、MD，单次 1 份。</small>
    </section>
    <div class="studio-layout resume-grid">
      <aside class="paper library-side">
        <div class="paper-title">
          <h2>我的简历</h2><a href="/?view=model" title="调整简历额度">{{ quota.used }} / {{ quota.maximum }}</a>
        </div>
        <label v-if="rows.length" class="search-cv"><Search/><input v-model="search" type="search" placeholder="搜索简历名称" aria-label="搜索简历名称"></label>
        <nav class="resume-list" aria-label="选择简历">
          <button v-for="row in list" :key="row.id" :disabled="lock" :aria-current="record?.id===row.id || undefined" @click="switchTo(row.id)">
            <FileText/><span><strong>{{ row.title }}</strong><small>v{{ row.revision }} · {{ new Date(row.updated_at).toLocaleDateString('zh-CN') }}</small></span>
          </button>
        </nav>
        <small v-if="ready && !list.length">{{ rows.length ? '没有符合的简历，试试其他名称。' : '上传文件，或在编辑区创建第一份简历。' }}</small>
        <a v-if="quota.used>=quota.maximum" href="/?view=model">已达上限，调整额度 →</a>
      </aside>
      <section class="paper cv-main journey-target" ref="editor">
        <div class="cv-title">
          <select v-if="record" aria-label="查看版本" :disabled="lock" :value="record.selected.revision" @change="switchTo(record.id,$event.target)">
            <option v-for="v in record.versions" :key="v.revision" :value="v.revision">v{{ v.revision }} · {{ new Date(v.created_at).toLocaleDateString('zh-CN') }}</option>
          </select>
          <h2 v-else>新建简历</h2>
          <div class="cv-tools" v-if="record">
            <button :disabled="lock" @click="pdfPreview=true"><Eye/>预览 PDF</button>
            <a v-if="!dirty && !lock" class="solid" :href="matchLink"><ScanSearch/>{{ brief ? '用原 JD 重新匹配' : '匹配岗位 JD' }} · v{{ record.selected.revision }}</a>
            <details ref="more" @keydown.esc="more.open=false">
              <summary aria-label="更多操作" title="更多操作"><Ellipsis/></summary>
              <div class="actions-menu" @click="more.open=false">
                <a :href="pdfVersion + '&download=true'" download><Download/>下载 v{{ record.selected.revision }} PDF</a>
                <a v-if="originalPdf" :href="originalPdf + '&download=true'" download><Download/>下载上传原件</a>
                <a v-else-if="record.filename" :href="'/api/workspace/resumes/' + record.id + '/source'"><Download/>下载原始文件</a>
                <button :disabled="!form.text" @click="fileVersion"><Download/>导出 Markdown</button>
                <button @click="toggleCheck"><component :is="hidden ? Activity : EyeOff"/>{{ hidden ? '显示简历体检' : '隐藏简历体检' }}</button>
                <button class="danger" :disabled="lock" @click="remove"><Trash2/>删除简历</button>
              </div>
            </details>
          </div>
        </div>
        <p v-if="record && record.selected.revision !== record.revision" class="status">正在查看历史版本。保存后会新增 v{{ record.revision + 1 }}，保留已有版本。</p>
        <p v-if="dirty" class="status">有未保存的内容。保存或放弃后可上传简历和匹配 JD。{{ record ? 'PDF 仅显示已保存版本。' : '' }}</p>
        <p v-else-if="message && !failure && record" class="save-feedback" role="status">{{ message }}</p>
        <ResumeCheck v-if="record && !hidden" :key="record.id + ':' + record.selected.revision" :text="form.text" :version="record.selected.revision" :changed="changed" @hide="toggleCheck" @edit="focusText" @rewrite="useChecks"/>
        <button v-if="record && hidden" class="plain restore" @click="toggleCheck"><Activity/>显示简历体检</button>
        <div class="cv-tabs" v-if="record">
          <button :aria-pressed="panel==='edit'" @click="panel='edit'"><PenLine/>编辑正文</button>
          <button :aria-pressed="panel==='ai'" @click="panel='ai'"><Sparkles/>AI 改写{{ candidate ? ' · 有草稿' : '' }}</button>
        </div>
        <form v-show="panel==='edit'" @submit.prevent="save">
          <fieldset :disabled="lock">
            <label>简历名称<input v-model.trim="form.title" maxlength="120" placeholder="例如：Java 后端工程师" required></label>
            <label>简历正文<textarea v-model="form.text" rows="13" maxlength="30000" placeholder="粘贴简历内容，或从上方上传文件…" required></textarea></label>
            <footer class="studio-actions">
              <small>{{ form.text.length }} / 30000 字</small>
              <button v-if="dirty" type="button" @click="switchTo(record?.id,undefined,record?.selected.revision)">放弃修改</button>
              <button class="solid" :disabled="!changed || !form.title || !form.text.trim()"><Check/>{{ record ? '保存为新版本' : '保存简历' }}</button>
            </footer>
          </fieldset>
        </form>
        <form v-if="record" v-show="panel==='ai'" ref="suggestions" @submit.prevent="generate">
          <p v-if="brief" class="status">已带入 v{{ brief.revision }} 的 JD 匹配建议，可在下方调整。</p>
          <p v-if="!providers.length">暂无可用模型。<a href="/?view=model" target="_blank" rel="noopener">配置模型 ↗</a> <button type="button" :disabled="busy" @click="run(reloadProviders)">刷新模型列表</button></p>
          <fieldset :disabled="lock || !providers.length">
            <label>改写模型<select v-model="rewrite.provider" required>
              <option v-for="item in providers" :key="item.name" :value="item.name">{{ item.label || item.name }} · {{ item.model }}</option>
            </select></label>
            <label>本次修改要求<textarea v-model.trim="rewrite.instruction" rows="4" maxlength="5000" required placeholder="例如，突出项目中的个人贡献和交付结果"></textarea></label>
            <details class="reference"><summary>添加参考模板（选填）</summary>
              <textarea aria-label="参考模板" v-model.trim="rewrite.template" rows="4" maxlength="10000" placeholder="粘贴栏目或版式要求"></textarea>
              <label class="file-pick"><Paperclip/>上传模板<input type="file" accept=".pdf,.png,.jpg,.jpeg,.webp,.txt,.md" @change="readTemplate"></label>
            </details>
            <footer class="studio-actions"><small>正文、要求与模板将发送给所选模型。</small>
              <button class="solid" :disabled="!form.text.trim()"><Sparkles/>{{ busy ? '正在处理…' : '生成草稿' }}</button>
            </footer>
          </fieldset>
          <template v-if="candidate">
            <label>待确认草稿<textarea :value="candidate" rows="12" readonly></textarea></label>
            <footer class="studio-actions">
              <button type="button" :disabled="lock" @click="candidate=''">丢弃草稿</button>
              <button type="button" class="solid" :disabled="lock" @click="useCandidate">载入编辑区</button>
            </footer>
          </template>
        </form>
      </section>
    </div>
    <PdfPreview v-if="pdfPreview && record" :title="record.selected.title" :original="originalPdf" :version-url="pdfVersion" :version="record.selected.revision" @close="pdfPreview=false"/>
  </main>
</template>
