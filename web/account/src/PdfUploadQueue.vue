<script setup>
import { computed, onMounted, ref } from 'vue';
import { workspaceRequest } from './workspace-api.js';

import {FileUp} from '@lucide/vue';
defineProps({disabled:Boolean});
const emit = defineEmits(['imported','busy']);
const endpoint = '/resume-pdf-uploads';
const entries = ref([]);
const pending = ref([]);
const error = ref('');
const uploading = ref(false);
const finished = computed(() => entries.value.filter((entry) => entry.state === 'done').length);
const resumed = computed(() => pending.value.filter((job) => !entries.value.some((entry) => entry.id === job.id)));

async function loadPending() {
  try {
    pending.value = await workspaceRequest(endpoint);
  } catch (failure) {
    error.value ||= failure.message;
  }
}
onMounted(loadPending);

async function info(entry) {
  if (!entry.hash) {
    const digest = await crypto.subtle.digest('SHA-256',await entry.file.arrayBuffer());
    entry.hash = Array.from(new Uint8Array(digest), (value) => value.toString(16).padStart(2,'0')).join('');
  }
  return {filename:entry.file.name,size:entry.file.size,sha256:entry.hash};
}

async function initialize(items) {
  const files = [];
  for (const item of items) files.push(await info(item));
  const {uploads} = await workspaceRequest(endpoint,'POST',{files});
  items.forEach((item, index) => Object.assign(item,uploads[index]));
}

async function upload(entry) {
  try {
    entry.state = 'uploading';
    entry.error = '';
    const url = endpoint + '/' + entry.id;
    Object.assign(entry, await workspaceRequest(url));
    while (!entry.complete && entry.offset < entry.file.size) {
      const current = entry.offset;
      const part = entry.file.slice(current,current + entry.chunk_bytes,'application/octet-stream');
      const next = await workspaceRequest(url + '/chunk?offset=' + current,'PUT',part,{'Content-Type':'application/octet-stream'});
      Object.assign(entry,next);
      if (entry.offset <= current && !entry.complete) throw new Error('上传未前进，请点重试继续。');
    }
    entry.state = 'extracting';
    const saved = await workspaceRequest(url + '/finish','POST');
    entry.resume_id = saved.id;
    entry.state = 'done';
  } catch (failure) {
    entry.state = 'failed';
    entry.error = failure.message;
  }
}

async function run(items) {
  uploading.value = true;
  emit('busy',true);
  error.value = '';
  try {
    await initialize(items);
    for (const entry of items) await upload(entry);
    const successes = items.filter((item) => item.state === 'done');
    if (successes.length) emit('imported',successes.at(-1).resume_id,entries.value.every(item => item.state === 'done'));
  } catch (failure) {
    for (const item of items) {
      item.state = 'failed';
      item.error = failure.message;
    }
  } finally {
    await loadPending();
    uploading.value = false;
    emit('busy',false);
  }
}

function choose(event) {
  const files = Array.from(event.target.files);
  event.target.value = '';
  if (!files.length) return;
  if (files.length > 5) {
    error.value = `已选择 ${files.length} 份。一次最多上传 5 份 PDF，请重新选择。`;
    return;
  }
  if (files.some((file) => !/\.pdf$/i.test(file.name) || file.size < 5 || file.size > 10 * 1024 * 1024)) {
    error.value = `已选择 ${files.length} 份。请选择大小不超过 10 MB 的有效 PDF。`;
    return;
  }
  error.value = '';
  entries.value = files.map((file,index) => ({file,key:index,offset:0,state:'queued',error:''}));
  void run(entries.value);
}

async function discard(job) {
  if (!window.confirm(`放弃「${job.filename || job.file.name}」的上传进度？`)) return;
  try {
    await workspaceRequest(endpoint + '/' + job.id,'DELETE');
    entries.value = entries.value.filter((entry) => entry.id !== job.id);
    await loadPending();
  } catch (failure) {
    error.value = failure.message;
  }
}
</script>

<template>
  <section class="pdf-queue" aria-label="批量导入 PDF">
    <label class="file-pick">
      <FileUp/>选择 PDF 简历
      <input type="file" multiple accept=".pdf,application/pdf" :disabled="disabled || uploading" @change="choose">
    </label>
    <small>最多 5 份，每份 10 MB、8 页以内。逐份上传，失败可续传。</small>
    <p v-if="error" role="alert" class="status" data-error="true">{{ error }}</p>
    <p v-if="entries.length" role="status">已选择 {{ entries.length }} 份简历 · 已完成 {{ finished }} 份</p>
    <ul v-if="entries.length" class="upload-entries">
      <li v-for="entry in entries" :key="entry.key">
        <div class="upload-file">
          <strong>{{ entry.file.name }}</strong>
          <span>{{ {queued:'等待上传',uploading:'上传中',extracting:'已上传，正在提取正文',done:'已保存',failed:'上传未完成'}[entry.state] }}</span>
        </div>
        <progress :aria-label="entry.file.name + ' 上传进度'" :value="entry.offset" :max="entry.file.size"></progress>
        <p v-if="entry.error" class="status" data-error="true">{{ entry.error }}</p>
        <div class="tools-actions" v-if="entry.state === 'failed' || entry.state === 'done'">
          <button v-if="entry.state === 'failed'" type="button" :disabled="disabled || uploading" @click="run([entry])">重试并续传</button>
          <button v-if="entry.state === 'failed' && entry.id" type="button" :disabled="disabled || uploading" @click="discard(entry)">放弃</button>
          <button v-if="entry.state === 'done'" type="button" :disabled="disabled || uploading" @click="emit('imported',entry.resume_id)">打开简历</button>
        </div>
      </li>
    </ul>
    <div v-if="resumed.length">
      <p>未完成的 PDF 可在 24 小时内重选同一文件继续上传。</p>
      <ul class="upload-entries">
        <li v-for="job in resumed" :key="job.id">
          <div class="upload-file"><strong>{{ job.filename }}</strong><span>{{ Math.round(job.offset / job.size * 100) }}%</span></div>
          <button type="button" :disabled="disabled || uploading" @click="discard(job)">放弃</button>
        </li>
      </ul>
    </div>
  </section>
</template>
