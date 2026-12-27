<script setup>
import {computed, onMounted, onUnmounted, ref, watch} from 'vue';
import {ArrowLeft, RefreshCw} from '@lucide/vue';
import {workspaceRequest} from './workspace-api.js';

const periods = {today:'今天', yesterday:'昨天', week:'近 7 天', month:'近 30 天'};
const labels = {all:'全部动态',visit:'访问',login:'登录',register:'注册',accounts:'注册账号'};
const cards = {visits:'页面访问', ips:'独立 IP', members:'活跃账号', logins:'成功登录', registered:'新增注册'};
const period = ref('week');
const kind = ref('all');
const exclude = ref(false);
const page = ref(1);
const showIP = ref(false);
const report = ref(null);
const error = ref('');
const pending = ref(false);
const roster = computed(() => kind.value === 'accounts');
const pages = computed(() => Math.max(1,Math.ceil(report.value.total/report.value.limit)));
const clock = new Intl.DateTimeFormat('zh-CN', {timeZone:'Asia/Shanghai', year:'numeric',
  month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',second:'2-digit',hour12:false});
const time = value => value ? clock.format(new Date(value)) : '暂无记录';
function address(ip) {
  if (!ip) return '未知';
  if (showIP.value) return ip;
  if (ip.includes(':')) return ip.split(':').slice(0,2).join(':') + ':…';
  return ip.replace(/\d+$/, '*');
}
let sequence = 0;
async function refresh() {
  const current = ++sequence;
  error.value = '';
  pending.value = true;
  report.value = null;
  const params = new URLSearchParams({period:period.value,kind:kind.value,page:page.value,exclude_self:exclude.value});
  try {
    const data = await workspaceRequest('/admin/activity?'+params);
    if (sequence === current) report.value = data;
  } catch (e) {
    if (sequence === current) error.value = e.message;
  } finally {
    if (sequence === current) pending.value = false;
  }
}
watch([period,kind,exclude], () => { page.value=1; showIP.value=false; },{flush:'sync'});
watch([period,kind,exclude,page],refresh);
function clearReport() {
  sequence++;
  report.value = null;
  showIP.value = false;
}
function restore(event) {
  if (event.persisted) location.reload();
}
onMounted(() => {
  window.addEventListener('pagehide',clearReport);
  window.addEventListener('pageshow',restore);
  refresh();
});
onUnmounted(() => {
  window.removeEventListener('pagehide',clearReport);
  window.removeEventListener('pageshow',restore);
});
</script>
<template>
  <main class="audit">
    <a href="/"><ArrowLeft :size="15"/>返回工作台</a>
    <header>
      <div><h1>访问统计</h1><p>超级管理员 · 北京时间 · 访问明细保留 30 天</p></div>
      <button @click="refresh" :disabled="pending"><RefreshCw :size="15"/>刷新</button>
    </header>
    <div class="filters">
      <div class="options">
        <button v-for="(label,id) in periods" :key="id" :aria-pressed="period===id" @click="period=id">{{ label }}</button>
      </div>
      <label><input type="checkbox" v-model="exclude">排除我的账号</label>
    </div>
    <p v-if="error" role="alert">{{ error }}</p>
    <p v-else-if="pending" role="status">正在读取统计…</p>
    <template v-if="report">
      <section class="metrics" :aria-label="periods[period]+'统计'">
        <div v-for="(label,key) in cards" :key="key"><span>{{ label }}</span><strong>{{ report.summary[key] }}</strong></div>
      </section>
      <section class="events">
        <div class="filters">
          <nav class="options" aria-label="记录类型">
            <button v-for="(label,id) in labels" :key="id" :aria-pressed="kind===id" @click="kind=id">
              {{ label }}{{ id==='accounts' ? ' · '+report.summary.accounts : '' }}
            </button>
          </nav>
          <label v-if="!roster"><input type="checkbox" v-model="showIP">显示完整 IP</label>
        </div>
        <p v-if="roster">以下为全部注册账号。最近活动仅统计近 30 天内能关联账号的记录。</p>
        <p v-else>注册后自动登录只计注册。历史日志仅补录部分访问，不含登录和账号关联，不能从 IP 判断具体身份。</p>
        <div v-if="report.items.length" class="scroll">
          <table v-if="roster">
            <thead><tr><th>注册用户名</th><th>登录方式</th><th>注册时间</th><th>最近活动</th></tr></thead>
            <tbody><tr v-for="row in report.items" :key="row.username">
              <td>{{ row.username }}{{ row.own ? '（我）' : '' }}</td><td>{{ row.method }}</td>
              <td>{{ time(row.at) }}</td><td>{{ time(row.last) }}</td>
            </tr></tbody>
          </table>
          <table v-else>
            <thead><tr><th>时间</th><th>用户名</th><th>事件</th><th>页面 / 方式</th><th>IP 地址</th><th>设备</th></tr></thead>
            <tbody><tr v-for="(row,i) in report.items" :key="i">
              <td>{{ time(row.at) }}</td><td>{{ row.username || (row.historical ? '历史日志' : '未登录') }}{{ row.own ? '（我）' : '' }}</td>
              <td><span class="tag" :class="row.event">{{ labels[row.event] }}</span></td>
              <td>{{ row.detail }}</td><td><code>{{ address(row.ip) }}</code></td><td>{{ row.device }}</td>
            </tr></tbody>
          </table>
        </div>
        <div v-else class="empty">暂无符合条件的记录</div>
        <footer><span>共 {{ report.total }} 条</span>
          <button :disabled="page===1" @click="page--">上一页</button>{{ page }} / {{ pages }}
          <button :disabled="page>=pages" @click="page++">下一页</button>
        </footer>
      </section>
      <p>独立 IP 包含访问、登录和注册请求，可能来自共享网络或自动程序。排除本人仅适用于有关联账号的记录。设备类型根据浏览器信息估计。</p>
    </template>
  </main>
</template>
<style scoped>
.audit {width:min(1160px,92%);margin:30px auto 52px;color:#183c37}
.audit a,button,header,.filters,.options,label,footer{display:flex;align-items:center;gap:8px}
.audit a{color:#14675e;text-decoration:none;width:fit-content;font-size:14px}
header,.filters{justify-content:space-between;flex-wrap:wrap;margin:18px 0}
h1{font-size:28px;line-height:1.35;margin:0}
p,label{font-size:13px;color:#566b6b;margin:6px 0 0}
label{cursor:pointer}input{width:16px;min-height:16px;accent-color:#087467}
button{font-size:14px;color:#2d514c;font-weight:550;border:1px solid #d5e3e1;background:white;padding:8px 13px}
button[aria-pressed=true]{background:#086d62;border-color:#086d62;color:white}
button[aria-pressed=false]:hover{background:#e2efec}
button:disabled{opacity:.5}
.metrics{display:grid;gap:14px;grid-template-columns:repeat(5,1fr)}
.metrics div,.events{background:white;border:1px solid #dfebe9;border-radius:16px;padding:20px}
.metrics span{color:#516862;font-size:14px}
.metrics strong{display:block;font-size:30px;font-variant-numeric:tabular-nums}
.events{margin:19px 0 14px;min-width:0}
.events .filters{margin:0 0 12px}
.options{flex-wrap:wrap;gap:5px}
.scroll{overflow:auto;margin:18px 0;max-height:65vh}
table{border-collapse:collapse;width:100%;font-size:14px;text-align:left;white-space:nowrap}
th,td{padding:14px 12px;border-bottom:1px solid #e8eeed}
th{background:#f2f7f6;color:#45615d;position:sticky;top:0}
.tag{background:#eff3f7;color:#49607d;border-radius:5px;padding:4px 8px;font-size:13px}
.tag.register{background:#dcf6eb;color:#086554}.tag.login{background:#e4edff;color:#305ca0}
.empty{text-align:center;padding:48px;color:#5c6f70}
footer{font-size:13px;gap:12px}footer span{margin-right:auto}
@media(max-width:720px){
.metrics{grid-template-columns:repeat(3,1fr);gap:8px}
.metrics div,.events{padding:12px;border-radius:12px}
.metrics strong{font-size:24px}.metrics span{font-size:12px}
button{font-size:13px;padding:7px 9px}footer{gap:6px}h1{font-size:24px}
}
</style>
