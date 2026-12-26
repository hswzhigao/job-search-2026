<script setup>
import {computed, nextTick, onMounted, ref, watchEffect} from 'vue';
import {attachWorkspaceListening} from '../../../shared/workspace-listening.js';
import {modules, tracks} from '../../../java-learning/courses.json';
import {useCourseRoute, useRecords} from './useCourse.js';

const {account} = defineProps({account:String});
const phases = [['study','机制与故障'],['lab','动手实验'],['check','闭卷自测']];
const {section,current,phase} = useCourseRoute(() =>
  Math.max(0,modules.findIndex(course => '#' + course.id === location.hash))
);
const {records,failed} = useRecords('jobsearch:java-learning:v1:' + account, {}, data =>
  typeof data === 'object' && !Array.isArray(data)
);
const query = ref('');
const content = ref(null);
const course = computed(() => modules[current.value]);
const track = computed(() => tracks.find(t => t.id === course.value.track));
const result = computed(() => records[course.value.id] || {choice:null,evidence:'',judged:false});
const correct = computed(() => result.value.choice === course.value.correct);
const patch = fields => { records[course.value.id] = {...result.value, ...fields}; };
const filtered = computed(() => modules.filter(c =>
  [c.title,c.objective,c.scenario].join(' ').toLowerCase().includes(query.value.trim().toLowerCase())
));
function passed(c) {
  const row = records[c.id];
  return row?.judged && row.choice === c.correct && !!row.evidence?.trim();
}
function progress(items) {
  return {count:items.filter(passed).length, total:items.length, next:items.find(c => !passed(c)) || items[0]};
}
const overall = computed(() => progress(modules));
const paths = computed(() => tracks.map(t => ({
  ...t, ...progress(modules.filter(c => c.track === t.id))
})));
watchEffect(() => {
  const {count,next} = overall.value;
  try {
    localStorage.setItem('jobsearch:learning-progress:java:' + account,
      JSON.stringify({completed:count, resume:'#' + next.id}));
  } catch { failed.value = true; }
});

