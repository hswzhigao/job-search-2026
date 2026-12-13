<script setup>
import {ref, onMounted, onBeforeUnmount} from 'vue';
import {ArrowRight, Mic, Square} from '@lucide/vue';
import {workspaceRequest} from './workspace-api.js';

const props=defineProps({lesson:Object,entry:Object,number:Number,last:Boolean});
defineEmits(['next']);
const e=props.entry;
const providers=ref([]), provider=ref(''), busy=ref(false), message=ref('');
onMounted(async()=>{
  try {
    providers.value=await workspaceRequest('/providers');
    provider.value=providers.value[0]?.name || '';
  } catch { message.value='模型列表暂不可用，仍可自行对照。'; }
});
const recording=ref(false), clip=ref(''), seconds=ref(0);
let recorder, timer, disposed=false;
function stop(){
  if(recorder?.state==='recording') recorder.stop();
  recorder?.stream.getTracks().forEach(track=>track.stop());
  clearInterval(timer);
  recording.value=false;
}
onBeforeUnmount(()=>{
  disposed=true;
  stop();
  if(clip.value) URL.revokeObjectURL(clip.value);
});
async function record(){
  message.value='';
  let stream;
  try {
    if(!window.MediaRecorder) throw Error();
    stream=await navigator.mediaDevices.getUserMedia({audio:true});
    if(disposed || recording.value){stream.getTracks().forEach(t=>t.stop());return;}
    const chunks=[];
    recorder=new MediaRecorder(stream);
    recorder.ondataavailable=event=>chunks.push(event.data);
    recorder.onstop=()=>{
      if(disposed) return;
      if(clip.value) URL.revokeObjectURL(clip.value);
      clip.value=URL.createObjectURL(new Blob(chunks,{type:chunks[0]?.type}));
    };
    recorder.start();
    seconds.value=0;
    recording.value=true;
    timer=setInterval(()=>{if(++seconds.value>=90) stop();},1000);
  } catch {
    stream?.getTracks().forEach(t=>t.stop());
    message.value='未能录音。可直接口述，再把要点写下来。';
  }
}
function editAnswer(){
  e.feedback=null;
  e.second=null;
  e.response='';
  e.compare=false;
}
async function coach(second=false){
  busy.value=true;
  message.value='';
  const feedback=second?'second':'feedback';
  try {
    e[feedback]=await workspaceRequest('/practice/coach','POST',{
      lesson:props.number,provider:provider.value,answer:e.answer,
      ...(second?{followup:e.feedback.question,response:e.response}:{})
    });
    if(!second){ e.response=''; e.second=null; }
  } catch(err) { message.value=err.message; }
  finally { busy.value=false; }
}
function compare(){
  e.compare=true;
  if(e.done && Date.now()-e.done>=86400000) e.retested=Date.now();
}
function finish(){
  e.done ||= Date.now();
  e.blind=false;
}
</script>
<template>
  <section>
    <h3>{{ lesson.oral }}</h3>
    <p>先讲 60–90 秒。说清输入、观察到的差异、原因和一个没解决的问题。</p>
    <button class="lab-outline" v-if="!recording" @click="record"><Mic :size="17"/>{{ clip?'重新录音':'录音练习' }}</button>
    <button class="lab-outline" v-else @click="stop"><Square :size="16"/>结束录音 · {{ seconds }} 秒</button>
    <audio v-if="clip && !recording" controls :src="clip"/>
    <p class="lab-fine">录音仅在当前页面回听，离开本步骤即丢弃。也可以只写文字。</p>
    <button v-if="e.blind" class="lab-primary" :disabled="recording" @click="e.blind=false">查看上一次的回答</button>
    <template v-else>
      <textarea v-model="e.answer" :disabled="busy" maxlength="2400" rows="4" aria-label="我的回答" placeholder="用自己的话写下关键句。不要粘贴个人简历、密钥或公司数据。" @input="editAnswer"></textarea>
      <button v-if="!e.compare" class="lab-primary" :disabled="recording || (!clip && !e.answer.trim())" @click="compare">对照示范，接一道追问</button>
      <div v-if="e.compare" class="lab-note">
        <strong>示范 · 听听自己漏了哪一句</strong>
        <p>{{ lesson.sample }}</p>
        <strong>追问　{{ lesson.follow }}</strong>
        <details><summary>想过再看提示</summary>{{ lesson.hint }}</details>
      </div>
      <details v-if="e.compare" :open="!!e.feedback">
        <summary>可选 · 请 AI 针对我的文字追问</summary>
        <p>点击点评才会把本轮文字发给所选模型，可能计费。录音不会上传。模型建议请对照源码核实。</p>
        <div v-if="providers.length" class="lab-line">
          <select v-model="provider" :disabled="busy" aria-label="教练模型"><option v-for="p in providers" :key="p.name" :value="p.name">{{ p.label || p.name }} · {{ p.model }}</option></select>
          <button class="lab-outline" @click="coach()" :disabled="busy || !e.answer.trim()">点评文字回答</button>
        </div>
        <a v-else href="/?view=model">配置模型 ↗</a>
        <p v-if="busy" role="status">正在核对项目事实…</p>
        <template v-if="e.feedback">
          <p>说对了什么　{{ e.feedback.accurate }}</p><p>建议补充　{{ e.feedback.correction }}</p>
          <strong>{{ e.feedback.question }}</strong>
          <textarea rows="3" maxlength="2400" v-model="e.response" :disabled="busy" aria-label="回答 AI 追问" @input="e.second=null"/>
          <button class="lab-outline" @click="coach(true)" :disabled="busy || !e.response.trim()">点评追问回答</button>
          <template v-if="e.second"><p>{{ e.second.accurate }}</p><p>{{ e.second.correction }}</p><p>留到下次　{{ e.second.question }}</p></template>
        </template>
      </details>
      <template v-if="e.compare">
        <textarea rows="2" v-model="e.note" maxlength="600" aria-label="复盘" placeholder="写下你对追问的回答，或下次要补的一句话。"/>
        <button class="lab-primary" :disabled="busy || recording || !e.note?.trim()" @click="finish(); $emit('next')">{{ last?'去换题复测':'保存复盘并继续' }} <ArrowRight :size="16"/></button>
      </template>
    </template>
    <p v-if="message" role="alert">{{ message }}</p>
  </section>
</template>
