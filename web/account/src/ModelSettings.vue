<script setup>
import { onMounted, reactive, ref } from 'vue';
import { workspaceRequest } from './workspace-api.js';

const settings = reactive({base_url:'', model:'', api_key:''});
const quota = reactive({maximum:20, used:0});
const saved = ref(false);
const ready = ref(false);
const busy = ref(false);
const message = ref('');
const failure = ref(false);

async function run(action, success = '') {
  busy.value = true;
  message.value = '';
  failure.value = false;
  try {
    await action();
    message.value = success;
  } catch (error) {
    failure.value = true;
    message.value = error.message;
  } finally {
    busy.value = false;
  }
}
function populate(profile) {
  saved.value = Boolean(profile?.has_api_key);
  Object.assign(settings, {base_url:profile?.base_url || '', model:profile?.model || '', api_key:''});
}
onMounted(() => run(async () => {
  const [profile, limit] = await Promise.all([workspaceRequest('/model'), workspaceRequest('/resume-quota')]);
  populate(profile);
  Object.assign(quota,limit);
  ready.value = true;
}));
function save() {
  return run(async () => populate(await workspaceRequest('/model','PUT',settings)), '个人模型已保存。新面试会默认选中这个模型。');
}
function remove() {
  if (!window.confirm('删除个人模型配置？已有面试使用该模型时需要先重新配置。')) return;
  return run(async () => {await workspaceRequest('/model','DELETE'); populate(null);}, '已删除个人配置。');
}
function saveQuota() {
  return run(async () => Object.assign(quota,await workspaceRequest('/resume-quota','PUT',{maximum:quota.maximum})), '简历额度已保存。');
}
</script>

<template>
  <div class="workspace-shell tools-shell">
    <a href="/">← 返回工作台</a>
    <h1>个人模型与额度</h1>
    <p v-if="message" class="status" :data-error="failure" role="status">{{ message }}</p>
    <form class="tools-panel" @submit.prevent="save">
      <fieldset :disabled="busy || !ready">
        <legend>个人模型</legend>
        <label>模型 API 地址 <input v-model.trim="settings.base_url" type="url" placeholder="https://api.example.com/v1" maxlength="500" required></label>
        <small>填写 OpenAI 兼容 API 的基础地址。应用会追加 /chat/completions。</small>
        <label>模型名称 <input v-model.trim="settings.model" maxlength="160" required placeholder="例如 deepseek-chat"></label>
        <label>API Key <input v-model="settings.api_key" type="password" autocomplete="new-password" maxlength="2048"
          :required="!saved" :placeholder="saved ? '已保存，留空保留现有密钥' : '输入模型服务商提供的密钥'"></label>
        <div class="tools-actions">
          <button class="primary" type="submit">保存模型</button>
          <button v-if="saved" type="button" @click="run(() => workspaceRequest('/model/test','POST'), '连接测试通过。')">测试已保存模型</button>
          <button v-if="saved" type="button" @click="remove">删除个人配置</button>
        </div>
      </fieldset>
    </form>
    <form class="tools-panel" @submit.prevent="saveQuota">
      <fieldset :disabled="busy || !ready">
        <legend>简历额度</legend>
        <label>保存上限 <input type="number" v-model.number="quota.maximum" min="1" max="50" required></label>
        <small>当前已保存 {{ quota.used }} 份。默认 20 份，最多可设置 50 份。</small>
        <div class="tools-actions"><button type="submit">保存额度</button></div>
      </fieldset>
    </form>
  </div>
</template>
