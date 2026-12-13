<script setup>
import {computed, onMounted, reactive, ref} from 'vue';
import {Plus, X, KeyRound, Server, Star, PencilLine, Trash2, PlugZap} from '@lucide/vue';
import {workspaceRequest} from './workspace-api.js';

const presets = [
  {title:'DeepSeek', url:'https://api.deepseek.com', hint:'deepseek-flash'},
  {title:'OpenAI', url:'https://api.openai.com/v1', hint:'gpt-4.1-mini'},
  {title:'OpenRouter', url:'https://openrouter.ai/api/v1', hint:'openai/gpt-4.1-mini'},
  {title:'自定义', url:'', hint:'服务商提供的模型 ID'}
];
const models=ref([]), shared=ref([]), quota=reactive({maximum:20,used:0});
const dialog=ref(), original=ref(null), service=ref(presets[0]);
const fields=reactive({model:'',base_url:'',api_key:''});
const ready=ref(false), busy=ref(false), message=ref(''), failure=ref(false), testing=ref('');
const newKey=computed(()=>!original.value || original.value.base_url!==fields.base_url.replace(/\/+$/,''));
const urlFor=row=>'/models/'+encodeURIComponent(row.name);

async function run(action, success=''){
  if(busy.value) return;
  busy.value=true;
  message.value='';
  failure.value=false;
  try {
    await action();
    message.value=success;
  } catch(error) {
    failure.value=true;
    message.value=error.message;
  } finally {
    busy.value=false;
    testing.value='';
  }
}

function refresh(){
  return run(async()=>{
    const [personal,all,limit]=await Promise.all([
      workspaceRequest('/models'),workspaceRequest('/providers'),workspaceRequest('/resume-quota')
    ]);
    models.value=personal;
    shared.value=all.filter(item=>!personal.some(p=>p.name===item.name));
    Object.assign(quota,limit);
    ready.value=true;
  });
}
onMounted(refresh);
function start(row=null){
  message.value='';
  failure.value=false;
  original.value=row;
  service.value=row ? presets.find(p=>p.url===row.base_url) || presets.at(-1) : presets[0];
  Object.assign(fields,{base_url:row?.base_url || service.value.url,model:row?.model || '',api_key:''});
  dialog.value.showModal();
}
function choose(preset){
  if(service.value.title===preset.title) return;
  service.value=preset;
  Object.assign(fields,{base_url:preset.url,model:'',api_key:''});
  message.value='';
}
function close(){
  fields.api_key='';
  message.value='';
  dialog.value.close();
}
function save(){
  const old=original.value;
  return run(async()=>{
    models.value=await workspaceRequest(old ? urlFor(old) : '/models',old?'PUT':'POST',{...fields});
    close();
  }, old?'配置已更新。':'模型已添加，可在列表中测试连接。');
}
function makeDefault(row){
  return run(async()=>{
    models.value=await workspaceRequest(urlFor(row)+'/default','POST');
  },'默认模型已设为 '+row.label+' · '+row.model+'。');
}
function test(row){
  testing.value=row.name;
  return run(()=>workspaceRequest(urlFor(row)+'/test','POST'),row.label+' · '+row.model+' 连接测试通过。');
}
function remove(row){
  if(!window.confirm('删除 '+row.label+' · '+row.model+'？使用它的历史面试将无法继续调用该配置。')) return;
  return run(async()=>{
    models.value=await workspaceRequest(urlFor(row),'DELETE');
  },'已删除这条配置。');
}
function saveQuota(){
  return run(async()=>Object.assign(quota,await workspaceRequest('/resume-quota','PUT',{maximum:quota.maximum})), '简历额度已保存。');
}
</script>

