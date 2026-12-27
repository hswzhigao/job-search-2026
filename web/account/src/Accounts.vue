<script setup>
import { UserRound, Settings2, Check, ChevronRight, CalendarDays, Mail } from '@lucide/vue';
import { clearBriefs } from '../../shared/match-brief.js';
import {context, loadContext} from './portal.js';
import {computed, onMounted, onUnmounted, ref} from 'vue';

const profile = ref({});
const checking = ref(true);
const modified = computed(() => user.value && (profile.value.username !== user.value.username ||
  profile.value.display_name !== (user.value.display_name || '') || profile.value.email !== (user.value.email || '')));
const problems = computed(() => ({
  username: /^[a-zA-Z0-9_-]{3,32}$/.test(profile.value.username || '') ? '' : '请输入 3–32 位英文字母、数字、下划线或短横线。',
  email: !profile.value.email || /^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(profile.value.email) ? '' : '请输入完整邮箱地址，例如 name@example.com，或留空。',
}));
function confirmLeave(event) {
  if (!modified.value) return;
  if (event.type === 'beforeunload') {
    event.preventDefault();
    event.returnValue = '';
  } else if (!window.confirm('资料尚未保存，确定退出吗？')) event.preventDefault();
}
function unprotect() {
  window.removeEventListener('beforeunload',confirmLeave);
  window.removeEventListener('workspace:beforelogout',confirmLeave);
  window.removeEventListener('workspace:logout',unprotect);
}
function resetProfile() {
  const {id, username, display_name, email} = user.value;
  profile.value = {account_id:id, username, display_name:display_name || '', email:email || ''};
}

async function saveProfile() {
  if (busy.value || !modified.value) return;
  if (problems.value.username || problems.value.email) {
    document.querySelector(problems.value.username ? '#profile-name' : '#contact')?.focus();
    return;
  }
  busy.value = true;
  status();
  try {
    user.value = await call('profile', {...profile.value, display_name:profile.value.display_name.trim()});
    resetProfile();
    if (context.value) context.value.user = user.value;
    status('基本信息已保存。');
  } catch (e) {
    status(e.status === 401 ? '登录已失效，请刷新并重新登录。' : e.message, true);
  } finally {
    busy.value = false;
  }
}

const mode = ref('login');
const busy = ref(true);
const user = ref(null);
const username = ref('');
const signupEmail = ref('');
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
    ...(body === undefined ? {headers:{'X-Workspace-Page':'account'}} : {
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
      ...(register.value ? {email:signupEmail.value.trim()} : {}),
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

onMounted(async () => {
  const url = new URL(location.href);
  const googleStatus = url.searchParams.get('google');
  if (googleStatus) {
    const messages = new Map([
      ['email_taken', '该邮箱已有本站账号，请使用原登录方式。系统不会自动合并账号。'],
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
    resetProfile();
    if (new URL(location.href).searchParams.get('view') !== 'profile') location.replace('/');
    else {
      document.title = '个人资料 · 求职研习';
      window.addEventListener('beforeunload',confirmLeave);
      window.addEventListener('workspace:beforelogout',confirmLeave);
      window.addEventListener('workspace:logout',unprotect);
      await loadContext('profile');
    }
  }
  catch (e) {
    if (e.status !== 401) status(e.message, true);
  } finally {
    checking.value = false;
    busy.value = false;
    // Allow choosing registration while the image loads. Submit still requires the challenge.
    if (!user.value) await refreshCaptcha();
  }
});
onUnmounted(unprotect);
onUnmounted(clearCaptcha);
</script>

<template>
  <p v-if="checking" role="status" class="workspace-shell">正在读取账号…</p>
  <main v-else-if="user" class="studio">
    <header class="studio-head"><h1>账号设置</h1></header>
    <div class="studio-layout">
      <aside class="paper profile-side">
        <div class="identity">
          <b>{{ Array.from(user.display_name || user.username)[0].toUpperCase() }}</b>
          <div><strong>{{ user.display_name || user.username }}</strong><small>@{{ user.username }}</small></div>
        </div>
        <nav aria-label="设置分类">
          <span aria-current="page"><UserRound/>个人资料</span>
          <a href="/?view=model"><Settings2/>模型与额度<ChevronRight/></a>
        </nav>
      </aside>
      <section class="paper profile-main">
        <div class="paper-title">
          <h2>个人资料</h2>
          <small><CalendarDays/>注册于 {{ new Date(user.created_at).toLocaleDateString('zh-CN') }}</small>
        </div>
        <form @submit.prevent="saveProfile" @input="status()" novalidate>
          <div class="profile-row">
            <label for="nickname">姓名或昵称</label>
            <div>
              <input id="nickname" v-model="profile.display_name" autocomplete="nickname" placeholder="输入你希望展示的名字" maxlength="120" :disabled="busy">
              <small>显示在工作台和账号菜单中，留空时显示用户名。</small>
            </div>
          </div>
          <div class="profile-row">
            <label for="profile-name">用户名</label>
            <div>
              <input id="profile-name" v-model.trim="profile.username" autocomplete="username" required maxlength="32"
                autocapitalize="none" :aria-invalid="!!problems.username" aria-describedby="username-tip" :disabled="busy">
              <small id="username-tip" :class="{invalid:problems.username}">{{ problems.username || '保存时转为小写。使用密码登录时，请输入新的用户名。' }}</small>
            </div>
          </div>
          <div class="profile-row">
            <label for="contact">联系邮箱</label>
            <div>
              <div class="mail-field"><Mail/><input id="contact" type="email" v-model.trim="profile.email" maxlength="254" autocomplete="email"
                :aria-invalid="!!problems.email" aria-describedby="email-tip" placeholder="name@example.com" :disabled="busy"></div>
              <small id="email-tip" :class="{invalid:problems.email}">{{ problems.email || ((profile.email ? (user.email_verified && user.email === profile.email ? '已验证。' : '未验证。') : '') + '一个邮箱只能绑定一个账号。修改联系邮箱不会更换 Google 登录账号。') }}</small>
            </div>
          </div>
          <footer class="studio-actions">
            <span class="save-feedback" role="status" :class="{invalid:error}">{{ message || (modified ? '有未保存的修改' : '') }}</span>
            <button type="button" :disabled="busy || !modified" @click="resetProfile(); status()">撤销修改</button>
            <button type="submit" class="solid" :disabled="busy || !modified"><Check/>{{ busy ? '正在保存…' : '保存修改' }}</button>
          </footer>
        </form>
      </section>
    </div>
  </main>
  <section v-else class="account-shell">
    <div class="account-intro">
      <h1>准备下一场面试</h1>
      <p>从修改简历、分析岗位要求，到模拟面试和复盘，接着上次的进度继续。</p>
    </div>
    <div class="account-card">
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
          <template v-if="register">
            <label for="signup-email">联系邮箱</label>
            <input id="signup-email" v-model.trim="signupEmail" name="email" type="email" maxlength="254"
              autocomplete="email" placeholder="name@example.com" :disabled="busy" required>
            <small>同一邮箱只能绑定一个账号。已有账号请用原方式登录。</small>
          </template>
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
      <small class="privacy-note">为统计访问和保障账号安全，本站记录访问时间、页面、IP 和设备类型。登录后关联账号，访问明细保留 30 天，仅管理员可见。</small>
      <p v-if="message" class="status" :data-error="error" role="status">{{ message }}</p>
    </div>
  </section>
</template>
