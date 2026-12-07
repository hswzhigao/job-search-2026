<script setup>
import {computed, onMounted, onUnmounted, ref} from 'vue';

const mode = ref('login');
const busy = ref(true);
const user = ref(null);
const username = ref('');
const password = ref('');
const confirmation = ref('');
const message = ref('');
const error = ref(false);
const captchaId = ref('');
const captchaAnswer = ref('');
const captchaSrc = ref('');
const captchaLoading = ref(false);
const captchaProblem = ref('');

const register = computed(() => mode.value === 'register');

function status(text = '', failed = false) {
  message.value = text;
  error.value = failed;
}

async function call(action, body) {
  const response = await fetch('/api/account/' + action, {
    method:body === undefined ? 'GET' : 'POST',
    ...(body === undefined ? {} : {
      headers:{'Content-Type':'application/json','X-Account-Request':'1'},
      body:JSON.stringify(body),
    }),
    credentials:'same-origin',
    cache:'no-store',
  });
  if (response.status === 204) return;
  const data = await response.json().catch(() => null);
  if (!response.ok) {
    const detail = typeof data?.detail === 'string' ? data.detail : response.status === 429 ?
      '操作过于频繁，请稍后重试。' : '账号服务暂时不可用，请稍后重试。';
    throw Object.assign(new Error(detail), {status:response.status});
  }
  return data;
}

function clearCaptcha() {
  if (captchaSrc.value) URL.revokeObjectURL(captchaSrc.value);
  captchaId.value = '';
  captchaAnswer.value = '';
  captchaSrc.value = '';
}

async function refreshCaptcha() {
  if (captchaLoading.value) return;
  captchaLoading.value = true;
  clearCaptcha();
  captchaProblem.value = '';
  try {
    const response = await fetch('/api/account/captcha', {cache:'no-store', credentials:'same-origin'});
    const id = response.headers.get('X-Captcha-Id');
    if (!response.ok || !id) throw new Error(response.status === 429
      ? '刷新太频繁，请稍后再试。' : '验证码加载失败，请点击重试。');
    captchaSrc.value = URL.createObjectURL(await response.blob());
    captchaId.value = id;
  } catch (failure) {
    captchaProblem.value = failure.message || '验证码加载失败，请点击重试。';
  } finally {
    captchaLoading.value = false;
  }
}

function select(kind) {
  if (busy.value || mode.value === kind) return;
  mode.value = kind;
  password.value = '';
  confirmation.value = '';
  status();
}

async function submit() {
  if (busy.value || !captchaId.value) return;
  if (register.value && password.value !== confirmation.value) {
    status('两次输入的密码不一致。', true);
    return;
  }
  busy.value = true;
  status(register.value ? '正在创建账号…' : '正在登录…');
  try {
    user.value = await call(mode.value, {
      username:username.value.trim(), password:password.value,
      captcha_id:captchaId.value, captcha_code:captchaAnswer.value.trim(),
    });
    clearCaptcha();
    password.value = '';
    confirmation.value = '';
    location.replace('/');
  } catch (e) {
    status(e.message || '请求失败，请稍后重试。', true);
    await refreshCaptcha();
  } finally {
    busy.value = false;
  }
}

async function logout() {
  if (busy.value) return;
  busy.value = true;
  status('正在退出…');
  try {
    await call('logout', {});
    user.value = null;
    mode.value = 'login';
    status('已退出登录。');
    await refreshCaptcha();
  } catch (e) {
    status(e.message || '退出失败，请重试。', true);
  } finally {
    busy.value = false;
  }
}

onMounted(async () => {
  const url = new URL(location.href);
  const googleStatus = url.searchParams.get('google');
  if (googleStatus) {
    const messages = new Map([
      ['cancelled', 'Google 登录已取消。'],
      ['invalid', '这次 Google 登录已失效，请重新开始。'],
      ['unavailable', 'Google 登录服务暂时无法连接，请稍后重试或使用本站账号。'],
    ]);
    if (messages.has(googleStatus)) status(messages.get(googleStatus), googleStatus !== 'cancelled');
    url.searchParams.delete('google');
    history.replaceState(null, '', url);
  }
  try {
    user.value = await call('me');
    if (new URL(location.href).searchParams.get('view') !== 'profile') location.replace('/');
  }
  catch (e) {
    if (e.status !== 401) status(e.message, true);
  } finally {
    if (!user.value) await refreshCaptcha();
    busy.value = false;
  }
});
onUnmounted(clearCaptcha);
</script>