<template>
  <main class="workspace-shell tools-shell model-page">
    <h1>模型与额度</h1>
    <section class="tools-panel">
      <header>
        <h2>我的模型 <span v-if="ready">{{ models.length }}</span></h2>
        <button type="button" class="primary" :disabled="busy || !ready" @click="start()"><Plus/>添加模型</button>
      </header>
      <p class="sub">默认模型会在新任务中优先选中。切换默认模型不会更改已有面试的选择。</p>
      <div v-if="message && !dialog?.open" class="status" role="status" :data-error="failure">{{ message }}</div>
      <button v-if="!ready && !busy" @click="refresh">重新加载</button>
      <p v-else-if="!ready">正在读取模型…</p>
      <div v-else-if="!models.length" class="empty">
        <KeyRound/><strong>还没有个人模型</strong>
        <small>可添加 DeepSeek、OpenAI、OpenRouter 或其他兼容服务。</small>
      </div>
      <article v-for="row in models" :key="row.name" class="model-row" :aria-label="row.label+' '+row.model">
        <div class="model-name">
          <b>{{ row.label }}</b><span v-if="row.default" class="badge"><Star/>默认</span>
          <strong>{{ row.model }}</strong>
          <small>{{ row.base_url }} · 密钥已保存</small>
        </div>
        <div class="buttons">
          <button v-if="!row.default" :disabled="busy" @click="makeDefault(row)">设为默认</button>
          <button :disabled="busy" @click="test(row)"><PlugZap/>{{ testing===row.name?'测试中…':'测试连接' }}</button>
          <button :disabled="busy" @click="start(row)"><PencilLine/>编辑</button>
          <button :disabled="busy" class="remove" @click="remove(row)"><Trash2/>删除</button>
        </div>
      </article>
      <p v-if="models.length" class="foot">连接测试只发送简短测试文字，可能产生少量 API 费用。</p>
    </section>
    <section class="tools-panel" v-if="shared.length">
      <h2><Server/>站点提供</h2>
      <p class="sub">由站点统一配置，无需填写个人密钥。</p>
      <div class="shared"><span v-for="row in shared" :key="row.name">{{ row.label || row.name }} · {{ row.model }}</span></div>
    </section>
    <form class="tools-panel" @submit.prevent="saveQuota">
      <fieldset :disabled="busy || !ready">
        <legend>简历额度</legend>
        <div class="quota">
          <label>保存上限 <input type="number" min="1" max="50" required v-model.number="quota.maximum"></label>
          <button type="submit">保存额度</button>
          <small>已保存 {{ quota.used }} 份，最多可设置 50 份。</small>
        </div>
      </fieldset>
    </form>
    <dialog ref="dialog" class="tools-panel editor" aria-labelledby="model-heading" @cancel.prevent="!busy && close()">
      <form @submit.prevent="save">
        <fieldset :disabled="busy">
          <header>
            <h2 id="model-heading">{{ original?'编辑模型':'添加模型' }}</h2>
            <button aria-label="关闭" type="button" @click="close"><X/></button>
          </header>
          <p>模型服务商</p>
          <div class="presets">
            <button type="button" v-for="item in presets" :key="item.title" :aria-pressed="service.title===item.title" @click="choose(item)">{{ item.title }}</button>
          </div>
          <label>API 基础地址
            <input type="url" v-model.trim="fields.base_url" @input="fields.api_key=''" :readonly="!!service.url" maxlength="500" required placeholder="https://api.example.com/v1">
          </label>
          <small v-if="!service.url">使用公网 HTTPS 地址，系统会追加 /chat/completions。请确认服务商可信。</small>
          <label>模型 ID
            <input required maxlength="160" v-model.trim="fields.model" :placeholder="'例如 '+service.hint" autocomplete="off" autocapitalize="none" spellcheck="false">
          </label>
          <small>{{ service.title==='OpenRouter'?'填写完整的「厂商/模型」标识。':'请使用此账号可调用、支持 Chat Completions 的文本模型。' }}</small>
          <label>API Key
            <input type="password" autocomplete="new-password" v-model="fields.api_key" maxlength="2048" :required="newKey"
              :placeholder="newKey?'输入当前服务商的密钥':'留空保留原密钥'">
          </label>
          <small>密钥加密保存，不会回显。更换地址需重新填写。</small>
          <div v-if="message && failure" class="status" role="alert" data-error="true">{{ message }}</div>
          <div class="buttons end">
            <button type="button" @click="close">取消</button>
            <button type="submit" class="primary">{{ busy?'保存中…':'保存模型' }}</button>
          </div>
        </fieldset>
      </form>
    </dialog>
  </main>
</template>

<style scoped>
.model-page header,.model-page h2,.model-page button,.buttons,.model-row,.badge,.quota,.shared{display:flex;align-items:center;gap:8px}
.model-page header,.model-row{justify-content:space-between}
.model-page h2{font-size:19px;margin:0}
.model-page h2 span,.shared span{background:#eff5f4;color:#395b58;border-radius:8px;padding:3px 10px;font-size:14px}
.model-page button{justify-content:center;font-size:14px;background:white;color:#234644;min-height:39px}
.model-page button.primary{color:white;background:#076e60}
.model-page button:not(.primary):not(:disabled):hover{background:#eff7f4}
.model-page svg{width:16px;height:16px}
.model-page .sub,.model-page .foot{font-size:14px;color:#59716f;margin:7px 0 14px}
.model-page .foot{margin:4px 0 0}
.model-page .empty{padding:30px 12px;background:#f7faf9;display:grid;justify-items:center;gap:7px;border-radius:10px;text-align:center}
.model-page .empty svg{color:#087467;width:28px;height:28px}
.model-row{padding:18px 0;border-top:1px solid #e1ebe8;gap:16px}
.model-name{min-width:0;overflow-wrap:anywhere}
.model-name b,.badge{font-size:13px;color:#076e60}
.model-name strong,.model-name small{display:block}
.model-name strong{font-size:17px;margin:3px 0}
.badge{display:inline-flex;border-radius:12px;background:#dff5eb;padding:2px 8px;margin-left:9px;gap:4px}
.badge svg{width:13px;height:13px}
.buttons,.shared,.quota{flex-wrap:wrap}
.buttons{flex-shrink:0}
.model-page button.remove{color:#ab463d}
.model-page .quota label{display:flex;align-items:center;gap:12px;margin:0}
.model-page .quota input{width:88px}
.model-page .editor{margin:auto;width:min(550px,94vw);color:inherit;max-height:92dvh}
.editor::backdrop{background:#12333366}
.editor p{margin:15px 0 6px}
.presets{display:grid;gap:7px;grid-template-columns:repeat(4,1fr)}
.presets button{padding:8px 2px}
.presets button[aria-pressed=true]{border-color:#087467;color:#006252;background:#e8f6f1;font-weight:600}
.model-page .editor input[readonly]{background:#eff4f3;color:#536c69}
.buttons.end{justify-content:flex-end;margin-top:20px}
@media(max-width:800px){
  .model-row{align-items:stretch;flex-direction:column;gap:10px}
  .model-row button{padding:7px 9px}
  .model-row button svg{display:none}
  .model-row .buttons{flex-shrink:1;gap:6px}
}
@media(max-width:500px){.presets{grid-template-columns:1fr 1fr}}
</style>
