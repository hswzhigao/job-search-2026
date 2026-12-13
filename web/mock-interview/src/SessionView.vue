<script setup>
import { workspaceRequest } from '../../shared/workspace-api.js';
import { computed, ref } from 'vue';
import MaterialField from './MaterialField.vue';
import FeedbackPanel from './FeedbackPanel.vue';
import { clipboardImages, materialLimits } from './api.js';

const props = defineProps({
  accountId:String, session:Object, draft:String, supplements:Object, logs:Object, locked:Boolean, busy:Boolean,
  supportsRecognition:Boolean, dictating:Boolean, stopping:Boolean, micMessage:String,
  coachOpen:Boolean, materialsOpen:Boolean,
});
const emit = defineEmits(['draft', 'supplement', 'files', 'open-materials', 'submit', 'action', 'play']);
const modes = {coach:'教学陪练', mock:'真实模拟', assistant:'问题助手'};
const nextActions = {
  FOLLOW_UP:'继续追问', DEEPEN:'提高难度', TEACH_AND_RETRY:'讲解后巩固', SWITCH_TOPIC:'切换主题',
};
const assistant = computed(() => props.session.mode === 'assistant');
const turns = computed(() => props.session.turns || []);
const assistantTurns = computed(() => (props.session.assistant_turns || []).map((turn, i) => ({...turn, number:i + 1})).reverse());
const question = computed(() => props.session.current_question);
const lastTurn = computed(() => turns.value.at(-1));
const showingFeedback = computed(() => props.session.mode === 'coach' && lastTurn.value?.feedback && !props.coachOpen);
const evaluated = computed(() => turns.value.filter((turn) => turn.feedback));
const mean = (list) => (list.reduce((sum, turn) => sum + turn.feedback.score, 0) / list.length).toFixed(1);
const gaps = computed(() => evaluated.value.filter((turn) => turn.feedback.missing_points.length)
  .sort((a, b) => a.feedback.score - b.feedback.score).slice(0, 5)
  .map((turn) => `第 ${turn.number} 题 · ${turn.question.knowledge_point} — ${turn.feedback.missing_points.join('；')}`));
const coverage = computed(() => props.session.topics.map((topic) => {
  const matched = evaluated.value.filter((turn) => turn.question.topic === topic);
  return matched.length ? `${topic} · ${matched.length} 题 · 均分 ${mean(matched)}` : `${topic} · 暂无已评分回答`;
}));
const reportSections = computed(() => {
  const data = props.session.report;
  return [
    ['表现亮点', data?.strengths], ['岗位能力差距', data?.gaps], ['下一步练习', data?.practice],
    ['优先回看', gaps.value], ['主题覆盖', coverage.value],
  ].filter(([, items]) => items?.length);
});
const saving = ref(false);
const saved = ref(false);
const noteStatus = ref('');
async function saveReview() {
  const session = props.session;
  if (saving.value || saved.value || !props.accountId) return;
  saving.value = true;
  noteStatus.value = '';
  const body = [
    '## 面试复盘',
    '已作答 ' + evaluated.value.length + ' 题 · 均分 ' + mean(evaluated.value) + ' / 10',
    session.report?.overview,
    ...reportSections.value.map(([label, items]) => '## ' + label + '\n' + items.map(text => '- ' + text).join('\n')),
    '回看逐题记录 ' + location.origin + '/mock-interview/?session=' + encodeURIComponent(session.id),
  ].filter(Boolean).join('\n\n');
  try {
    await workspaceRequest('/notes/' + props.accountId + '/' + session.id, 'PUT', {
      title:'面试复盘 · ' + session.title, body, revision:0,
    });
    saved.value = true;
    noteStatus.value = '已保存到我的笔记。';
  } catch (error) {
    saved.value = error.status === 409;
    noteStatus.value = saved.value ? '这场复盘已有笔记，未覆盖。若已删除，可在回收站恢复。' : error.message;
  } finally {
    saving.value = false;
  }
}
const microphoneLabel = computed(() => props.dictating ? '停止语音输入' : assistant.value ? '录音提问' : '语音输入');
const microphoneHint = computed(() => props.micMessage || (props.supportsRecognition
  ? (assistant.value ? '允许麦克风后说出问题，停录后核对文字再生成，也可直接粘贴 JD 截图。' : '允许麦克风后开始转写，确认文字再提交。')
  : '当前浏览器不支持语音转写，可用 Chrome 或直接输入文字。'));

