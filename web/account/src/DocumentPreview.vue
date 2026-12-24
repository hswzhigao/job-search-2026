<script setup>
import {ref,computed,onMounted,onBeforeUnmount} from 'vue';
import DocumentWorker from './note-document.worker.js?worker';
const props=defineProps({file:Object,url:String,kind:String,deleteOriginal:Function});
defineEmits(['close']);
const dialog=ref(), content=ref(), loading=ref(true), error=ref('');
const text=ref(''), html=ref(''), source=ref(false), page=ref(1);
const image=ref(''), copyStatus=ref(''), zoom=ref(false);
const controller=new AbortController();
const pageSize=30000;
const pages=computed(()=>Math.max(1,Math.ceil(text.value.length/pageSize)));
const displayed=computed(()=>text.value.slice((page.value-1)*pageSize,page.value*pageSize));
const formatted=computed(()=>!!html.value && !source.value);
const word=props.kind==='doc'||props.kind==='docx';
let worker,timer;
function finish(message='') {
  clearTimeout(timer);
  worker?.terminate();
  error.value=message;
  loading.value=false;
}
function changePage(delta){
  page.value+=delta;
  content.value.scrollTop=0;
}
async function copyImage(){
  try {
    const img=content.value.querySelector('img');
    const canvas=document.createElement('canvas');
    canvas.width=img.naturalWidth;
    canvas.height=img.naturalHeight;
    canvas.getContext('2d').drawImage(img,0,0);
    const png=new Promise((resolve,reject)=>canvas.toBlob(blob=>blob?resolve(blob):reject()));
    await navigator.clipboard.write([new ClipboardItem({'image/png':png})]);
    copyStatus.value='图片已复制';
  } catch {copyStatus.value='请右键或长按图片复制';}
}
onMounted(async()=>{
  dialog.value.showModal();
  try {
    const response=await fetch(props.url,{credentials:'same-origin',cache:'no-store',signal:controller.signal});
    if(!response.ok) throw Error();
    const buffer=await response.arrayBuffer();
    if(controller.signal.aborted) return;
    if(props.kind==='image'){
      const type=props.file.name.split('.').pop().toLowerCase().replace(/^jpg$/,'jpeg');
      image.value=URL.createObjectURL(new Blob([buffer],{type:'image/'+type}));
      return;
    }
    worker=new DocumentWorker();
    timer=setTimeout(()=>finish('解析耗时较长，请下载原件查看。'),20000);
    worker.onerror=()=>finish('预览组件加载失败，请刷新重试或下载原件。');
    worker.onmessage=({data})=>{
      text.value=data.text||'';
      html.value=data.html||'';
      finish(data.error);
    };
    worker.postMessage({kind:props.kind,buffer},[buffer]);
  } catch {
    if(!controller.signal.aborted) finish('附件读取失败，请检查登录状态或刷新后重试。');
  }
});
onBeforeUnmount(()=>{
  controller.abort();
  clearTimeout(timer);
  worker?.terminate();
  if(image.value) URL.revokeObjectURL(image.value);
});
</script>
<template>
  <dialog class="note-view" ref="dialog" aria-label="附件预览" @close="$emit('close')">
    <header>
      <h2 :title="file.name">{{file.name}}</h2>
      <button v-if="deleteOriginal" class="delete-original" @click="deleteOriginal()">删除原件</button>
      <a :href="url" download>下载原件</a>
      <button autofocus @click="dialog.close()">关闭</button>
    </header>
    <div class="view-tools" v-if="!loading && !error">
      <template v-if="image">
        <button @click="zoom=!zoom">{{zoom?'适应窗口':'原始大小'}}</button>
        <button @click="copyImage">复制图片</button>
        <span role="status">{{copyStatus}}</span>
      </template>
      <template v-else>
        <span>{{word?'Word 正文 · 排版以原件为准':kind==='markdown'?'Markdown':'文本'}} · {{text.length.toLocaleString()}} 字符</span>
        <button v-if="html" @click="source=!source;changePage(1-page)">{{formatted?'查看源码':'排版预览'}}</button>
        <template v-if="!formatted && pages>1">
          <button :disabled="page===1" @click="changePage(-1)">上一页</button>
          <span>{{page}} / {{pages}}</span>
          <button :disabled="page===pages" @click="changePage(1)">下一页</button>
        </template>
      </template>
    </div>
    <div ref="content" class="view-content" tabindex="0">
      <p v-if="loading || error" role="status">{{error || '正在读取附件…'}}</p>
      <img v-if="image" :class="{original:zoom}" :src="image" :alt="file.name" @load="finish()" @error="finish('图片无法显示，请下载原件。')" @click="zoom=!zoom"/>
      <!-- Only the worker's restricted Markdown renderer produces HTML. -->
      <div v-else-if="formatted" class="note-markdown" v-html="html"></div>
      <pre v-else-if="!loading && !error">{{displayed}}</pre>
    </div>
  </dialog>
</template>
