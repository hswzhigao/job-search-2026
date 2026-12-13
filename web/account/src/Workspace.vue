<script setup>
import {computed, ref} from 'vue';
import {FileText, ScanSearch, MessagesSquare, ArrowRight, ChevronRight, NotebookPen, BookOpen, CodeXml, Bot, LibraryBig, ClipboardList, CalendarDays} from '@lucide/vue';
import {context, modules, courses, courseProgress} from './portal.js';

const actions = [
  {id:'resumes', icon:FileText, title:'完善简历', detail:'上传 PDF，改写经历并导出新版本'},
  {id:'match', icon:ScanSearch, title:'分析 JD 匹配度', detail:'核对岗位要求，找出简历中缺少的证据'},
  {id:'mock', icon:MessagesSquare, title:'模拟面试', detail:'根据简历和岗位练习追问，复盘回答'},
];
const icons = {agent:Bot, java:CodeXml, library:LibraryBig, knowledge:ClipboardList, 'ai-application':BookOpen};
const lessons = computed(() => courses.value.map(item => ({...item, progress:courseProgress(item)})));
const resumes = context.value.recent_resumes || [];
const interviews = context.value.recent_interviews;
const active = interviews.find(item => !item.finished_at);
const tab = ref(resumes.length || !interviews.length ? 'resumes' : 'mock');
const history = computed(() => tab.value === 'resumes' ? resumes : interviews);
const interviewUrl = item => modules.value.mock.href + '?session=' + encodeURIComponent(item.id);
const resumeUrl = item => modules.value.resumes.href + '&id=' + encodeURIComponent(item.id);
const next = computed(() => {
  if (active && modules.value.mock) return {title:'继续模拟面试', detail:active.title, href:interviewUrl(active)};
  if (resumes.length && modules.value.match) return {
    title:'匹配目标岗位', detail:'最近简历 · ' + resumes[0].title,
    href:modules.value.match.href + '&resume=' + encodeURIComponent(resumes[0].id)
  };
  return {title:'添加简历', detail:'从一份简历开始，准备你的下一场面试。', href:modules.value.resumes?.href};
});
const today = new Date();
const greeting = today.getHours() < 12 ? '上午好' : today.getHours() < 18 ? '下午好' : '晚上好';
const date = value => new Date(value).toLocaleDateString('zh-CN',{month:'short',day:'numeric'});
</script>
<template>
  <main class="desk">
    <header class="flight">
      <div class="today"><CalendarDays :size="16"/>{{ today.toLocaleDateString('zh-CN',{month:'long',day:'numeric',weekday:'long'}) }}</div>
      <h1>{{ greeting }}，{{ context.user.display_name || context.user.username }}</h1>
      <p>{{ next.detail }}</p>
      <a v-if="next.href" :href="next.href">{{ next.title }} <ArrowRight :size="17"/></a>
    </header>
    <section class="shortcuts" id="apply" aria-label="投递准备">
      <template v-for="action in actions" :key="action.id">
        <a v-if="modules[action.id]" :href="modules[action.id].href" :class="action.id">
          <i><component :is="action.icon"/></i>
          <div><strong>{{ action.title }}</strong><small>{{ action.detail }}</small></div>
          <ChevronRight :size="18"/>
        </a>
      </template>
    </section>
    <div class="desk-grid">
      <section id="recent" class="desk-panel">
        <div class="desk-title">
          <h2>最近使用</h2>
          <a v-if="modules[tab]" :href="modules[tab].href">查看全部 <ArrowRight :size="15"/></a>
        </div>
        <div class="desk-tabs">
          <button :aria-pressed="tab==='resumes'" @click="tab='resumes'">我的简历</button>
          <button :aria-pressed="tab==='mock'" @click="tab='mock'">面试记录 · {{ context.interview_count }}</button>
        </div>
        <a v-for="item in history" :key="item.id" class="desk-row"
          :href="tab==='mock' ? interviewUrl(item) : resumeUrl(item)">
          <i><MessagesSquare v-if="tab==='mock'"/><FileText v-else/></i>
          <div><strong>{{ item.title }}</strong><small>{{ tab==='mock' ? (item.finished_at ? '已结束 · 查看复盘':'进行中 · 继续问答') : '版本 '+item.revision }}</small></div>
          <time>{{ date(item.updated_at || item.created_at) }}</time>
        </a>
        <div v-if="!history.length" class="empty-history">
          <FileText v-if="tab==='resumes'" :size="30"/><MessagesSquare v-else :size="30"/>
          <p>{{ tab==='resumes' ? '还没有保存的简历' : '还没有面试记录' }}</p>
          <a v-if="modules[tab]" :href="modules[tab].href">{{ tab==='resumes' ? '上传或新建简历' : '开始第一场模拟面试' }} →</a>
        </div>
      </section>
      <section class="desk-panel" id="learn">
        <div class="desk-title"><h2>学习与自测</h2>
          <a v-if="modules.notes" :href="modules.notes.href"><NotebookPen :size="16"/>我的笔记</a>
        </div>
        <a v-for="course in lessons" :key="course.id" class="desk-row" :href="course.href+(course.progress?.resume || '')">
          <i><component :is="icons[course.id]"/></i>
          <div><strong>{{ course.title }}</strong>
            <progress v-if="course.total" :max="course.total" :value="course.progress.completed" :aria-label="course.title+'进度'"/>
            <small v-else>{{ course.description }}</small>
            <small v-if="course.id==='agent'">{{ course.progress.resume ? '接着上次的练习 →' : '从 FastAPI 开始，先跑一个实验 →' }}</small>
          </div>
          <small v-if="course.total">{{ course.progress.completed }}/{{ course.total }} {{ course.unit }}</small>
          <ChevronRight v-else :size="17"/>
        </a>
      </section>
    </div>
  </main>
</template>
