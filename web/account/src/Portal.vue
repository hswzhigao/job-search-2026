<script setup>
import {defineAsyncComponent, onMounted, ref} from 'vue';
import {ArrowUpRight} from '@lucide/vue';
import Navigation from './Navigation.vue';
import {context, modules, loadContext} from './portal.js';

const views = {
  admin:defineAsyncComponent(() => import('./AccessDashboard.vue')),
  home:defineAsyncComponent(() => import('./Workspace.vue')),
  model:defineAsyncComponent(() => import('./ModelSettings.vue')),
  resumes:defineAsyncComponent(() => import('./ResumeLibrary.vue')),
  match:defineAsyncComponent(() => import('./JdMatch.vue')),
  library:defineAsyncComponent(() => import('./LearningLibrary.vue')),
  account:defineAsyncComponent(() => import('./Accounts.vue')),
};
const query = new URLSearchParams(location.search).get('view');
const accountPage = location.pathname.startsWith('/account');
const view = accountPage ? 'account' : Object.hasOwn(views,query) ? query : 'home';
const error = ref('');
onMounted(async () => {
  if (accountPage) return;
  try {
    await loadContext(view);
    document.title = (modules.value[view]?.title || '工作台') + ' · 求职研习';
  } catch (e) {
    error.value = e.message;
  }
});
</script>
<template>
  <Navigation :active="view">
    <a v-if="view === 'home' || (accountPage && !context)" class="js-source"
       href="https://github.com/hswzhigao/job-search-2026" target="_blank" rel="noopener noreferrer"
       aria-label="GitHub 源码（新标签页打开）">
      <span>GitHub<small> 源码</small></span><ArrowUpRight :size="16" aria-hidden="true"/>
    </a>
  </Navigation>
  <p v-if="error" role="alert" class="workspace-shell">{{ error }} <a href="/">重新加载</a></p>
  <component v-else-if="accountPage || (context && (view === 'home' || modules[view]))"
    :is="views[view]" v-bind="['match','resumes'].includes(view) ? {accountId:context.user.id} : {}"/>
  <p v-else role="status" class="workspace-shell">{{ context ? '当前账号没有此模块权限。' : '正在加载工作台…' }}</p>
</template>
