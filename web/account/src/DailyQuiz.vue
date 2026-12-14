<script setup>
import {computed, nextTick, ref} from 'vue';
import {ListChecks, Volume2} from '@lucide/vue';
import PracticeHelp from './PracticeHelp.vue';
import {bank, forDay, groups, mix, session} from './quiz.js';

const props=defineProps({day:Number,record:Object,threads:Object,audio:Boolean});
const {day,record}=props;
const ids=forDay(day);
const mode=ref('');
const panel=ref();
const sessions=record.sessions;
const slot=kind=>kind+'-'+day;
const daily=computed(()=>sessions[slot('day')]);
const run=computed(()=>sessions[slot(mode.value)]);
const id=computed(()=>run.value.ids[run.value.pos]);
const q=computed(()=>bank[id.value]);
const picked=computed(()=>run.value.answers[id.value]);
const order=computed(()=>run.value.orders[run.value.pos]);
const letter=index=>'ABC'[order.value.indexOf(index)];
const count=s=>Object.keys(s?.answers || {}).length;
const correct=s=>Object.values(s.answers).filter(a=>a===0).length;
const missed=list=>list.filter(i=>record.latest[i]>0);
const errors=computed(()=>missed(ids));
const first=computed(()=>ids.filter(i=>record.first[i]!=null));
const firstRight=computed(()=>first.value.filter(i=>record.first[i]===0).length);
const labels={day:'每日练习',mix:'跨天混练',retry:'错题重做',mixRetry:'混练错题'};
const feedback=computed(()=>{
  const item=q.value;
  return {
    key:'quiz-'+id.value+'-'+picked.value,topic:item.topic,stem:item.stem,reason:item.reason,
    material:[item.topic,item.stem,...order.value.map(i=>letter(i)+' '+item.choices[i]),
      '我的选择 '+item.choices[picked.value],'正确答案 '+item.choices[0],item.reason,item.hint,item.knowledge].join('\n')
  };
});
function go(pos){
  run.value.pos=pos;
  nextTick(()=>{
    panel.value.focus({preventScroll:true});
    if(panel.value.getBoundingClientRect().top<60) panel.value.scrollIntoView({block:'start'});
  });
}
function open(kind, fresh=false){
  const key=slot(kind);
  if(!sessions[key] || fresh || kind==='retry'){
    const selected=kind==='mix'?mix(day,record.latest):kind==='retry'?errors.value:ids;
    sessions[key]=session(selected);
  }
  mode.value=kind;
  go(count(run.value)===run.value.ids.length ? run.value.ids.length : run.value.pos);
}
function choose(index){
  if(picked.value!=null) return;
  run.value.answers[id.value]=index;
  record.first[id.value]??=index;
  record.latest[id.value]=index;
}
function retryRound(){
  const key=mode.value.startsWith('mix')?'mixRetry':'retry';
  sessions[slot(key)]=session(missed(run.value.ids));
  mode.value=key;
  go(0);
}
function next(){
  const s=run.value;
  for(let step=1;step<=s.ids.length;step++){
    const pos=(s.pos+step)%s.ids.length;
    if(s.answers[s.ids[pos]]==null) return go(pos);
  }
  go(s.ids.length);
}
function listen(){
  const item=q.value;
  window.BackgroundAudio.play({title:item.topic,chapters:[{label:item.topic,
    text:[item.stem,'正确答案是 '+item.choices[0],item.reason,item.hint,item.knowledge].join('。\n')}]});
}
</script>

