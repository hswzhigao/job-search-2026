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
const goals = [
  ['综合优化','优先改进最影响阅读的内容，写清做了什么、如何做、有什么依据。'],
  ['突出项目贡献','聚焦项目经历，区分个人动作与团队成果，保留技术取舍和验证方式。'],
  ['精简表达','删去重复措辞、空泛评价和无意义的开场，保留事实与限定条件。'],
  ['匹配岗位','针对给定岗位，用简历中已有的经历回应岗位要求，避免堆砌关键词。'],
];
const goal = ref(0);
const candidate = ref(null);
const generating = ref(false);
const reviewPanel = ref(null);
const selected = computed(() => candidate.value?.edits.filter(e => e.use) || []);
const stale = computed(() => candidate.value && candidate.value.source !== form.text);
const preview = computed(() => {
  if (!candidate.value) return '';
  let cursor = 0, output = '';
  for (const edit of selected.value) {
    output += candidate.value.source.slice(cursor,edit.start) + edit.after;
    cursor = edit.end;
  }
  return output + candidate.value.source.slice(cursor);
});
const invalid = computed(() => stale.value || !selected.value.length || preview.value.length > 30000
  || selected.value.some(e => !e.after.trim()) || preview.value === form.text);
function discard() {
  if (window.confirm('丢弃本轮建议和手动调整？正文会保留。')) candidate.value = null;
}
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
  const request = '请核对以下问题，仅按原文事实修改，不虚构成果、数字或经历。无法确认的内容只在理由中说明。\n' + issues.join('\n');
  const next = [rewrite.instruction,request].filter(Boolean).join('\n\n');
  panel.value = 'ai';
  if (!rewrite.instruction.includes(request)) {
    if (next.length <= 4900) rewrite.instruction = next;
    else window.alert('修改要求已接近 4900 字，请精简后再带入建议。');
  }
  nextTick(() => suggestions.value?.querySelector('textarea')?.focus());
}
function focusText() {
  panel.value = 'edit';
  nextTick(() => editor.value?.querySelector('textarea')?.focus());
}
const changed = computed(() => form.title !== (record.value?.selected.title || '') || form.text !== (record.value?.text || ''));
const dirty = computed(() => changed.value || !!candidate.value?.edits.length);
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
  goal.value = 0;
  brief.value = null;
  rewrite.instruction = rewrite.template = '';
}
function useCandidate() {
  if (invalid.value) return;
  panel.value = 'edit';
  form.text = preview.value;
  candidate.value = null;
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
  candidate.value = null;
}
function draft() {
  record.value = null;
  panel.value = 'edit';
  resetInstructions();
  rememberSelection();
  candidate.value = null;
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
    goal.value = 3;
    rememberSelection();
    if (providers.value.some(item => item.name === data.provider)) rewrite.provider = data.provider;
    rewrite.instruction = '请根据以下建议调整简历，仅使用已有事实，缺少数据请在理由中说明。\n' + data.edits.join('\n');
    if (params.get('from') === 'match') {
      panel.value = 'ai';
      await nextTick();
      suggestions.value?.scrollIntoView({block:'start'});
    }
  }
}));
function save(fromReview = false) {
  if (fromReview && (invalid.value || !form.title.trim())) return;
  if (!fromReview && candidate.value?.edits.length && !window.confirm('本次只保存编辑区的正文，未载入的 AI 草稿会被丢弃，继续吗？')) return;
  return run(async () => {
    const current = record.value;
    const result = await (current
      ? workspaceRequest('/resumes/' + current.id,'PUT',{...form,text:fromReview ? preview.value : form.text,revision:current.revision})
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
async function generate() {
  if (lock.value || !form.text.trim()) return;
  if (candidate.value?.edits.length && !window.confirm('新建议会替换本轮建议和手动调整，继续吗？')) return;
  generating.value = true;
  await run(async () => {
    const source = form.text;
    const result = await workspaceRequest('/resumes/' + record.value.id + '/rewrite','POST',{
      ...rewrite,review:true,text:source,revision:record.value.revision,
      instruction:[goals[goal.value][1],rewrite.instruction].filter(Boolean).join('\n'),
    });
    // Server offsets count Unicode code points. Locate unique fragments in JS UTF-16 instead.
    let cursor = 0;
    if (!Array.isArray(result.edits)) throw new Error("暂时无法逐条审阅，请刷新后重试。");
    const edits = result.edits.map(edit => {
      const start = source.indexOf(edit.before);
      if (start < cursor) throw new Error('正文定位失败，请重新生成。');
      cursor = start + edit.before.length;
      return {...edit,start,end:cursor,use:true};
    });
    candidate.value = {source,edits,skipped:result.skipped,goal:goals[goal.value][0]};
    await nextTick();
    reviewPanel.value?.focus();
  });
  generating.value = false;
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
          <button :aria-pressed="panel==='ai'" @click="panel='ai'"><Sparkles/>AI 改写{{ candidate?.edits.length ? ' · 有草稿' : '' }}</button>
        </div>
        <form v-show="panel==='edit'" @submit.prevent="save()">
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
            <div class="intent">
              <h2>这次想改进什么？</h2>
              <div class="choices"><button v-for="([name],i) in goals" :key="name" type="button" :aria-pressed="goal===i" @click="goal=i">{{ name }}</button></div>
              <small>{{ goals[goal][1] }}</small>
            </div>
            <label>{{ goal===3 ? '目标岗位或 JD' : '补充要求（选填）' }}
              <textarea v-model.trim="rewrite.instruction" rows="3" maxlength="4900" :required="goal===3" :placeholder="goal===3 ? '粘贴职位要求，或输入岗位名称' : '例如，重点修改支付项目，保留原有技术细节'"></textarea>
            </label>
            <label>改写模型<select v-model="rewrite.provider" required>
              <option v-for="item in providers" :key="item.name" :value="item.name">{{ item.label || item.name }} · {{ item.model }}</option>
            </select></label>
            <small v-if="rewrite.instruction.length>4900" class="invalid">请将要求精简到 4900 字以内。</small>
            <details class="reference"><summary>参考写作风格（选填）</summary>
              <textarea aria-label="参考模板" v-model.trim="rewrite.template" rows="4" maxlength="10000" placeholder="粘贴写作示例，仅参考表达风格"></textarea>
              <label class="file-pick"><Paperclip/>上传模板<input type="file" accept=".pdf,.png,.jpg,.jpeg,.webp,.txt,.md" @change="readTemplate"></label>
            </details>
            <footer class="studio-actions"><small>当前正文、要求和参考内容将发送给所选模型。</small>
              <button class="solid" :disabled="!form.text.trim() || (goal===3 && !rewrite.instruction) || rewrite.instruction.length>4900"><Sparkles/>{{ generating ? '正在分析…' : candidate ? '重新生成' : '生成修改建议' }}</button>
            </footer>
          </fieldset>
          <section v-if="candidate" ref="reviewPanel" class="review" tabindex="-1" aria-label="审阅修改">
            <h2>{{ candidate.goal }} · {{ candidate.edits.length }} 条建议</h2>
            <div v-if="stale" class="studio-actions">
              <small>正文已变动，请重新生成，避免覆盖刚才的编辑。</small>
              <button type="button" :disabled="lock" @click="discard">丢弃旧建议</button>
            </div>
            <small v-else-if="!candidate.edits.length">模型没有提出修改。可以补充目标岗位或指定一段经历再试。</small>
            <template v-else>
              <small>取消勾选即可保留原文。可直接编辑建议，请核对职责、技术与成果。{{ candidate.skipped ? '已过滤 '+candidate.skipped+' 条未通过检查的建议。' : '' }}</small>
              <fieldset :disabled="lock">
                <div class="studio-actions">
                  <span>已选 {{ selected.length }} / {{ candidate.edits.length }}</span>
                  <button type="button" class="plain" @click="candidate.edits.forEach(e=>e.use=true)">全选</button>
                  <button type="button" class="plain" @click="candidate.edits.forEach(e=>e.use=false)">全部取消</button>
                </div>
                <article v-for="(edit,i) in candidate.edits" :key="edit.start" :class="{accepted:edit.use}">
                  <label class="accept"><input type="checkbox" v-model="edit.use">采纳建议 {{ i+1 }}</label>
                  <small>{{ edit.reason }}</small>
                  <div class="comparison">
                    <div>原文<p>{{ edit.before }}</p></div>
                    <label>改写后<textarea v-model="edit.after" :disabled="!edit.use" :rows="Math.min(10,Math.max(3,Math.ceil(edit.after.length/19)))"></textarea></label>
                  </div>
                </article>
                <details class="reference"><summary>预览合并后的全文 · {{ preview.length }} 字</summary><pre>{{ preview }}</pre></details>
                <small v-if="preview.length>30000 || selected.some(e=>!e.after.trim())" class="invalid">改文不能为空，全文最多 30,000 字。</small>
                <small v-if="!form.title.trim()">请先到编辑区填写简历名称。</small>
                <small>保存将包含编辑区已有修改，保留所有历史版本。</small>
                <footer class="studio-actions">
                  <button type="button" class="plain" @click="discard">丢弃建议</button>
                  <button type="button" :disabled="invalid" @click="useCandidate">带回编辑区</button>
                  <button type="button" class="solid" :disabled="invalid || !form.title.trim()" @click="save(true)"><Check/>保存为 v{{ record.revision+1 }}</button>
                </footer>
              </fieldset>
            </template>
          </section>
        </form>
      </section>
    </div>
    <PdfPreview v-if="pdfPreview && record" :title="record.selected.title" :original="originalPdf" :version-url="pdfVersion" :version="record.selected.revision" @close="pdfPreview=false"/>
  </main>
</template>

<style scoped>
.intent,.review,.review article {display:grid;gap:12px;min-width:0}
.choices {display:flex;flex-wrap:wrap;gap:8px}
.choices [aria-pressed=true] {background:#e3f5ef;border-color:var(--teal);color:var(--teal)}
.review {margin-top:24px;border-top:1px solid var(--edge);padding-top:22px;scroll-margin:24px;outline:none}
.review article {border:1px solid var(--edge);padding:16px;border-radius:12px;overflow-wrap:anywhere;gap:8px}
.review article.accepted {border-color:#a3cfc3}
.review .accept {display:flex!important;align-items:center;color:var(--teal);cursor:pointer}
.review .accept input {width:17px;height:17px;accent-color:var(--teal)}
.comparison {display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;color:var(--muted);font-size:13px}
.comparison p,.review pre {white-space:pre-wrap;overflow-wrap:anywhere;font-family:inherit;font-size:14px;line-height:1.85;font-weight:400;background:#f4f7f7;padding:11px 14px;border-radius:9px;margin-top:7px}
.comparison label {align-content:start}
.accepted textarea {background:#f4fcf9;border-color:#b5dcd0}
@media(max-width:760px){.comparison {grid-template-columns:minmax(0,1fr)}}
</style>
