<script setup>
import {computed, onMounted, onBeforeUnmount, ref, watch} from 'vue';
import {ChevronLeft, ChevronRight, Minus, Plus, Download, X, ExternalLink} from '@lucide/vue';
import {getDocument, GlobalWorkerOptions} from 'pdfjs-dist';
import worker from 'pdfjs-dist/build/pdf.worker.min.mjs?worker&url';
GlobalWorkerOptions.workerSrc = worker;
const props = defineProps({original:String, versionUrl:String, version:Number, title:String, attachment:Boolean, deleteOriginal:Function});
const emit = defineEmits(['close']);
const useOriginal = ref(!!props.original && props.version === 1);
const url = computed(() => useOriginal.value ? props.original : props.versionUrl);
const dialog = ref(null), sheet = ref(null), canvas = ref(null);
const page = ref(1), count = ref(0), zoom = ref(100), busy = ref(true), problem = ref('');
const assets = import.meta.env.DEV ? '/node_modules/pdfjs-dist/' : import.meta.env.BASE_URL + 'pdfjs/';
let loading, doc, drawing, resize, serial = 0;

async function draw() {
  if (!doc) return;
  const job = ++serial;
  drawing?.cancel();
  busy.value = true;
  problem.value = '';
  try {
    const pdfPage = await doc.getPage(page.value);
    if (serial !== job) return;
    const width = Math.min(860,sheet.value.clientWidth - 28) * zoom.value / 100;
    const ratio = Math.min(2, window.devicePixelRatio || 1);
    const viewport = pdfPage.getViewport({scale:width * ratio / pdfPage.getViewport({scale:1}).width});
    const element = canvas.value;
    element.width = Math.ceil(viewport.width);
    element.height = Math.ceil(viewport.height);
    element.style.width = width + 'px';
    drawing = pdfPage.render({canvas:element,viewport});
    await drawing.promise;
    if (serial === job) sheet.value.scrollTo(0,0);
  } catch {
    if (serial === job) problem.value = props.attachment ? '此页无法显示，请下载原件查看。' : '此页无法显示，请在新标签页查看或下载 PDF。';
  } finally {
    if (serial === job) busy.value = false;
  }
}
async function load() {
  ++serial;
  drawing?.cancel();
  loading?.destroy();
  doc = null;
  page.value = 1;
  count.value = 0;
  zoom.value = 100;
  problem.value = '';
  busy.value = true;
  const task = getDocument({url:url.value, isEvalSupported:false,
    cMapUrl:assets+'cmaps/', cMapPacked:true, standardFontDataUrl:assets+'standard_fonts/', wasmUrl:assets+'wasm/'});
  loading = task;
  try {
    const pdf = await task.promise;
    if (task !== loading) return;
    doc = pdf;
    count.value = doc.numPages;
    await draw();
  } catch {
    if (task !== loading) return;
    problem.value = props.attachment ? '无法读取 PDF，请检查文件是否损坏或加密。' : '无法打开文件，请在新标签页查看或直接下载。';
    busy.value = false;
  }
}
watch(url,load);
watch([page, zoom],draw);
onMounted(() => {
  dialog.value.showModal();
  resize = new ResizeObserver(draw);
  resize.observe(sheet.value);
  load();
});
onBeforeUnmount(() => {
  ++serial;
  resize?.disconnect();
  drawing?.cancel();
  const task = loading;
  loading = null;
  task?.destroy();
});
</script>
<template>
  <dialog class="studio preview-modal" ref="dialog" :aria-label="attachment?'附件 PDF 预览':'简历 PDF 预览'" @close="emit('close')">
    <header>
      <h2 :title="title">{{ title }}</h2>
      <a v-if="!attachment" class="plain" :href="url" target="_blank" rel="noopener" aria-label="新标签页打开" title="新标签页打开"><ExternalLink/></a>
      <button v-if="attachment && deleteOriginal" class="delete-original" @click="deleteOriginal()">删除原件</button>
      <a class="solid" :href="attachment ? url : url + '&download=true'" download><Download/>下载 PDF</a>
      <button class="plain" aria-label="关闭预览" @click="dialog.close()"><X/></button>
    </header>
    <div class="preview-bar">
      <div class="switch" v-if="original">
        <button :aria-pressed="useOriginal" @click="useOriginal=true">上传原件</button>
        <button :aria-pressed="!useOriginal" @click="useOriginal=false">排版预览 v{{ version }}</button>
      </div>
      <strong v-else-if="!attachment">已保存版本 v{{ version }}</strong>
      <div class="viewer-group">
        <button class="plain" :disabled="page<=1" aria-label="上一页" @click="page--"><ChevronLeft/></button>
        <span>{{ count ? page + ' / ' + count : '—' }}</span>
        <button class="plain" :disabled="page>=count" aria-label="下一页" @click="page++"><ChevronRight/></button>
      </div>
      <div class="viewer-group">
        <button class="plain" :disabled="zoom<=50" aria-label="缩小" @click="zoom-=25"><Minus/></button>
        <button class="plain" title="恢复适宽" @click="zoom=100">{{ zoom }}%</button>
        <button class="plain" :disabled="zoom>=200" aria-label="放大" @click="zoom+=25"><Plus/></button>
      </div>
    </div>
    <div class="pdf-sheet" ref="sheet">
      <p v-if="busy || problem" role="status">{{ problem || '正在加载 PDF…' }}</p>
      <canvas ref="canvas" v-show="!problem && !busy" :aria-label="'PDF 第 ' + page + ' 页'"></canvas>
    </div>
  </dialog>
</template>
