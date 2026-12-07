<script setup>
import { computed, onMounted, ref } from 'vue';
import { workspaceRequest } from './workspace-api.js';

const workspace = ref(null);
const error = ref('');
const signingOut = ref(false);
const modules = computed(() => Object.fromEntries((workspace.value?.modules || []).map((item) => [item.id,item])));
const preparation = [
  {id:'resumes',title:'完善简历',detail:'导入 PDF，检查内容，用 AI 修改并导出投递版本。',action:'开始改简历',icon:'document'},
  {id:'match',title:'检查 JD 匹配度',detail:'核对岗位要求、简历证据和优先修改项。',action:'分析岗位匹配',icon:'target'},
  {id:'mock',title:'模拟面试',detail:'带上岗位和简历，练习追问并复盘表现。',action:'开始模拟面试',icon:'message'},
];
const learning = computed(() => ['agent','java','ai-application','library','knowledge'].map((id) => modules.value[id]).filter(Boolean));
const formatDate = (date) => new Intl.DateTimeFormat('zh-CN', {dateStyle:'medium'}).format(new Date(date));
const interviewLink = (session) => '/mock-interview/?session=' + encodeURIComponent(session.id);

function progress(module) {
  if (!module.total) return null;
  const key = `jobsearch:learning-progress:${module.id}:${workspace.value.user.id}`;
  try {
    const record = JSON.parse(localStorage.getItem(key));
    if (Number.isInteger(record?.completed) && record.completed >= 0 && record.completed <= module.total) {
      return {completed:record.completed,resume:/^#[a-z0-9-]{1,40}$/.test(record.resume) ? record.resume : ''};
    }
  } catch {}
  return {completed:0,resume:''};
}

async function logout() {
  signingOut.value = true;
  try {
    const response = await fetch('/api/account/logout', {
      method:'POST',headers:{'X-Account-Request':'1'},cache:'no-store',
    });
    if (!response.ok && response.status !== 401) throw new Error();
    location.replace('/account/');
  } catch {
    error.value = '退出失败，请稍后重试。';
    signingOut.value = false;
  }
}

onMounted(async () => {
  try {
    workspace.value = await workspaceRequest('/home');
  } catch (failure) {
    error.value = failure.message;
  }
});
</script>

<template>
  <div class="workspace-shell seeker-home">
    <p v-if="error" class="status" data-error="true" role="alert">{{ error }}</p>
    <p v-if="!workspace && !error" role="status">正在载入工作台…</p>
    <template v-if="workspace">
      <div class="seeker-nav">
        <nav aria-label="工作台导航">
          <a href="#apply">投递准备</a>
          <a href="#learn">学习与自测</a>
          <a href="#recent">面试记录</a>
        </nav>
        <details class="seeker-account">
          <summary>{{ workspace.user.display_name || workspace.user.username }}</summary>
          <div class="seeker-account-menu">
            <a v-if="modules.account" :href="modules.account.href">账号设置</a>
            <a v-if="modules.model" :href="modules.model.href">模型与额度</a>
            <button type="button" :disabled="signingOut" @click="logout">退出登录</button>
          </div>
        </details>
      </div>

      <header class="seeker-hero">
        <div>
          <h1>求职工作台</h1>
          <p>用目标岗位改好简历，找出需要补齐的证据，再带着真实经历练面试。</p>
        </div>
        <a v-if="modules.resumes" :href="modules.resumes.href" class="seeker-primary">打开我的简历 <span aria-hidden="true">→</span></a>
      </header>

      <section id="apply" class="seeker-section" aria-labelledby="apply-heading">
        <h2 id="apply-heading">投递准备</h2>
        <div class="seeker-workflow">
          <template v-for="item in preparation" :key="item.id">
            <a v-if="modules[item.id]" :href="modules[item.id].href" class="seeker-task">
              <span class="seeker-icon" aria-hidden="true">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">
                  <path v-if="item.icon === 'document'" d="M8 3h6l4 4v14H6V3h2m6 0v5h4M9 12h6m-6 4h6"/>
                  <template v-else-if="item.icon === 'target'"><circle cx="12" cy="12" r="8"/><circle cx="12" cy="12" r="4"/><path d="M12 2v3m0 14v3M2 12h3m14 0h3"/></template>
                  <path v-else d="M5 4h14a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H9l-5 3v-3a2 2 0 0 1-1-2V6a2 2 0 0 1 2-2Zm3 5h8m-8 4h5"/>
                </svg>
              </span>
              <h3>{{ item.title }}</h3>
              <p>{{ item.detail }}</p>
              <span class="seeker-task-link">{{ item.action }} <span aria-hidden="true">→</span></span>
            </a>
          </template>
        </div>
      </section>

      <div class="seeker-lower">
        <section id="learn" class="seeker-section seeker-panel" aria-labelledby="learn-heading">
          <h2 id="learn-heading">学习与自测</h2>
          <p>按模拟面试的失分点选课，先做实验，闭卷作答，再用下一次面试检验。</p>
          <ul class="seeker-list">
            <li v-for="item in learning" :key="item.id">
              <div>
                <a :href="item.href + (progress(item)?.resume || '')">{{ item.title }}</a>
                <small>{{ item.description }}</small>
              </div>
              <span v-if="item.total" class="seeker-progress">
                <progress :value="progress(item).completed" :max="item.total" :aria-label="item.title + '进度'"></progress>
                <small>{{ progress(item).completed }} / {{ item.total }} {{ item.unit }}</small>
              </span>
              <small v-else-if="item.id !== 'library'">可听学</small>
            </li>
          </ul>
        </section>
        <section id="recent" class="seeker-section seeker-panel" aria-labelledby="recent-heading">
          <div class="seeker-section-heading">
            <h2 id="recent-heading">近期面试</h2>
            <a v-if="modules.mock && workspace.interview_count" :href="modules.mock.href">查看全部 <span aria-hidden="true">→</span></a>
          </div>
          <p v-if="!workspace.recent_interviews.length">完成一场模拟面试后，可在这里继续问答或复盘。</p>
          <ul v-else class="seeker-list">
            <li v-for="session in workspace.recent_interviews" :key="session.id">
              <div><a :href="interviewLink(session)">{{ session.title }}</a><small>{{ formatDate(session.created_at) }}</small></div>
              <small>{{ session.finished_at ? '已结束' : '进行中' }}</small>
            </li>
          </ul>
        </section>
      </div>
    </template>
  </div>
</template>