<template>
  <section class="daily" aria-label="每日练习">
    <div class="daily-top">
      <strong><ListChecks :size="19"/>每日练习 · {{ count(daily) }} / {{ ids.length }} 题</strong>
      <div class="daily-actions">
        <button v-if="errors.length && mode!=='retry'" class="lab-text" @click="open('retry')">错题重做 {{ errors.length }}</button>
        <button v-if="day>1 && mode!=='mix'" class="lab-text" @click="open('mix')">跨天混练</button>
        <button v-if="mode!=='day'" class="lab-outline" @click="open('day')">{{ mode?'回到今日':!count(daily)?'开始答题':count(daily)===ids.length?'查看成绩':'继续答题' }}</button>
        <button v-if="mode" class="lab-text" @click="mode=''">收起</button>
      </div>
    </div>
    <div v-if="mode" ref="panel" class="daily-body" tabindex="-1">
      <div class="daily-row">
        <strong>{{ labels[mode] }} · {{ correct(run) }} 对 / 已答 {{ count(run) }} 题</strong>
        <span v-if="mode.startsWith('mix')">第 1–{{ day }} 天 · 每天优先抽错题</span>
        <span v-else-if="first.length">当天首答 {{ firstRight }} / {{ first.length }} 对 · 待订正 {{ errors.length }}</span>
      </div>
      <div v-if="mode==='day'" class="daily-groups">
        <button v-for="(name,i) in groups" :key="name" :class="{current:q?.group===i}" @click="go(i*4)">
          {{ name }} <small>{{ ids.slice(i*4,i*4+4).filter(item=>run.answers[item]!=null).length }} / 4</small>
        </button>
      </div>
      <div class="daily-map">
        <button v-for="(item,i) in run.ids" :key="item" :aria-current="run.pos===i?'step':null"
          :class="{good:run.answers[item]===0,bad:run.answers[item]>0}"
          :aria-label="'第 '+(i+1)+' 题 '+(run.answers[item]==null?'未答':run.answers[item]===0?'正确':'错误')"
          @click="go(i)">{{ i+1 }}{{ run.answers[item]==null?'':run.answers[item]===0?'✓':'×' }}</button>
      </div>
      <template v-if="q">
        <div class="daily-row"><span>第 {{ q.day }} 天 · {{ groups[q.group] }}　/　单选 {{ run.pos+1 }} / {{ run.ids.length }}</span>
          <button v-if="count(run)===run.ids.length" class="lab-text" @click="go(run.ids.length)">查看成绩</button>
        </div>
        <h3>{{ q.stem }}</h3>
        <div class="daily-options">
          <button v-for="idx in order" :key="id+'-'+idx" :disabled="picked!=null" @click="choose(idx)"
            :class="{good:picked!=null && idx===0,bad:picked===idx && idx!==0}">
            <b>{{ letter(idx) }}</b><span>{{ q.choices[idx] }}</span><small v-if="picked===idx">你的选择</small>
          </button>
        </div>
        <div v-if="picked!=null" class="daily-feedback">
          <div role="status">
            <strong :class="{miss:picked!==0}">{{ picked===0?'答对了':'再想一步' }} · 正确答案 {{ letter(0) }}　{{ q.choices[0] }}</strong>
            <p>{{ q.reason }}</p>
            <p><b>解题提示</b>　{{ q.hint }}</p>
            <b>考点 · {{ q.topic }}</b>
            <p>{{ q.knowledge }}</p>
          </div>
          <div class="daily-actions">
            <PracticeHelp :number="Math.ceil(q.day/3)" :stage="(q.day-1)%3" :threads="threads" :quiz="feedback"/>
            <button v-if="audio" class="lab-text" @click="listen"><Volume2 :size="16"/>听本题讲解</button>
            <button class="lab-primary" @click="next">{{ count(run)===run.ids.length?'本轮总结':'下一题' }}</button>
          </div>
        </div>
      </template>
      <div v-else class="daily-end" role="status">
        <h3>本轮答对 {{ correct(run) }} / {{ run.ids.length }} 题</h3>
        <p v-if="missed(run.ids).length">点击题号回看解析。下面这些考点还需要练习。</p>
        <p v-else>这组题已全部答对或订正。试着关掉解析，用自己的话讲清一个失败案例和验证方法。</p>
        <button v-for="item in missed(run.ids)" :key="item" class="lab-text" @click="go(run.ids.indexOf(item))">第 {{ bank[item].day }} 天 · {{ bank[item].topic }} →</button>
        <div class="daily-actions">
          <button v-if="missed(run.ids).length" class="lab-primary" @click="retryRound()">重练本轮错题</button>
          <button v-if="mode==='day' || mode==='mix'" class="lab-outline" @click="open(mode,true)">{{ mode==='mix'?'再抽一组':'重练今日 12 题' }}</button>
          <button class="lab-text" @click="mode=''">返回实战</button>
        </div>
      </div>
      <small class="daily-note">首次作答保留原成绩，订正后移出错题。进度仅存于当前浏览器，按账号区分。</small>
    </div>
  </section>
</template>
