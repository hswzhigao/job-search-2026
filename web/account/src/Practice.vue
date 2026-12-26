<script setup>
import {computed, nextTick, onMounted, reactive, ref, watch} from 'vue';
import {ArrowRight, Check, Play, RotateCcw, Volume2, FlaskConical} from '@lucide/vue';
import lessons from './practice-lessons.json';
import {workspaceRequest} from './workspace-api.js';
import {attachWorkspaceListening} from '../../shared/workspace-listening.js';
import PracticeHelp from './PracticeHelp.vue';
import {guides} from './practice-help.js';
import DailyQuiz from './DailyQuiz.vue';
import CodeLab from './CodeLab.vue';
import OralPractice from './OralPractice.vue';

const props = defineProps({account:String});
const key = 'jobsearch:practice:v1:' + props.account;
const summary = 'jobsearch:learning-progress:agent-lab:' + props.account;
const warning = ref('');
let saved;
try { saved = JSON.parse(localStorage.getItem(key)); } catch {}
const book = reactive(saved || {
  page:1, entries:lessons.map(()=>({stage:0, guess:null, rows:[null,null], fill:'', answer:'', response:''})),
  answers:[], last:null
});
book.daily ||= {first:{},latest:{},sessions:{}};
const threads = reactive({});
const project = ref(/^#project-[1-7]$/.test(location.hash));
const evidence = computed(()=>entry.value?.evidence);
const guide = computed(()=>guides[n.value-1]);
const draft = computed(()=>{
  const e=evidence.value;
  return e?.work?.trim() && e?.test?.trim() && e?.limit?.trim() && e?.reply?.trim()
    ? ['个人练习项目 · '+guide.value.task,e.work.trim(),e.test.trim(),'限制与改进 · '+e.limit.trim()].join('\n') : '';
});
function readHash() {
  const h = location.hash;
  project.value = /^#project-[1-7]$/.test(h);
  if (project.value || /^#lab-[1-7]$/.test(h)) book.page = Number(h.slice(-1));
  if (h === '#review') book.page = 8;
}
readHash();
const n = computed(()=>book.page);
const lesson = computed(()=>lessons[n.value-1]);
const entry = computed(()=>book.entries[n.value-1]);
const marks = item=>[!!item.rows[0], !!(item.tested && item.passed), !!item.done];
const progress = computed(()=>book.entries.flatMap(marks).filter(Boolean).length);
const unfinished = computed(()=>book.entries.findIndex(item=>marks(item).includes(false)));
const finished = computed(()=>book.entries.filter(item=>item.done).length);
const due = computed(()=>book.entries.findIndex(item=>item.done && Date.now()-item.done>=86400000 && !item.retested));
const missing = computed(()=>book.entries.findIndex(item=>!item.done));
const link = page=>page===8 ? '#review' : (project.value?'#project-':'#lab-')+page;
const started = computed(()=>book.entries.some(e=>e.stage!==0 || e.guess!==null || e.fill || e.answer || e.tested || e.done || e.evidence) || book.answers.length || Object.keys(book.daily.first).length);
function save() {
  try {
    localStorage.setItem(key,JSON.stringify(book));
    if(started.value) localStorage.setItem(summary,JSON.stringify({completed:progress.value,resume:link(n.value)}));
  } catch { warning.value='浏览器存储不可用，刷新前请自行复制笔记。'; }
}
function prepareEvidence(){
  if(project.value && entry.value) entry.value.evidence ||= {};
}
prepareEvidence();
watch(project,save);
watch(book,save,{deep:true,immediate:true});
const steps = ['对照实验','Python 实操','面试追问'];
const ran = computed(()=>entry.value.rows.every(Boolean));
const panel = ref();
const roadmap = ref();
function showActive(){
  const nav=roadmap.value, active=nav.querySelector('[aria-current]');
  if(active && nav.scrollWidth>nav.clientWidth) nav.scrollLeft=active.offsetLeft-nav.offsetLeft-8;
}
watch(n,()=>nextTick(showActive));
function focusPanel() {
  window.BackgroundAudio?.stop();
  panel.value?.focus({preventScroll:true});
  window.scrollTo(0,0);
}
function go(page,openProject=false) {
  project.value=openProject;
  book.page=page;
  prepareEvidence();
  history.replaceState(null,'',link(page));
  focusPanel();
}
function step(index) {
  entry.value.stage=index;
  focusPanel();
}
function next() {
  const nextPage = book.entries.findIndex((item,i)=>!item.done && i>=n.value);
  go(nextPage>=0 ? nextPage+1 : missing.value>=0 ? missing.value+1 : 8);
}
const busy = ref(false);
async function run() {
  const record=entry.value, number=n.value;
  busy.value=true;
  record.error='';
  try {
    const results=await Promise.all([0,1].map(variant=>
      workspaceRequest('/practice/run','POST',{lesson:number,case:variant})));
    record.rows=results.map(result=>result.rows);
  } catch(e) { record.error=e.message; }
  finally { busy.value=false; }
}
function check() {
  const expected=lesson.value.answer, input=entry.value.fill.trim();
  entry.value.incorrect=expected!==input && !(expected==='0.42' && Number(input)===0.42);
  if(!entry.value.incorrect) entry.value.passed=true;
}
const audio=ref(false);
function listen(){window.BackgroundAudio.show();}
onMounted(async()=>{
  window.addEventListener('hashchange',()=>{
    readHash();
    prepareEvidence();
    focusPanel();
  });
  showActive();
  const player=await attachWorkspaceListening(props.account,()=>{
    const item=lesson.value;
    return item ? [{label:item.title,text:[item.why,item.java,item.python,item.oral,item.sample].join('\n')}] : [];
  }).catch(()=>null);
  audio.value=!!player;
});
const quizIndex = computed(()=>book.answers.length);
const score = computed(()=>book.answers.filter((value,i)=>value===lessons[i].quiz[2]).length);
function grade(i) {
  const index=quizIndex.value;
  book.answers.push(i);
  const item=book.entries[index];
  if(item.done && Date.now()-item.done>=86400000) item.retested=Date.now();
}
function retry() {
  book.last=score.value;
  book.answers=[];
  focusPanel();
}
function resumeGap(){
  const i=unfinished.value;
  book.entries[i].stage=marks(book.entries[i]).indexOf(false);
  go(i+1);
}
function stepBack(i) {
  book.entries[i].stage=0;
  go(i+1);
}
function retryOral(index) {
  book.entries[index].stage=2;
  book.entries[index].compare=false;
  book.entries[index].blind=!!book.entries[index].answer.trim();
  go(index+1);
}
</script>

<template>
<div class="lab-shell">
  <header class="sprint-hero">
    <div><h1>Java 转 AI · 21 天项目实战</h1>
      <p>7 个专题，每个用 3 天。先看懂现象，再自己写代码，最后练面试追问。中断后随时接着练。</p>
    </div>
    <a href="./advanced.html">原七天训练与记录 ↗</a>
  </header>
  <p v-if="warning" role="alert">{{ warning }}</p>
  <div class="lab-layout">
    <aside>
      <div class="lab-count"><strong>练习进度</strong><span>{{ progress }} / 21 项</span></div>
      <progress max="21" :value="progress" aria-label="练习进度"/>
      <nav ref="roadmap" aria-label="项目实战目录">
        <button v-for="(item,i) in lessons" :key="i" :aria-current="n===i+1?'step':null" @click="go(i+1)">
          <b><Check v-if="marks(book.entries[i]).every(Boolean)" :size="16"/><template v-else>0{{ i+1 }}</template></b>
          <span>{{ item.topic }}<small>第 {{ i*3+1 }}–{{ i*3+3 }} 天 · {{ marks(book.entries[i]).filter(Boolean).length }}/3</small></span>
        </button>
        <button :aria-current="n===8?'step':null" @click="go(8)"><b><RotateCcw :size="16"/></b>换题复测</button>
      </nav>
      <details class="lab-plan">
        <summary>21 天怎么练？</summary>
        <p>第 1–6 天 · 接口与切分<br>从 Spring 的入参校验过渡到 Python，亲手写出一个滑动窗口。</p>
        <p>第 7–15 天 · 检索与评估<br>解释术语、同义改写和无答案三种情况，查出一次漏召回的原因。</p>
        <p>第 16–21 天 · 工作流与恢复<br>演示引用造假、工具超时和人工接管。最后做一次岗位验收。</p>
        <p>每个专题先预测，次日关掉 AI 补函数，最后录音。卡住时只让 AI 提示一处，关掉提示重写。天数只是建议。</p>
        <button class="lab-text" @click="go(8)">查看岗位验收 →</button>
      </details>
    </aside>
    <main ref="panel" tabindex="-1">
      <button v-if="!project && due>=0 && n!==8 && due!==n-1" class="lab-due" @click="retryOral(due)">隔天再讲一遍 · 第 {{ due+1 }} 课 {{ lessons[due].topic }} →</button>
      <article v-if="lesson" :key="n">
        <template v-if="project">
          <div class="lab-meta">专题 {{ n }} · {{ lesson.topic }} / 项目练习</div>
          <h2>{{ guide.task }}</h2>
          <PracticeHelp :number="n" :stage="entry.stage" :threads="threads" project @open-project="go(n)"/>
          <h3>动手任务</h3><p>{{ guide.build }}</p>
          <h3>提交什么才算有证据？</h3><p>{{ guide.proof }}</p>
          <button class="lab-outline" @click="stepBack(n-1)">回到对应实验学做法</button>
          <details><summary>本地练习文件与测试方法</summary>
            <CodeLab :number="n" :entry="entry"/>
          </details>
          <h3>练完再写 · 我的项目记录</h3>
          <p class="lab-fine">只写自己做过的部分。请用脱敏示例，记录保存在当前浏览器。</p>
          <label>我亲自实现了什么<textarea v-model="evidence.work" rows="2" maxlength="500" placeholder="具体到函数、接口和自己做的决策。"/></label>
          <label>怎么验证，观察到了什么<textarea v-model="evidence.test" rows="2" maxlength="500" placeholder="记录测试输入、命令、实际输出或可复现的提交号。"/></label>
          <label>限制或失败样本<textarea v-model="evidence.limit" rows="2" maxlength="500" placeholder="说明用了模拟还是真实服务，以及仍然没解决的问题。"/></label>
          <label>换个条件再回答　{{ guide.transfer }}<textarea v-model="evidence.reply" rows="2" maxlength="700" placeholder="关掉提示，先说一次，再记录关键判断。"/></label>
          <div v-if="draft" class="lab-note">
            <strong>简历素材草稿 · 待人工核实</strong>
            <p style="white-space:pre-wrap">{{ draft }}</p>
            <p class="lab-fine">按你填的记录整理，未验证代码或业务结果。能独立演示后再选用，保留个人项目属性。</p>
            <a href="/?view=resumes">打开简历管理 ↗</a>　<a href="/mock-interview/">模拟面试 ↗</a>
          </div>
        </template>
        <template v-else>
        <div class="lab-meta"><span>第 {{ (n-1)*3+entry.stage+1 }} 天　/　{{ lesson.topic }}　·　{{ ["10 分钟","30–45 分钟","15 分钟"][entry.stage] }}</span>
          <button v-if="audio && (entry.stage===1 || (entry.stage===0 && ran) || (entry.stage===2 && entry.compare))" class="lab-text" @click="listen"><Volume2 :size="17"/>听讲解</button>
        </div>
        <h2>{{ lesson.title }}</h2>
        <div class="lab-steps">
          <button v-for="(label,i) in steps" :key="label" :aria-current="i===entry.stage?'step':null" @click="step(i)">{{ marks(entry)[i]?"✓ ": "" }}{{ label }}</button>
        </div>
        <DailyQuiz :key="(n-1)*3+entry.stage" :day="(n-1)*3+entry.stage+1" :record="book.daily" :threads="threads" :audio="audio"/>
        <PracticeHelp :number="n" :stage="entry.stage" :threads="threads" @open-project="go(n,true)"/>
        <section v-if="entry.stage===0">
          <h3>{{ lesson.ask }}</h3>
          <div class="lab-pair">
            <div v-for="(choice,i) in lesson.cases" :key="choice"><strong>{{ i?'B':'A' }}</strong> {{ choice }}
              <dl v-if="ran"><template v-for="[label,value] in entry.rows[i]" :key="label">
                <dt>{{ label }}</dt><dd>{{ value }}</dd>
              </template></dl>
            </div>
          </div>
          <template v-if="!ran">
            <p>先选一个预测，猜错也没关系。</p>
            <div class="lab-options">
              <button v-for="(answer,i) in lesson.guess" :key="answer" :aria-pressed="entry.guess===i" :disabled="busy" @click="entry.guess=i">{{ answer }}</button>
            </div>
            <button class="lab-primary" :disabled="busy || entry.guess===null" @click="run"><Play :size="16"/>{{ busy?'运行中…':'运行 A / B 对照' }}</button>
            <p class="lab-fine"><FlaskConical :size="15"/>使用固定样例，不读取个人简历，不消耗对话模型额度。</p>
          </template>
          <template v-else>
            <div class="lab-note" role="status"><strong>{{ entry.guess===lesson.right?'预测正确':'你选了「'+lesson.guess[entry.guess]+'」，再看一次差异' }}</strong><p>{{ lesson.why }}</p></div>
            <button class="lab-primary" @click="step(1)">下一步 · 自己写代码 <ArrowRight :size="17"/></button>
            <button class="lab-text" :disabled="busy" @click="run">{{ busy?'运行中…':'重新运行' }}</button>
            <p class="lab-fine">今天只有 5 分钟？可以停在这里，下次从这个实验继续。</p>
          </template>
          <p role="alert" v-if="entry.error">{{ entry.error }}</p>
        </section>
        <section v-show="entry.stage===1">
          <h3>从熟悉的 Java 想起</h3><p>{{ lesson.java }}</p>
          <h3>读懂这几行 Python</h3><p>{{ lesson.python }}</p>
          <pre><small>server/app/{{ lesson.file }} · 教学节选</small><code>{{ lesson.code.replace('____',entry.passed ? lesson.answer : '____') }}</code></pre>
          <form v-if="!entry.passed" @submit.prevent="check">
            <label for="python">补上代码中的空缺</label>
            <div class="lab-line"><input id="python" v-model="entry.fill" autocapitalize="off" autocomplete="off" placeholder="填入空缺处的内容" maxlength="40" required><button class="lab-primary">检查答案</button></div>
            <p v-if="entry.incorrect" role="alert">再试一次。{{ lesson.blank }}</p>
            <details><summary>需要提示</summary>{{ lesson.blank }}<p>参考填法　<code>{{ lesson.answer }}</code></p></details>
          </form>
          <template v-else><p role="status">填对了。接下来试着在本地写完函数并运行测试。</p>
          </template>
          <CodeLab :entry="entry" :number="n"/>
          <button class="lab-primary" @click="step(2)">{{ marks(entry)[1]?'开始脱稿练习':'先练口述，稍后补实操' }} <ArrowRight :size="16"/></button>
          <details><summary>再动手 · 本地改一个条件</summary>{{ lesson.change }}</details>
        </section>
        <OralPractice v-if="entry.stage===2" :entry="entry" :lesson="lesson" :number="n" :last="finished===7 || (finished===6 && !entry.done)" @next="next"/>
        </template>
      </article>
      <article v-else>
        <div class="lab-meta">换题复测 · {{ quizIndex }} / 7 <span v-if="book.last!==null">上次答对 {{ book.last }} 道</span></div>
        <template v-if="quizIndex<7">
          <h2>换个条件，还会判断吗？</h2>
          <p>先不看讲解。做完 7 题一起看错因，建议隔天再测一次。</p>
          <h3>{{ quizIndex+1 }}. {{ lessons[quizIndex].quiz[0] }}</h3>
          <div class="lab-options" :key="quizIndex">
            <button v-for="(answer,i) in lessons[quizIndex].quiz[1]" :key="i" @click="grade(i)">{{ answer }}</button>
          </div>
        </template>
        <template v-else>
          <h2>答对 {{ score }} / 7 道</h2>
          <p>{{ score<7?'先回到答错的那一课，改一个输入再讲。':'条件判断题都答对了。试着脱稿讲出一个失败案例和验证过程。' }}练习次数和答题成绩都不能代替面试实操。</p>
          <section class="lab-review" v-for="(item,i) in lessons" :key="i">
            <strong>{{ book.answers[i]===item.quiz[2]?'答对':'再练' }} · {{ item.topic }}</strong>
            <p>{{ item.quiz[0] }}</p>
            <small>你的选择　{{ item.quiz[1][book.answers[i]] }}　/　参考　{{ item.quiz[1][item.quiz[2]] }}</small>
            <p>{{ item.quiz[3] }}</p>
            <button v-if="book.answers[i]!==item.quiz[2]" class="lab-outline" @click="go(i+1,true)">补练项目 · {{ guides[i].task }}</button>
            <button class="lab-text" @click="stepBack(i)">回看实验</button>
            <button class="lab-text" @click="retryOral(i)">脱稿复述</button>
          </section>
          <button class="lab-outline" v-if="unfinished>=0" @click="resumeGap">补练第 {{ unfinished+1 }} 个专题 · {{ lessons[unfinished].topic }}</button>
          <h3>最后做一次现场演示</h3>
          <p>给自己 3 分钟。不看讲义，画出 JD 匹配和 PDF 问答的区别，复现一次错误引用，再说明你的改进如何验证。能独立改一个条件、事先预测并解释结果，才算会用。</p>
          <button class="lab-primary" @click="retry">重做这组题</button>
        </template>
        <details class="lab-plan">
          <summary>岗位验收 · 选一个目标做 30 分钟实战</summary>
          <h3>AI 应用开发 · 证明检索有用</h3>
          <p>拿第 3 课的 3 个片段，自拟 2 条术语、2 条同义改写、2 条无关问题。先人工标注期望证据。分别保存按词与混合排名的前 3 条，记录耗时。每组讲一个例子。</p>
          <p>在项目 server 目录从 scripts/evaluate_resume_retrieval.py 的 CASES 开始，按 app/evidence_retrieval.py 里的 coverage_rank、embed 和 rrf_fuse 分开记榜。只对有证据的 4 条算首位命中率。无关问题另记误引次数。注意只有 3 段时，取满前 3 的命中率区分不了排名。</p>
          <p>验收时遮住代码，解释一个排序变化。换一个问法再跑一次。没有真实向量结果就标记缺失，不用猜测填表。</p>
          <h3>Agent 开发 · 从固定流程到可控工具</h3>
          <p>打开练习文件，将 read 从计数器换成一个只读查证据函数。先把“查资料、要求澄清、结束”三个动作写成白名单。让路由只接受结构化动作，校验参数后再调用。先用固定返回值测试，再尝试让模型根据问题选动作。</p>
          <p>逐次记录动作、参数、次数与停止原因。用缺参数、非法动作、连续两次超时和一次成功四个输入演示。非法动作不得执行，超时需要停止。再把尝试上限改成 3，预测并核对实际轨迹。</p>
          <p>如果只跑了固定条件图，就说明它是工作流实验。只有真实接入模型决策并验证过，才把它写成 Agent 工具选择经验。</p>
          <a href="/mock-interview/">带着结果去模拟面试 ↗</a>
        </details>
      </article>
      <p class="lab-fine">{{ warning?'当前未保存':'进度和复盘按账号保存在本机浏览器。' }} 实验、代码测试和口述各计一项，复测单独计分。</p>
    </main>
  </div>
</div>
</template>
