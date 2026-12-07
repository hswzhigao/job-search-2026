<script setup>
import { computed, onMounted, reactive, ref } from 'vue';
import PdfUploadQueue from './PdfUploadQueue.vue';
import { workspaceRequest } from './workspace-api.js';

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
const pdfDialog = ref(null);
const pdfPreview = ref('');
const uploading = ref(false);
const pdfVersion = computed(() => record.value
  ? '/api/workspace/resumes/' + record.value.id + '/pdf?revision=' + record.value.selected.revision
  : '');
const originalPdf = computed(() => record.value?.has_original_pdf
  ? '/api/workspace/resumes/' + record.value.id + '/pdf?original=true'
  : '');
function preview(url) {
  pdfPreview.value = url;
  pdfDialog.value.showModal();
}
function imported(id) {
  return run(async () => {await loadList(); await open(id);});
}

async function run(action, success = '') {
  busy.value = true;
  failure.value = false;
  message.value = '';
  try {
    await action();
    message.value = success;
  } catch (error) {
    failure.value = true;
    message.value = error.message;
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
  record.value = await workspaceRequest('/resumes/' + id + (revision ? '?revision=' + revision : ''));
  form.title = record.value.selected.title;
  form.text = record.value.text;
  candidate.value = '';
}
function draft() {
  record.value = null;
  candidate.value = '';
  form.title = form.text = '';
}
onMounted(() => run(async () => {
  await loadList();
  providers.value = await workspaceRequest('/providers');
  rewrite.provider = providers.value[0]?.name || '';
  ready.value = true;
  const requested = new URLSearchParams(location.search).get('id');
  if (rows.value.some((item) => item.id === requested)) await open(requested);
}));
function save() {
  return run(async () => {
    const current = record.value;
    const result = await (current
      ? workspaceRequest('/resumes/' + current.id,'PUT',{...form,revision:current.revision})
      : workspaceRequest('/resumes','POST',form));
    await open(result.id);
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
    await open(created.id);
    await loadList();
  }, '简历已导入并保存为 v1，请核对提取的文字。');
}
function remove() {
  if (!record.value || !window.confirm('删除这份简历及其所有版本？已开始的面试仍保留当时的材料。')) return;
  return run(async () => {await workspaceRequest('/resumes/' + record.value.id,'DELETE');draft();await loadList();}, '简历已删除。');
}
function generate() {
  return run(async () => {
    const result = await workspaceRequest('/resumes/' + record.value.id + '/rewrite','POST',{
      ...rewrite,text:form.text,revision:record.value.revision,
    });
    candidate.value = result.draft;
  }, '改写草稿已生成。检查后可载入编辑区并保存新版本。');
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
  <div class="workspace-shell tools-shell">
    <a href="/">← 返回工作台</a>
    <h1>简历管理</h1>
    <p v-if="message" class="status" :data-error="failure" role="status">{{ message }}</p>
    <PdfUploadQueue :disabled="busy || !ready" @busy="uploading = $event" @imported="imported" />
    <dialog ref="pdfDialog" class="pdf-dialog" aria-label="简历 PDF 预览" @close="pdfPreview = ''">
      <div class="pdf-dialog-bar">
        <h2>简历 PDF 预览</h2>
        <div class="tools-actions">
          <a :href="pdfPreview" target="_blank" rel="noopener">在新标签页打开</a>
          <a :href="pdfPreview + '&download=true'" download>下载 PDF</a>
          <button type="button" @click="pdfDialog.close()">关闭</button>
        </div>
      </div>
      <iframe v-if="pdfPreview" :src="pdfPreview" title="简历 PDF 文档"></iframe>
    </dialog>
    <div class="resume-grid">
      <aside class="tools-panel" aria-label="简历列表">
        <div class="tools-actions">
          <button type="button" :disabled="busy || uploading || !ready" @click="draft">新建简历</button>
          <label class="upload-label">导入图片或文本 <input type="file" :disabled="busy || uploading || !ready" accept=".png,.jpg,.jpeg,.webp,.txt,.md" @change="upload"></label>
        </div>
        <p>已保存 {{ quota.used }} / {{ quota.maximum }} 份 · <a href="/?view=model">调整额度</a></p>
        <p v-if="ready && !rows.length">还没有简历。可以上传文件或粘贴文字新建。</p>
        <nav class="resume-list" aria-label="选择简历">
          <button v-for="row in rows" :key="row.id" type="button" :disabled="busy" :aria-current="record?.id === row.id || undefined"
                  @click="run(() => open(row.id))">
            <strong>{{ row.title }}</strong><small>v{{ row.revision }} · {{ new Date(row.updated_at).toLocaleDateString('zh-CN') }}</small>
          </button>
        </nav>
      </aside>
      <div>
        <form class="tools-panel" @submit.prevent="save">
          <fieldset :disabled="busy || !ready">
            <legend>{{ record ? '编辑简历' : '新建简历' }}</legend>
            <label v-if="record">查看版本
              <select :value="record.selected.revision" @change="run(() => open(record.id, $event.target.value))">
                <option v-for="version in record.versions" :key="version.revision" :value="version.revision">v{{ version.revision }} · {{ new Date(version.created_at).toLocaleString('zh-CN') }}</option>
              </select>
            </label>
            <label>简历名称<input v-model.trim="form.title" maxlength="120" required></label>
            <label>简历正文<textarea v-model="form.text" rows="14" maxlength="30000" required></textarea></label>
            <div v-if="record" class="pdf-version-actions">
              <button type="button" @click="preview(pdfVersion)">预览 v{{ record.selected.revision }} PDF</button>
              <a :href="pdfVersion + '&download=true'" download>下载版本 PDF</a>
              <template v-if="originalPdf">
                <button type="button" @click="preview(originalPdf)">预览上传原件</button>
                <a :href="originalPdf + '&download=true'" download>下载 PDF 原件</a>
              </template>
            </div>
            <div class="tools-actions">
              <button class="primary" type="submit">{{ record ? '保存为新版本' : '保存简历' }}</button>
              <button type="button" :disabled="!form.text" @click="fileVersion">下载 Markdown</button>
              <a v-if="record?.filename && !originalPdf" :href="'/api/workspace/resumes/' + record.id + '/source'">下载原始文件</a>
              <a v-if="record" :href="'/?view=match&resume=' + encodeURIComponent(record.id)">匹配岗位 JD</a>
              <button v-if="record" type="button" @click="remove">删除简历</button>
            </div>
          </fieldset>
        </form>
        <form v-if="record" class="tools-panel" @submit.prevent="generate">
          <fieldset :disabled="busy || !providers.length">
            <legend>AI 简历改写</legend>
            <p>使用 HR 建议与本次要求生成草稿，确认后再保存。正文会发送给所选模型。</p>
            <label>改写模型 <select v-model="rewrite.provider" required>
              <option v-for="provider in providers" :key="provider.name" :value="provider.name">{{ provider.label || provider.name }} · {{ provider.model }}</option>
            </select></label>
            <label>本次修改要求<textarea v-model.trim="rewrite.instruction" rows="3" maxlength="5000" placeholder="例如将个人 AI 项目前置，突出 Java、Redis 和实际交付结果" required></textarea></label>
            <label>参考模板（选填）<textarea v-model.trim="rewrite.template" rows="3" maxlength="10000" placeholder="粘贴模板栏目或版式要求"></textarea></label>
            <label class="upload-label">上传参考模板 <input type="file" accept=".pdf,.png,.jpg,.jpeg,.webp,.txt,.md" @change="readTemplate"></label>
            <div class="tools-actions"><button class="primary" type="submit" :disabled="!form.text.trim()">生成草稿</button></div>
          </fieldset>
          <p v-if="!providers.length">请先配置一个可用模型。<a href="/?view=model">去配置</a></p>
          <label v-if="candidate">待确认草稿<textarea :value="candidate" rows="12" readonly></textarea></label>
          <div v-if="candidate" class="tools-actions">
            <button type="button" :disabled="busy" @click="form.text = candidate; candidate = ''">载入编辑区</button>
            <button type="button" :disabled="busy" @click="candidate = ''">丢弃草稿</button>
          </div>
        </form>
      </div>
    </div>
  </div>
</template>
