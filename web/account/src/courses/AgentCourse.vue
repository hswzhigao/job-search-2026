<script setup>
import {computed,onMounted,watchEffect} from 'vue';
import {attachWorkspaceListening} from '../../../shared/workspace-listening.js';
import {days,graduationChecks,rubric} from '../../../ai-agent-sprint/plan.json';
import {useCourseRoute,useRecords} from './useCourse.js';
import AgentLesson from './AgentLesson.vue';
import AgentAssessment from './AgentAssessment.vue';

const {account} = defineProps({account:String});
const rating = () => ({scores:rubric.map(() => null), evidence:''});
const {records:state,failed} = useRecords('jobsearch:ai-agent-sprint:v1:'+account, {
  daily:days.map(day => ({checks:day.checks.map(() => false), evidence:''})),
  baseline:rating(), retest:rating(), drills:{},
  final:{checks:graduationChecks.map(() => false), evidence:''}
}, saved => saved.daily?.length === days.length && saved.baseline && saved.retest && saved.final);
state.drills ??= {};
const {section,current,phase} = useCourseRoute(() => {
  if (location.hash === '#final') return 'final';
  const match = /^#day-([1-7])$/.exec(location.hash);
  return match ? Number(match[1])-1 : 0;
});
const checked = entry => entry.checks.filter(Boolean).length;
const hasEvidence = entry => !!entry.evidence.trim();
const dailyPass = entry => entry.checks[0] && checked(entry)>=3 && hasEvidence(entry);
const filled = entry => !entry.scores.includes(null);
const total = entry => entry.scores.reduce((sum,n) => sum+n,0);
const complete = computed(() => state.daily.filter(dailyPass).length);
const next = computed(() => state.daily.findIndex(entry => !dailyPass(entry)) + 1);
const resume = computed(() => next.value ? '#day-'+next.value : '#final');
watchEffect(() => {
  const progress = {completed:complete.value,resume:resume.value};
  try { localStorage.setItem('jobsearch:learning-progress:advanced:'+account,JSON.stringify(progress)); }
  catch { failed.value=true; }
});
onMounted(() => {
  attachWorkspaceListening(account, () => [{
    label:current.value==='final' ? '总验收' : days[current.value].title,
    section:section.value.querySelector('#phase-'+phase.value) || section.value
  }]).catch(console.error);
});

function download() {
  const mark = (done) => done ? '[x]' : '[ ]';
  const lines = ['# AI 应用与 Agent · 七天面试训练', '', `通过 ${state.daily.filter(dailyPass).length} / 7 天`];
  days.forEach((day, i) => {
    const entry = state.daily[i];
    lines.push('', `## 第 ${i + 1} 天 ${day.title}`, '', dailyPass(entry) ? '已通过' : '待验收', '',
      ...day.checks.map((label, j) => `- ${mark(entry.checks[j])} ${label}`), '', entry.evidence || '暂无证据');
  });
  for (const [name, entry] of [['第 1 天基线', state.baseline], ['第 7 天复测', state.retest]]) {
    lines.push('', `## ${name}`, '', filled(entry) ? `总分 ${total(entry)} / 10` : '待评分', '',
      ...rubric.map(([label], i) => `- ${label}：${entry.scores[i] ?? '待评分'}`), '', entry.evidence || '暂无证据');
  }
  lines.push('', '## 实战验收', '',
    ...graduationChecks.map((label, i) => `- ${mark(state.final.checks[i])} ${label}`),
    '', state.final.evidence || '暂无证据');
  const url = URL.createObjectURL(new Blob([lines.join('\n') + '\n'], {type: 'text/markdown;charset=utf-8'}));
  const link = document.createElement('a');
  link.href = url;
  link.download = 'AI-Agent-七天训练记录.md';
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
</script>
<template>
  <main class="shell">
    <p><a href="./">← 返回 Java 转 AI 项目实战</a> · 进阶选读，保留原有训练记录</p>
    <section class="sprint-hero" aria-labelledby="title">
      <div>
        <p class="target">高级 AI Agent 工程 · 每天约 2–3 小时</p>
        <h1 id="title">高级 Agent 七天训练</h1>
        <p>用招聘助手贯穿工具契约、RAG、任务恢复、权限、评估和灰度。每课带着案例读机制、做工程推演，再用面试追问检验能否讲清取舍。</p>
        <div class="hero-actions">
          <a id="continue" class="hero-button" :href="resume">
            {{ next ? (complete || state.daily.some(hasEvidence) ? '继续' : '开始')+'第 '+next+' 天' : '进入总验收' }}
          </a>
          <a class="hero-button hero-secondary" href="#final">查看总验收</a>
        </div>
      </div>
      <div class="hero-progress">
        <label for="progress">逐日验收</label>
        <div class="progress-number"><strong id="passed-days">{{ complete }}</strong><span> / {{ days.length }} 天</span></div>
        <progress id="progress" :max="days.length" :value="complete" aria-label="已通过的天数"></progress>
        <p id="progress-caption">{{ next ? '下一项待验收是第 '+next+' 天。' : '七天均通过。查看结业结果。' }}</p>
      </div>
    </section>
    <div class="workspace">
      <aside class="roadmap" aria-label="训练计划">
        <h2>训练路线</h2>
        <nav id="days" aria-label="逐日导航">
          <a v-for="(day,i) in days" :key="i" :href="'#day-'+(i+1)" :data-day="i" :aria-current="current===i ? 'page' : null">
            <span>第 {{ i+1 }} 天</span><b>{{ day.title }}</b>
            <span class="state" :data-indicator="i" :data-pass="dailyPass(state.daily[i])">
              {{ dailyPass(state.daily[i]) ? '通过' : checked(state.daily[i])+'/4' }}
            </span>
          </a>
          <a href="#final" data-day="final" :aria-current="current==='final' ? 'page' : null"><span>总验收</span><b>基线与复测</b></a>
        </nav>
        <p id="storage-info">{{ failed ? '当前浏览器无法保存记录。关闭前请下载 Markdown。' : '记录保存在当前浏览器。需要留存或换设备时，可下载 Markdown。' }}</p>
        <button id="export" class="plain-button" @click="download">下载训练记录</button>
      </aside>
      <section id="lesson" ref="section" aria-label="当前练习" tabindex="-1">
        <AgentAssessment v-if="current==='final'" :state="state" @download="download"/>
        <AgentLesson v-else :key="current" :index="current" v-model:phase="phase"
          :entry="state.daily[current]" v-model:answer="state.drills[current]"/>
      </section>
    </div>
  </main>
</template>
