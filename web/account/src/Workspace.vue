<script setup>
import { onMounted, ref } from 'vue';

const workspace = ref(null);
const error = ref('');
const signingOut = ref(false);

const formatDate = (date) => new Intl.DateTimeFormat('zh-CN', {dateStyle:'medium'}).format(new Date(date));
const label = (session) => session.finished_at ? '已结束' : '进行中';
const interviewLink = (session) => '/mock-interview/?session=' + encodeURIComponent(session.id);

function progress(module) {
  if (!module.total || !workspace.value) return null;
  const key = `jobsearch:learning-progress:${module.id}:${workspace.value.user.id}`;
  try {
    const record = JSON.parse(localStorage.getItem(key));
    if (Number.isInteger(record?.completed) && record.completed >= 0 && record.completed <= module.total) {
      return {completed: record.completed, resume: /^#[a-z0-9-]{1,40}$/.test(record.resume) ? record.resume : ''};
    }
  } catch {}
  return {completed:0, resume:''};
}

async function logout() {
  signingOut.value = true;
  error.value = '';
  try {
    const response = await fetch('/api/account/logout', {
      method:'POST', headers:{'X-Account-Request':'1'}, cache:'no-store',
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
    const response = await fetch('/api/workspace/home', {cache:'no-store'});
    if (response.status === 401) {
      location.replace('/account/');
      return;
    }
    if (!response.ok) throw new Error();
    workspace.value = await response.json();
  } catch {
    error.value = '工作台暂时无法加载，请刷新后重试。';
  }
});
</script>

<template>
  <div class="workspace-shell">
    <p v-if="error" class="status" data-error="true" role="status">{{ error }}</p>
    <p v-if="!workspace && !error" role="status">正在载入工作台…</p>
    <template v-if="workspace">
      <header class="workspace-hero">
        <div>
          <p>面试学习中心</p>
          <h1>学习工作台</h1>
          <p>你好，{{ workspace.user.display_name || workspace.user.username }}。从学习课程继续，或回到自己的面试记录。</p>
        </div>
        <button type="button" :disabled="signingOut" @click="logout">退出登录</button>
      </header>
      <section class="workspace-section">
        <h2>我的模块</h2>
        <div class="workspace-grid">
          <article v-for="module in workspace.modules" :key="module.id" class="workspace-tile">
            <h3>{{ module.title }}</h3>
            <p>{{ module.description }}</p>
            <template v-if="module.total">
              <progress :value="progress(module).completed" :max="module.total" :aria-label="module.title + '进度'"></progress>
              <small>{{ progress(module).completed }} / {{ module.total }} {{ module.unit }}</small>
            </template>
            <a :href="module.href + (progress(module)?.resume || '')">{{ module.id === 'account' ? '管理账号' : progress(module)?.resume ? '继续学习' : '进入模块' }} →</a>
          </article>
        </div>
      </section>
      <section class="workspace-section workspace-history">
        <div class="workspace-history-heading"><h2>我的面试</h2><a href="/mock-interview/">进入面试 →</a></div>
        <p v-if="!workspace.recent_interviews.length">你还没有面试记录。可以新建一次模拟面试。</p>
        <template v-else>
          <p>共 {{ workspace.interview_count }} 场</p>
          <ul><li v-for="session in workspace.recent_interviews" :key="session.id">
            <a :href="interviewLink(session)">{{ session.title }}</a>
            <small>{{ formatDate(session.created_at) }} · {{ label(session) }}</small>
          </li></ul>
        </template>
      </section>
    </template>
  </div>
</template>