function pasteQuestion(event) {
  if (!assistant.value) return;
  const files = clipboardImages(event);
  if (!files.length) return;
  event.preventDefault();
  emit('open-materials', true);
  emit('files', 'assistant-' + props.supplements.destination, files);
}
</script>

<template>
  <section id="session" aria-label="当前面试">
    <div class="session-header panel">
      <div>
        <h2 class="text">{{ session.title }}</h2>
        <small>{{ modes[session.mode] }} · {{ session.level }} · {{ session.provider }}</small>
        <ul v-if="session.topics.length" class="topic-list" aria-label="考察范围">
          <li v-for="(topic, i) in session.topics" :key="i" class="text">{{ topic }}</li>
        </ul>
      </div>
      <small v-if="session.finished_at">已结束</small>
      <button v-else type="button" :disabled="locked" @click="emit('action', 'finish')">结束面试</button>
    </div>
    <div class="session-grid">
      <section v-if="assistant" class="panel assistant">
        <h2 id="phase-title" tabindex="-1">语音提问与回答</h2>
        <p class="muted">已提问 {{ assistantTurns.length }} / {{ session.max_turns }}。回答会结合本场材料和之前的问答。</p>
        <p v-if="session.finished_at">本场会话已结束，可以回看下方问答。</p>
        <template v-else>
          <form id="ask-form" class="answer-form" @submit.prevent="emit('submit')">
            <label>面试官的问题
              <textarea id="answer" rows="3" maxlength="2000" required :value="draft" :readonly="dictating" :disabled="busy"
                placeholder="输入题目，或点击下方麦克风录入" @input="emit('draft', $event.target.value)" @paste="pasteQuestion"></textarea>
            </label>
            <div class="actions">
              <button id="mic" type="button" :disabled="busy || stopping || !supportsRecognition" @click="emit('action', 'mic')">{{ microphoneLabel }}</button>
              <button type="submit" id="submit-answer" class="primary" :disabled="locked || dictating">生成回答 →</button>
            </div>
            <small id="mic-status" class="mic-status" role="status">{{ microphoneHint }}</small>
          </form>
          <details id="assistant-materials" class="assistant-materials" :open="materialsOpen" @toggle="emit('open-materials', $event.target.open)">
            <summary>补充 JD、简历或说明</summary>
            <p class="muted">可在提问框直接粘贴多张截图。补充材料会随下一问生效，可以先核对识别文字。</p>
            <label>贴到提问框的截图归入
              <select id="clipboard-target" :value="supplements.destination" @change="emit('supplement', 'destination', $event.target.value)">
                <option value="jd">招聘 JD</option><option value="resume">个人简历</option>
              </select>
            </label>
            <div class="form-grid materials">
              <MaterialField v-for="(label, field) in {jd:'招聘 JD', resume:'个人简历'}" :key="field"
                :id="'assistant-' + field" :label="label" :model-value="supplements[field]"
                :limit="materialLimits[field]" :log="logs['assistant-' + field]" :rows="3" :disabled="busy"
                @update:model-value="emit('supplement', field, $event)"
                @files="emit('files', 'assistant-' + field, $event)" />
            </div>
            <label>补充说明<textarea :value="supplements.notes" rows="2" maxlength="5000" :disabled="busy"
                @input="emit('supplement', 'notes', $event.target.value)"></textarea></label>
          </details>
        </template>
        <div class="assistant-turns">
          <article v-for="turn in assistantTurns" :key="turn.number" class="feedback">
            <h3>第 {{ turn.number }} 问</h3>
            <p class="text"><strong>问题</strong>　{{ turn.question }}</p>
            <h3>参考口述</h3>
            <p class="text">{{ turn.spoken_answer }}</p>
            <button type="button" @click="emit('play', turn.spoken_answer)">▶ 听参考回答</button>
            <details class="turn">
              <summary>展开技术讲解</summary>
              <p class="text">{{ turn.explanation }}</p>
            </details>
          </article>
        </div>
      </section>

      <template v-else>
        <section v-if="session.finished_at" class="panel report">
          <h2 id="phase-title" tabindex="-1">面试复盘</h2>
          <p>已作答 {{ evaluated.length }} 题 · 换题 {{ turns.length - evaluated.length }} 次</p>
          <p v-if="evaluated.length" class="score">作答均分 {{ mean(evaluated) }} / 10</p>
          <p v-else>本场没有已评分的作答。</p>
          <p v-if="session.report" class="text">{{ session.report.overview }}</p>
          <button v-else-if="evaluated.length" type="button" :disabled="locked" @click="emit('action', 'report')">生成 AI 复盘</button>
          <div v-if="accountId && evaluated.length" class="actions">
            <button v-if="!saved" type="button" :disabled="locked || saving" @click="saveReview">{{ saving ? '保存中…' : '保存复盘到我的笔记' }}</button>
            <small role="status">{{ noteStatus || '保存当前得分和复盘要点，不复制简历或 JD 原文。' }}</small>
            <a v-if="saved" :href="'/tech-notes/?id=' + session.id">打开笔记 →</a>
          </div>
          <template v-for="[title, items] in reportSections" :key="title">
            <h3>{{ title }}</h3>
            <ul><li v-for="(item, i) in items" :key="i" class="text">{{ item }}</li></ul>
          </template>
        </section>
        <section v-else-if="showingFeedback" class="panel">
          <h2 id="phase-title" tabindex="-1">第 {{ lastTurn.number }} 题讲解</h2>
          <p class="text muted">{{ lastTurn.question.text }}</p>
          <FeedbackPanel :feedback="lastTurn.feedback" @play="emit('play', $event)" />
          <div class="actions">
            <button class="primary" type="button" :disabled="locked" @click="emit('action', 'continue')">继续下一题 →</button>
            <small>{{ nextActions[lastTurn.next_action] || '' }}</small>
          </div>
        </section>
        <section v-else-if="question" class="panel">
          <small>第 {{ turns.length + 1 }} / {{ session.max_turns }} 题 · {{ question.topic }} · {{ question.knowledge_point }}</small>
          <h2 id="phase-title" tabindex="-1" class="question text">{{ question.text }}</h2>
          <button type="button" @click="emit('play', question.text)">▶ 听题</button>
          <form id="answer-form" class="answer-form" @submit.prevent="emit('submit')">
            <label>你的回答<textarea id="answer" rows="6" maxlength="8000" required :value="draft"
                :readonly="dictating" :disabled="busy" @input="emit('draft', $event.target.value)"
                placeholder="输入回答，或使用麦克风转成文字"></textarea></label>
            <button type="button" id="mic" :disabled="busy || stopping || !supportsRecognition" @click="emit('action', 'mic')">{{ microphoneLabel }}</button>
            <small id="mic-status" class="mic-status" role="status">{{ microphoneHint }}</small>
            <div class="actions">
              <button id="submit-answer" type="submit" class="primary" :disabled="locked || dictating">提交回答 →</button>
              <button type="button" id="unknown" :disabled="locked || dictating" @click="emit('action', 'unknown')">这题不会</button>
              <button type="button" id="skip" :disabled="locked || dictating" @click="emit('action', 'skip')">换一题</button>
            </div>
          </form>
        </section>
        <section v-if="turns.length" class="panel">
          <h2>逐题记录</h2>
          <details v-for="turn in [...turns].reverse()" :key="turn.number" class="turn"
            :open="Boolean(session.finished_at && turn.number === turns.length)">
            <summary>第 {{ turn.number }} 题 · {{ turn.question.knowledge_point }}
              {{ turn.skipped ? ' · 已换题' : turn.feedback ? ` · ${turn.feedback.score} / 10` : '' }}</summary>
            <p class="text"><strong>题目</strong>　{{ turn.question.text }}</p>
            <p class="text"><strong>回答</strong>　{{ turn.answer || '已换题' }}</p>
            <FeedbackPanel v-if="turn.feedback" :feedback="turn.feedback" @play="emit('play', $event)" />
          </details>
        </section>
      </template>
    </div>
  </section>
</template>
