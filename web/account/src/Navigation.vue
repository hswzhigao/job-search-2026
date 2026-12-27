<script setup>
import { clearBriefs } from '../../shared/match-brief.js';
import {ref, onMounted, onUnmounted, computed} from 'vue';
import {Send, ChevronDown, Menu, X, ChartColumn, Settings2, UserRound, LogOut} from '@lucide/vue';
import {modules, context, courses} from './portal.js';

const props = defineProps({active:String});
const primary = {resumes:'简历管理', match:'JD 匹配', mock:'模拟面试', notes:'我的笔记'};
const name = computed(() => context.value?.user.display_name || context.value?.user.username);
const panel = ref('');
const mobile = ref(false);
const bar = ref(null);
function close() {
  panel.value = '';
  mobile.value = false;
}
function outside(event) {
  if (!event.composedPath().includes(bar.value)) close();
}
onMounted(() => document.addEventListener('click', outside));
onUnmounted(() => document.removeEventListener('click', outside));
async function logout() {
  if (!window.dispatchEvent(new Event('workspace:beforelogout',{cancelable:true}))) return;
  try {
    const result = await fetch('/api/account/logout',{method:'POST',headers:{'X-Account-Request':'1'}});
    if (!result.ok && result.status !== 401) throw new Error();
    window.dispatchEvent(new Event('workspace:logout'));
    clearBriefs();
    location.replace('/account/');
  } catch {
    window.alert('退出失败，请稍后重试。');
  }
}
</script>
<template>
  <div ref="bar" class="js-bar" @keydown.esc="close">
    <div class="js-inner">
      <a href="/" class="js-brand"><i><Send :size="21"/></i>求职研习</a>
      <nav v-if="context" aria-label="主导航" :class="{expanded:mobile}">
        <a href="/" :aria-current="active==='home' ? 'page' : null">工作台</a>
        <template v-for="(label,id) in primary" :key="id">
          <a v-if="modules[id]" :href="modules[id].href" :aria-current="active===id ? 'page' : null">{{ label }}</a>
        </template>
        <div v-if="courses.length" class="js-menu">
          <button :aria-expanded="panel==='courses'" :class="{here:courses.some(c=>c.id===active)}"
            @click="panel=panel==='courses'?'':'courses'">学习中心 <ChevronDown :size="15"/></button>
          <div v-if="panel==='courses'" class="js-pop">
            <a v-for="item in courses" :key="item.id" :href="item.href">{{ item.title }}</a>
          </div>
        </div>
      </nav>
      <slot/>
      <template v-if="context">
        <div class="js-menu js-user">
          <button :aria-expanded="panel==='user'" aria-label="账号菜单" @click="mobile=false;panel=panel==='user'?'':'user'">
            <b>{{ name.slice(0,1).toUpperCase() }}</b><span>{{ name }}</span><ChevronDown :size="15"/>
          </button>
          <div v-if="panel==='user'" class="js-pop">
            <a v-if="modules.admin" :href="modules.admin.href"><ChartColumn :size="17"/>访问统计</a>
            <a v-if="modules.account" :href="modules.account.href"><UserRound :size="17"/>账号设置</a>
            <a v-if="modules.model" :href="modules.model.href"><Settings2 :size="17"/>模型与额度</a>
            <button @click="logout"><LogOut :size="17"/>退出登录</button>
          </div>
        </div>
        <button class="js-toggle" aria-label="导航菜单" :aria-expanded="mobile" @click="panel='';mobile=!mobile">
          <X v-if="mobile"/><Menu v-else/>
        </button>
      </template>
    </div>
  </div>
</template>
