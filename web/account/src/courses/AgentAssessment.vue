<script setup>
import {computed} from 'vue';
import {rubric,graduationChecks,days} from '../../../ai-agent-sprint/plan.json';

const {state} = defineProps({state:{type:Object,required:true}});
defineEmits(['download']);
const rounds = [
  ['baseline','第 1 天','记下录音位置或答题要点，以及最卡的一轮。'],
  ['retest','第 7 天','记下复测录音位置、具体改进和仍需补的点。']
];
const levels = ['0 · 未讲出或明显有误','1 · 部分正确','2 · 完整且可验证'];
const score = entry => entry.scores.includes(null) ? null : entry.scores.reduce((a,b) => a+b,0);
const before = computed(() => score(state.baseline));
const after = computed(() => score(state.retest));
const diff = computed(() => {
  if (before.value === null || after.value === null) return '待对比';
  const n = after.value - before.value;
  return (n > 0 ? '+' : '') + n + ' 分';
});
const reminder = computed(() => {
  const {baseline,retest,final} = state;
  if (before.value === null || after.value === null || !baseline.evidence.trim() || !retest.evidence.trim())
    return '先完成两次同题评分，并填写两份证据。';
  if (after.value < 8 || retest.scores.includes(0))
    return '先补复测为 0 或 1 分的维度，换场景重答，复测至少 8 分且各项至少 1 分。';
  if (!graduationChecks.every((_,i) => final.checks[i]) || !final.evidence.trim())
    return '请逐项核对四条实战证据，完成或补齐后再验收。';
  return '';
});
</script>
<template>
  <section class="panel">
    <p class="lesson-kicker">第 1 天留基线 · 第 7 天同题复测</p>
    <h2>总验收</h2>
    <p>两次都闭卷，先答 90 秒，再用 60 秒回答同一追问。按下表独立评分，填完第 7 天再回看第一次记录。</p>
    <p class="prompt">{{ days[0].prompt }}</p>
    <p>固定追问：如果同义词几乎没有关键词重合，同时向量检索超时，你如何给用户输出，并验证这一策略？</p>
    <p class="muted">每项给 0–2 分。命中下方整条标准，且能举例或给可查证据，给 2 分。只讲到一部分给 1 分。漏答或关键判断错误给 0 分。</p>
    <div v-for="([label,criterion],i) in rubric" :key="label" class="score-grid">
      <div><strong>{{ label }}</strong><span class="muted">{{ criterion }}</span></div>
      <label v-for="[kind,title] in rounds" :key="kind">{{ title }}
        <select v-model="state[kind].scores[i]" :data-score="kind" :data-index="i" :aria-label="title+' · '+label">
          <option :value="null">待评分</option>
          <option v-for="(name,n) in levels" :key="n" :value="n">{{ name }}</option>
        </select>
      </label>
    </div>
    <div class="score-summary" aria-live="polite">
      <span>基线 <output id="baseline-total">{{ before===null ? '待评分' : before+' / 10' }}</output></span>
      <span>复测 <output id="retest-total">{{ after===null ? '待评分' : after+' / 10' }}</output></span>
      <span>变化 <output id="change-score">{{ diff }}</output></span>
    </div>
    <template v-for="[kind,title,hint] in rounds" :key="kind">
      <label :for="'evidence-'+kind"><strong>{{ title }}证据</strong></label>
      <textarea v-model="state[kind].evidence" :id="'evidence-'+kind" :data-evidence="kind" rows="3" maxlength="3000" :placeholder="hint"></textarea>
    </template>
  </section>
  <section class="panel">
    <h3>实战门槛</h3>
    <p>两次同题均有评分和证据，第 7 天至少 8/10 且没有 0 分项，再完成以下四条实战验收并留证据。</p>
    <fieldset><legend>实战证据</legend>
      <label class="check" v-for="(title,i) in graduationChecks" :key="i">
        <input type="checkbox" v-model="state.final.checks[i]" :data-check="i" data-section="final"><span>{{ title }}</span>
      </label>
    </fieldset>
    <label for="evidence-final"><strong>项目与实战记录</strong></label>
    <textarea v-model="state.final.evidence" id="evidence-final" data-evidence="final" rows="3" maxlength="3000"
      placeholder="记下项目卡、场景题时间、陌生追问和可复跑结果的位置。"></textarea>
    <p class="status" id="assessment-status" role="status" :data-pass="!reminder">{{ reminder || '达到本周首轮面试验收线。' }}</p>
    <div class="footnav"><a href="#day-7">← 返回第 7 天</a><button class="plain-button" data-export @click="$emit('download')">下载训练记录</button></div>
  </section>
</template>
