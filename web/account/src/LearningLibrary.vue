<script setup>
import {nextTick, onMounted, ref, watch} from 'vue';
import {workspaceRequest} from './workspace-api';

const documents = ref([]);
const providers = ref([]);
const selected = ref('');
const provider = ref('');
const question = ref('');
const busy = ref(false);
const message = ref('');
const error = ref(false);
const result = ref(null);
const answer = ref(null);
watch([question, selected, provider], () => { result.value = null; });

async function perform(action) {
  busy.value = true;
  error.value = false;
  message.value = '';
  try { await action(); }
  catch (failure) { error.value = true; message.value = failure.message; }
  finally { busy.value = false; }
}
async function load() {
  documents.value = await workspaceRequest('/library/documents');
}
onMounted(() => perform(async () => {
  [documents.value,providers.value] = await Promise.all([workspaceRequest('/library/documents'),workspaceRequest('/providers')]);
  provider.value = providers.value[0]?.name || '';
}));

function upload(event) {
  const file = event.target.files[0];
  event.target.value = '';
  if (!file) return;
  void perform(async () => {
    result.value = null;
    message.value = '正在提取 PDF 文字并建立索引…';
    const doc = await workspaceRequest('/library/documents','POST',file,{
      'Content-Type':'application/pdf', 'X-Document-Name':encodeURIComponent(file.name),
    });
    await load();
    selected.value = doc.id;
    message.value = 'PDF 已入库，可以提问。';
  });
}
function remove(doc) {
  if (!window.confirm(`删除学习资料「${doc.name}」？`)) return;
  void perform(async () => {
    await workspaceRequest('/library/documents/' + doc.id,'DELETE');
    if (selected.value === doc.id) selected.value = '';
    result.value = null;
    await load();
  });
}
function search() {
  void perform(async () => {
    result.value = null;
    result.value = await workspaceRequest('/library/ask','POST',{
      question:question.value, provider:provider.value || null, document_id:selected.value || null,
    });
    await nextTick();
    answer.value?.focus({preventScroll:true});
    answer.value?.scrollIntoView({block:'start'});
  });
}
const pdf = (id,page) => '/api/workspace/library/documents/' + encodeURIComponent(id) + '/pdf' + (page ? '#page=' + page : '');
</script>

<template>
  <main class="workspace-shell tools-shell">
    <h1>PDF 学习资料库</h1>
    <p>上传学习资料，围绕内容提问，并打开引用所在的 PDF 页。</p>
    <p v-if="message" class="status" :data-error="error" role="status">{{ message }}</p>
    <section class="tools-panel">
      <h2>我的资料</h2>
      <label class="upload-label">上传 PDF <input type="file" accept=".pdf,application/pdf" :disabled="busy" @change="upload"></label>
      <small>支持文字和扫描件。每份最多 10 MB、8 页，每个账号最多 20 份。</small>
      <p v-if="!busy && !documents.length">还没有资料。上传第一份 PDF 后，试着问「文档中如何解释某个概念？」</p>
      <ul v-if="documents.length" class="seeker-list">
        <li v-for="doc in documents" :key="doc.id">
          <span><a :href="pdf(doc.id)" target="_blank" rel="noopener">{{ doc.name }}</a><small>{{ doc.pages }} 页 · {{ doc.chunks }} 个片段</small></span>
          <button :disabled="busy" type="button" @click="remove(doc)">删除</button>
        </li>
      </ul>
    </section>
    <form class="tools-panel" @submit.prevent="search">
      <fieldset :disabled="busy || !documents.length">
        <legend>检索与问答</legend>
        <small v-if="!providers.length">无需模型即可检索原文。要生成回答，请<a href="/?view=model">配置模型</a>。</small>
        <div class="match-fields">
          <label>检索范围<select v-model="selected"><option value="">我的全部资料</option>
            <option v-for="doc in documents" :key="doc.id" :value="doc.id">{{ doc.name }}</option>
          </select></label>
          <label>回答模型<select v-model="provider"><option value="">仅检索片段</option>
            <option v-for="item in providers" :key="item.name" :value="item.name">{{ item.label || item.name }} · {{ item.model }}</option>
          </select></label>
        </div>
        <label>问题<textarea v-model.trim="question" required minlength="2" maxlength="1200" rows="3"></textarea></label>
        <button class="primary" type="submit">{{ busy ? '正在处理…' : provider ? '提问并查看引用' : '检索原文' }}</button>
      </fieldset>
    </form>
    <section v-if="result" ref="answer" tabindex="-1" class="tools-panel journey-target" aria-live="polite">
      <h2>{{ result.answer ? '回答与来源' : '检索结果' }}</h2>
      <p v-if="result.answer" class="source-text">{{ result.answer }}</p>
      <p v-else-if="result.status === 'generation_failed'">模型暂时未能生成回答，可先查看命中的片段。</p>
      <p v-else-if="result.status === 'no_match'">当前范围没有匹配片段。</p>
      <article v-for="item in result.sources" :key="item.number">
        <a :href="pdf(item.document_id,item.page)" target="_blank" rel="noopener">[{{ item.number }}] {{ item.name }} · 第 {{ item.page }} 页 ↗</a>
        <p class="source-text">{{ item.text }}</p>
      </article>
    </section>
  </main>
</template>
