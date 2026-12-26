<script setup>
import {computed,nextTick,ref} from 'vue';
import CourseTimer from './CourseTimer.vue';
import guides from '../../../ai-agent-sprint/guide.json';
import engineering from '../../../ai-agent-sprint/engineering.json';
import {days} from '../../../ai-agent-sprint/plan.json';

const {index,entry} = defineProps({index:Number,entry:Object});
const phase = defineModel('phase');
const answer = defineModel('answer');
const decision = ref(answer.value);
const guideBody = ref(null);
const panel = ref(null);
// The parent keys each lesson by day, including its timer and pending choice.
const day = days[index], guide = guides[index], item = engineering[index];
const tabs = [['study','课文与示范'],['lab','工程推演'],['check','闭卷验收']];
const count = computed(() => entry.checks.filter(Boolean).length);
const reminder = computed(() => !entry.checks[0] ? '先完成第 1 项硬指标。'
  : count.value < 3 ? '至少勾中 3 项。' : !entry.evidence.trim() ? '补记可核对的证据。' : '');
async function show(id) {
  phase.value = id;
  await nextTick();
  panel.value?.querySelector('#phase-'+id+' h3')?.focus();
}
</script>
<template>
  <section class="panel">
    <p class="lesson-kicker">第 {{ index+1 }} 天 · {{ day.topic }} · {{ day.time }} 分钟</p>
    <h2>{{ day.title }}</h2>
    <p class="goal"><strong>今日产出</strong>　{{ day.outcome }}</p>
    <p v-if="index===0" class="muted">想比较一周进步，先留一段 90 秒基线，再看下方样例。</p>
    <p v-if="index===0 || index===6"><a href="#final">打开同题评分表 →</a></p>
    <nav class="sprint-tabs" aria-label="本课训练阶段">
      <button v-for="[id,label] in tabs" :key="id" :data-phase="id" :aria-pressed="id===phase" @click="show(id)">{{ label }}</button>
    </nav>
  </section>
  <div ref="panel">
    <div id="phase-study" :hidden="phase!=='study'">
      <section class="panel guide" aria-labelledby="guide-title">
        <h3 id="guide-title" tabindex="-1">跟学资料</h3>
        <p>{{ guide.intro }}</p><p class="goal"><strong>工程目标</strong>　{{ item.goal }}</p>
        <details ref="guideBody" id="guide-body" open>
          <summary>讲解、口述示范和提词卡</summary>
          <article v-for="lesson in guide.lessons" :key="lesson.title" class="guide-lesson">
            <h4>{{ lesson.title }}</h4>
            <div class="guide-explain"><p v-for="line in lesson.explain" :key="line">{{ line }}</p></div>
            <p v-if="lesson.flow" class="guide-flow">{{ lesson.flow }}</p>
            <div class="spoken-example"><h5>口述示范</h5><p v-for="line in lesson.example" :key="line">{{ line }}</p></div>
            <h5>复述提词卡</h5>
            <ul><li v-for="line in lesson.cues" :key="line">{{ line }}</li></ul>
            <details v-if="lesson.answer"><summary>展开追问示范</summary><p>{{ lesson.answer }}</p></details>
          </article>
          <h4>照着练一遍</h4>
          <ol><li v-for="line in guide.imitate" :key="line">{{ line }}</li></ol>
          <button id="start-recall" class="plain-button" @click="guideBody.open=false; show('check')">合上示范，开始复述</button>
        </details>
        <button data-phase="lab" class="plain-button" @click="show('lab')">打开工程推演 →</button>
      </section>
      <section class="panel">
        <h3>按步骤练习</h3>
        <ol class="steps">
          <li v-for="[mins,title,detail] in day.steps" :key="title"><span class="step-time">{{ mins }} 分钟</span>
            <div><strong>{{ title }}</strong><p>{{ detail }}</p></div>
          </li>
        </ol>
        <p v-if="index===5"><a href="../mock-interview/">打开模拟面试 →</a></p>
      </section>
    </div>
    <div id="phase-lab" :hidden="phase!=='lab'">
      <section class="panel">
        <h3 tabindex="-1">工程推演</h3>
        <p class="goal"><strong>任务</strong>　{{ item.spec }}</p>
        <dl class="engineering-terms">
          <template v-for="[label,text] in item.topics" :key="label"><dt>{{ label }}</dt><dd>{{ text }}</dd></template>
        </dl>
        <h4>动手步骤</h4>
        <ol><li v-for="step in item.procedure" :key="step">{{ step }}</li></ol>
        <p><strong>要交的证据</strong>　{{ item.artifact }}</p>
        <form id="engineering-quiz" @submit.prevent="answer=decision">
          <fieldset><legend>{{ item.prompt }}</legend>
            <label v-for="(choice,i) in item.choices" :key="i" class="check">
              <input type="radio" name="decision" v-model="decision" :value="i" required><span>{{ choice }}</span>
            </label>
          </fieldset>
          <button class="plain-button" type="submit">查看推演解析</button>
        </form>
        <p class="status" id="engineering-result" role="status" :hidden="answer===undefined || answer!==decision" :data-pass="answer===item.correct">
          {{ answer===item.correct ? '判断正确。' : '再检查一次工程约束。' }}{{ item.reason }}
        </p>
        <div class="lesson-actions">
          <button class="plain-button" data-phase="check" @click="show('check')">去闭卷验收 →</button>
          <a v-if="index===2" href="../java-learning/#jmm">配套 Java 并发实验 →</a>
        </div>
      </section>
    </div>
    <div id="phase-check" :hidden="phase!=='check'">
      <section class="panel">
        <h3 id="recall-title" tabindex="-1">闭卷验收</h3>
        <p class="muted">看完前面的示范后，合上讲解独立作答，再对照参考要点。</p>
        <p class="prompt">{{ day.prompt }}</p>
        <ul><li v-for="line in day.follow" :key="line">{{ line }}</li></ul>
        <CourseTimer :seconds="day.timer"/>
        <details><summary>展开参考要点</summary><p>{{ day.reference }}</p></details>
        <fieldset><legend>逐项核对</legend>
          <p class="muted">第 1 项必过。勾中至少 3 项并留下可核对证据即通过。</p>
          <label v-for="(title,i) in day.checks" :key="i" class="check">
            <input type="checkbox" v-model="entry.checks[i]" :data-check="i" data-section="daily">
            <span><strong v-if="i===0">必过　</strong>{{ title }}</span>
          </label>
        </fieldset>
        <label for="evidence-daily"><strong>验收证据</strong></label>
        <textarea v-model="entry.evidence" id="evidence-daily" data-evidence="daily" rows="3" maxlength="3000" :placeholder="day.proof"></textarea>
        <p class="status" id="assessment-status" role="status" :data-pass="!reminder">
          {{ reminder ? '待验收' : '本日通过' }} · {{ count }}/4 项。{{ reminder || '可以进入下一项训练。' }}
        </p>
        <details><summary>卡住后的补练</summary><p>{{ day.retry }} 建议第二天开练前闭卷复测一遍。</p></details>
      </section>
    </div>
  </div>
  <nav class="footnav" aria-label="相邻练习">
    <a v-if="index" :href="'#day-'+index">← 第 {{ index }} 天</a><span v-else></span>
    <a v-if="index+1<days.length" :href="'#day-'+(index+2)">第 {{ index+2 }} 天 →</a>
    <a v-else href="#final">总验收 →</a>
  </nav>
</template>