async function show(id) {
  phase.value = id;
  await nextTick();
  content.value.focus();
}
function judge() {
  patch({judged:true});
  show('check');
}
let player;
const audioFailed = ref(false);
onMounted(() => {
  player = attachWorkspaceListening(account, () => [{
    label:course.value.title, section:content.value
  }]).catch(() => { audioFailed.value = true; });
});
async function play(label,text) {
  const audio = await player;
  if (audio) await audio.playSelection({title:label,chapters:[{label,text}]});
}
function playQuestion() {
  const {question,choices} = course.value;
  play('自测题',[question,...choices.map((choice,i) => 'ABC'[i] + '，' + choice)].join('。'));
}
</script>
<template>
  <main class="java-shell">
    <section class="java-hero" aria-labelledby="page-title">
      <div>
        <p class="kicker">Java 后端与 AI 应用</p>
        <h1 id="page-title">Java 后端研修</h1>
        <p>沿着招聘与审批服务的一条业务链路，练习从语言机制到线上故障定位。每课先理解原理，再做实验、留证据，最后闭卷答一道追问。</p>
        <div class="actions">
          <a class="primary" :href="'#'+overall.next.id" id="continue">
            {{ overall.count === overall.total ? '复习' : overall.count ? '继续' : '开始' }} · {{ overall.next.title }}
          </a>
        </div>
      </div>
      <div class="progress-box">
        <span>课程验收</span>
        <p><strong id="passed">{{ overall.count }}</strong> / {{ overall.total }} 课</p>
        <progress id="progress" :max="overall.total" :value="overall.count" aria-label="通过课数"></progress>
        <small>答对自测并提交实验记录后通过。</small>
      </div>
    </section>
    <section class="tracks" id="tracks" aria-label="三条学习路径">
      <a v-for="path in paths" :key="path.id" :href="'#'+path.next.id" :data-current="path.id === course.track">
        <strong>{{ path.name }}</strong><p>{{ path.text }} · {{ path.count }}/{{ path.total }} 课</p>
      </a>
    </section>
    <div class="java-workspace">
      <aside class="java-card catalog" aria-labelledby="catalog-title">
        <h2 id="catalog-title">课程目录</h2>
        <label for="find">搜索课题</label>
        <input id="find" v-model="query" type="search" placeholder="例如：事务、Kafka" autocomplete="off">
        <nav id="catalog" aria-label="Java 课程">
          <a v-for="item in filtered" :key="item.id" :href="'#'+item.id" :aria-current="course.id === item.id ? 'page' : null">
            {{ item.title }}<span v-if="passed(item)">已通过</span>
          </a>
          <p v-if="!filtered.length">没有匹配课题。</p>
        </nav>
        <p id="save-note" class="muted">{{ failed ? '当前浏览器无法保留记录。' : '自测和记录保存在当前浏览器。' }}</p>
        <p v-if="audioFailed" role="alert">播放器加载失败，请刷新页面后重试。</p>
      </aside>
      <section ref="section" class="java-card" id="chapter" aria-label="当前 Java 课程" tabindex="-1">
        <p class="muted">{{ track.name }} · {{ course.time }} 分钟</p>
        <h2>{{ course.title }}</h2><p>{{ course.objective }}</p>
        <nav class="lesson-nav" aria-label="本课步骤">
          <button v-for="[id,label] in phases" :key="id" :data-phase="id" :aria-pressed="phase===id" @click="show(id)">{{ label }}</button>
        </nav>
        <div id="chapter-content" ref="content" :key="course.id" tabindex="-1">
          <template v-if="phase==='study'">
            <h3>按机制理解</h3>
            <section class="mechanism" v-for="([title,note],i) in course.concepts" :key="title">
              <h4>{{ title }}</h4><p>{{ note }}</p>
              <button class="lesson-listen" :data-listen="'concept-'+i" @click="play(title,note)">▶ 播放知识点</button>
            </section>
            <div class="scenario"><strong>线上故障</strong><p>{{ course.scenario }}</p>
              <button class="lesson-listen" data-listen="scenario" @click="play('线上故障',course.scenario)">▶ 播放案例</button>
            </div>
            <p v-if="course.source"><a :href="course.source[1]">{{ course.source[0] }}</a></p>
            <div class="actions"><button data-phase="lab" @click="show('lab')">开始实验 →</button></div>
          </template>
          <template v-else-if="phase==='lab'">
            <h3>按步骤验证</h3>
            <details v-if="course.file" class="lab-example" open>
              <summary>本课 Java 实验（JDK 17+）</summary>
              <p>下载源码，在文件所在目录用 JDK 的单文件运行方式执行。</p>
              <pre><code>java {{ course.file }}</code></pre><a :href="'labs/'+course.file" download>下载 {{ course.file }}</a>
            </details>
            <ol><li v-for="line in course.lab" :key="line">{{ line }}</li></ol>
            <button class="lesson-listen" data-listen="lab" @click="play('实验步骤',course.lab.join('。'))">▶ 播放实验步骤</button>
            <label for="lab-notes"><strong>实验记录</strong></label><p class="muted">{{ course.proof }}</p>
            <textarea id="lab-notes" rows="5" maxlength="4000" placeholder="记下测试输入、预期、实际结果和你如何证明结论。"
              :value="result.evidence" @input="patch({evidence:$event.target.value})"></textarea>
            <div class="actions"><button data-phase="check" @click="show('check')">开始闭卷自测 →</button></div>
          </template>
          <template v-else>
            <h3>闭卷检验</h3>
            <form id="quiz" @submit.prevent="judge">
              <fieldset><legend>{{ course.question }}</legend>
                <label class="choice" v-for="(choice,i) in course.choices" :key="i">
                  <input type="radio" name="choice" :value="i" :checked="result.choice===i" required
                    @change="patch({choice:i,judged:false})">{{ choice }}
                </label>
              </fieldset>
              <div class="actions">
                <button type="button" class="lesson-listen" data-listen="question" @click="playQuestion">▶ 播放题目</button>
                <button type="submit">提交并看解析</button>
              </div>
            </form>
            <div v-if="result.judged" class="feedback" role="status" :data-pass="correct">
              <strong>{{ correct ? '回答正确' : '再推演一次' }}</strong>　{{ course.answer }}
              <p>{{ passed(course) ? '本课通过。' : '答对并提交实验记录后通过。' }}</p>
              <button class="lesson-listen" data-listen="answer" @click="play('自测解析',course.answer)">▶ 播放解析</button>
            </div>
            <div class="scenario"><strong>进阶追问</strong><p>{{ course.follow }}</p>
              <button class="lesson-listen" data-listen="follow" @click="play('进阶追问',course.follow)">▶ 播放追问</button>
              <a href="../mock-interview/">去模拟面试练口述 →</a>
            </div>
          </template>
        </div>
        <nav class="chapter-footer" aria-label="相邻课程">
          <a v-if="current" :href="'#'+modules[current-1].id">← 上一课</a><span v-else></span>
          <a v-if="current+1<modules.length" :href="'#'+modules[current+1].id">下一课 →</a>
          <a v-else href="../ai-agent-sprint/">继续 Agent 架构实战 →</a>
        </nav>
      </section>
    </div>
  </main>
</template>
