<script setup>
import {computed,ref} from 'vue';
import {ChevronDown, EyeOff, CircleCheck, CircleAlert, PencilLine} from '@lucide/vue';
import {checkResume} from './resume-check.js';

const props = defineProps({text:String, changed:Boolean, version:Number});
defineEmits(['hide','edit','rewrite']);
const report = computed(() => checkResume(props.text));
const expanded = ref(false);
</script>
<template>
  <section class="cv-check" aria-label="简历体检">
    <div class="check-head">
      <div class="meter" :style="{'--score':report.score+'%'}"><b>{{ report.score }}</b></div>
      <div class="check-copy"><strong>{{ changed ? '编辑中' : 'v' + version }} · 简历体检 <small>满分 100</small></strong>
        <small>{{ report.issues.length ? report.issues.length + ' 项待核对 · ' + report.issues[0].issue : '9 项基础检查已通过，投递前请再核对事实。' }}</small>
      </div>
      <button class="plain" :aria-expanded="expanded" @click="expanded=!expanded">{{ expanded ? '收起建议' : '查看建议' }} <ChevronDown :class="{up:expanded}"/></button>
      <button class="plain" aria-label="隐藏简历体检" title="隐藏简历体检，可在更多操作中恢复" @click="$emit('hide')"><EyeOff/></button>
    </div>
    <div v-if="expanded" class="check-detail">
      <p>在本机按 9 项文本规则检查，每项通过获得对应分数。结果仅供自查，不能预测面试机会或 JD 匹配度。提取文字可能有遗漏，请对照原件核实。</p>
      <div class="check-row" v-for="item in report.issues" :key="item.label">
        <CircleAlert/><div><strong>{{ item.issue }}</strong><small>{{ item.tip }}</small></div><small>0 / {{ item.points }}</small>
      </div>
      <div class="passed"><span v-for="item in report.checks.filter(c=>c.pass)" :key="item.label"><CircleCheck/>{{ item.label }} +{{ item.points }}</span></div>
      <div v-if="report.issues.length" class="studio-actions">
        <button type="button" @click="expanded=false; $emit('edit')"><PencilLine/>修改正文</button>
        <button v-if="text.trim()" class="solid" type="button" @click="expanded=false; $emit('rewrite',report.issues.map(item=>item.issue))">带入 AI 改写</button>
      </div>
    </div>
  </section>
</template>
