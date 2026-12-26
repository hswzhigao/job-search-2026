<script setup>
import {computed, nextTick, ref, watch} from 'vue';
import {MessageCircleQuestion, X} from '@lucide/vue';
import {workspaceRequest} from './workspace-api.js';
import {guides} from './practice-help.js';
import lessons from './practice-lessons.json';

const props=defineProps({number:Number, stage:Number, threads:Object, project:Boolean, quiz:Object});
const emit=defineEmits(['openProject']);
const guide=computed(()=>guides[props.number-1]);
const lesson=computed(()=>lessons[props.number-1]);
const mode=computed(()=>props.project ? 3 : props.stage);
const day=computed(()=>(props.number-1)*3+props.stage+1);
const step=computed(()=>['对照实验','Python 实操','面试追问','项目练习'][mode.value]);
const key=computed(()=>props.quiz?.key || props.number+'-'+mode.value);
const thread=computed(()=>props.threads[key.value]??={rounds:[], question:'', pending:false, error:''});
const prompts=[
  ['我完全没懂，从 Java 类比讲起','我该先观察哪两个结果？'],
  ['我不知道第一行怎么写','怎么运行和定位报错？'],
  ['先教我怎么开头','一次只问我一道追问'],
  ['把第一步拆小一点','怎么证明项目是我做的？']
];
const material=computed(()=>{
  if(props.quiz) return props.quiz.material;
  const g=guide.value, l=lesson.value;
  return [l.topic,l.file,[
    [l.ask,...l.cases,l.why],
    [l.code,l.blank,l.python,g.demo,g.action,g.debug,'本地练习文件 interview_lab.py，独立测试 python interview_lab.py '+props.number],
    [l.oral,l.sample,l.follow,l.hint],
    [g.task,g.build,g.proof,g.transfer]
  ][mode.value].join('\n')].join('\n');
});
const panel=ref(), field=ref(), dialog=ref();
const providers=ref([]), provider=ref(''), loading=ref(false), failed=ref(false);
async function models(){
  if(loading.value) return;
  loading.value=true;
  failed.value=false;
  try{
    providers.value=await workspaceRequest('/providers');
    provider.value=providers.value[0]?.name || '';
  }catch{failed.value=true;}
  finally{loading.value=false;}
}
function open(){
  dialog.value.showModal();
  if(!providers.value.length) void models();
}
watch(key,()=>dialog.value?.close());
function bottom(){
  nextTick(()=>{if(panel.value) panel.value.scrollTop=panel.value.scrollHeight;});
}
function preset(text){
  thread.value.question=text;
  field.value.focus();
}
async function ask(){
  const t=thread.value, question=t.question.trim();
  if(!provider.value || !question || t.pending) return;
  t.pending=true;
  t.error='';
  try{
    const result=await workspaceRequest('/practice/tutor','POST',{
      lesson:props.number,stage:['experiment','python','oral','project'][mode.value],
      material:material.value,provider:provider.value,question,history:t.rounds.slice(-3)
    });
    t.rounds.push({question,reply:result.reply});
    t.question='';
    bottom();
  }catch(err){t.error=err.message;}
  finally{t.pending=false;}
}
function clear(){
  thread.value.rounds=[];
  thread.value.question='';
  thread.value.error='';
}
</script>
<template>
  <div class="tutor-bar">
    <button class="lab-outline" @click="open"><MessageCircleQuestion :size="17"/>{{ quiz?'追问本题':'我卡住了' }}</button>
    <button v-if="!quiz" class="lab-text" @click="emit('openProject')">{{ project?'返回当天练习':'练一道项目题' }} →</button>
  </div>
  <dialog ref="dialog" class="tutor" :aria-labelledby="quiz ? 'quiz-label' : 'tutor-label'" @close="thread.error=''">
    <div class="tutor-head">
      <div><strong :id="quiz ? 'quiz-label' : 'tutor-label'">跟着助教学 · {{ quiz?.topic || step }}</strong>
        <small>{{ project?'专题 '+number:'第 '+day+' 天' }} · {{ lesson.topic }} · {{ project?guide.task:lesson.title }}</small></div>
      <button class="lab-text" aria-label="关闭指导" @click="dialog.close()"><X :size="21"/></button>
    </div>
    <div class="tutor-content" ref="panel">
      <template v-if="quiz">
        <strong>{{ quiz.stem }}</strong>
        <p>{{ quiz.reason }}</p>
      </template>
      <template v-else>
      <strong>先试这一步</strong>
      <p>{{ [guide.clue,guide.action,guide.opening,guide.build][mode] }}</p>
      <details>
        <summary>{{ mode===2?'示范怎么答':mode===3?'怎么验收':'看个更小的例子' }}</summary>
        <template v-if="mode<2"><pre>{{ guide.demo }}</pre><p>{{ mode===0?lesson.why:guide.debug }}</p></template>
        <p v-else>{{ mode===2?lesson.sample:guide.proof }}</p>
      </details>
      <details v-if="mode===1 || mode===3">
        <summary>程序跑不起来？按报错排查</summary>
        <p>先在终端输入 python --version，确认使用练习环境。切换到下载目录，执行 python interview_lab.py {{ number }}。</p>
        <p>找不到文件时用 pwd 和 ls 看当前目录。ModuleNotFoundError 表示先回到“本地 Python 实操”，按准备环境的步骤安装依赖。</p>
        <p>NotImplementedError 是预留的练习。搜索 TODO {{ number }}，把整行 raise 换成自己的实现，保留缩进。AssertionError 表示某个输入没得到预期输出，先看报错最后一行。</p>
        <p>{{ guide.debug }}</p>
      </details>
      </template>
      <div v-for="(turn,i) in thread.rounds" :key="i">
        <div class="tutor-question">{{ turn.question }}</div>
        <div class="tutor-reply">{{ turn.reply }}</div>
      </div>
      <button v-if="thread.rounds.length" class="lab-text" :disabled="thread.pending" @click="clear">清空本步对话</button>
    </div>
    <form class="tutor-form" @submit.prevent="ask">
      <div v-if="!thread.rounds.length && !thread.question" class="tutor-prompts">
        <button type="button" class="lab-text" :disabled="thread.pending" v-for="prompt in quiz ? ['用 Java 类比讲解这个考点','逐项解释选项，再给我一道变式题'] : prompts[mode]" :key="prompt" @click="preset(prompt)">{{ prompt }}</button>
      </div>
      <textarea ref="field" v-model="thread.question" aria-label="问学习助教" rows="2" maxlength="1800"
        :disabled="thread.pending" placeholder="直接说没懂的地方，或粘贴脱敏后的报错和几行代码。"/>
      <p v-if="thread.error" role="alert">{{ thread.error }}</p>
      <div v-if="providers.length" class="tutor-controls">
        <select aria-label="助教模型" v-model="provider" :disabled="thread.pending" @change="clear">
          <option v-for="p in providers" :key="p.name" :value="p.name">{{ p.label || p.name }} · {{ p.model }}</option>
        </select>
        <button class="lab-primary" :disabled="thread.pending || !thread.question.trim()">{{ thread.pending?'正在分析…':thread.rounds.length?'继续追问':'发送给助教' }}</button>
      </div>
      <span v-else-if="loading">读取可用模型…</span>
      <p v-else>{{ failed?'模型列表读取失败。':'在线追问需选择模型。' }}<a href="/?view=model" target="_blank" rel="noopener">配置模型 ↗</a>
        <button type="button" class="lab-text" @click="models">刷新列表</button></p>
      <small>发送时将本步教材、问题及最近 3 轮问答交给所选模型，可能计费。本页刷新后清空对话。请勿粘贴密钥或个人资料。</small>
    </form>
  </dialog>
</template>