<template>
  <section class="account-shell">
    <div class="account-intro">
      <p>面试学习中心</p>
      <h1>你的学习账号</h1>
      <p>用本站账号登录，在这里查看自己的登录状态。</p>
    </div>
    <div class="account-card">
      <div v-if="user">
        <span class="user-icon" aria-hidden="true">{{ (user.display_name || user.username)[0].toUpperCase() }}</span>
        <h2>已登录</h2>
        <dl>
          <dt>用户名</dt><dd>{{ user.username }}</dd>
          <dt>姓名 / 昵称</dt><dd>{{ user.display_name || '未设置' }}</dd>
          <dt>邮箱</dt><dd>{{ user.email || '未设置' }}<small v-if="user.email"> · {{ user.email_verified ? '已验证' : '未验证' }}</small></dd>
          <dt>注册日期</dt><dd>{{ new Date(user.created_at).toLocaleDateString('zh-CN') }}</dd>
        </dl>
        <div class="workspace-actions"><a href="/" class="primary">返回首页</a><button class="secondary" type="button" :disabled="busy" @click="logout">退出登录</button></div>
      </div>
      <template v-else>
        <div class="mode-choice" aria-label="账号操作">
          <button :aria-pressed="!register" type="button" @click="select('login')">登录</button>
          <button :aria-pressed="register" type="button" @click="select('register')">注册</button>
        </div>
        <h2>{{ register ? '注册本站账号' : '登录本站账号' }}</h2>
        <form @submit.prevent="submit">
          <label for="username">用户名</label>
          <input id="username" v-model.trim="username" name="username" autocomplete="username"
            pattern="[A-Za-z0-9_\-]{3,32}" maxlength="32" autocapitalize="none" spellcheck="false" required
            :aria-describedby="register ? 'username-hint' : undefined" :disabled="busy">
          <small v-if="register" id="username-hint">3–32 个英文字母、数字、下划线或短横线。</small>
          <label for="password">密码</label>
          <input :key="mode" id="password" v-model="password" name="password" type="password"
            :autocomplete="register ? 'new-password' : 'current-password'" :minlength="register ? 6 : 1"
            maxlength="128" required :disabled="busy">
          <template v-if="register">
            <label for="confirmation">确认密码</label>
            <input id="confirmation" v-model="confirmation" type="password" autocomplete="new-password"
              aria-describedby="password-hint" minlength="6" maxlength="128" required :disabled="busy">
            <small id="password-hint">至少 6 个字符。目前请自行妥善保存密码。</small>
          </template>
          <label for="captcha-answer">图片验证码</label>
          <div class="captcha-field">
            <input id="captcha-answer" v-model.trim="captchaAnswer" name="captcha" autocomplete="off" autocapitalize="characters"
              spellcheck="false" pattern="[A-Za-z0-9]{5}" minlength="5" maxlength="5" placeholder="输入图中 5 个字符"
              aria-describedby="captcha-help" required :disabled="busy || !captchaId">
            <button class="captcha-image" type="button" aria-label="刷新图片验证码" :disabled="busy || captchaLoading" @click="refreshCaptcha">
              <img v-if="captchaSrc" :src="captchaSrc" alt="图片验证码" width="175" height="56">
              <span v-else>{{ captchaLoading ? '加载中…' : '加载验证码' }}</span>
            </button>
          </div>
          <small id="captcha-help" aria-live="polite">{{ captchaProblem || '看不清可点击图片刷新，英文字母不区分大小写。' }}</small>
          <button class="primary" type="submit" :disabled="busy || !captchaId">{{ register ? '注册并登录' : '登录' }}</button>
        </form>
        <a class="google-login" href="/auth/google/start">使用 Google 登录</a>
      </template>
      <p v-if="message" class="status" :data-error="error" role="status">{{ message }}</p>
    </div>
  </section>
</template>
