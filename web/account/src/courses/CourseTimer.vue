<script setup>
import {onUnmounted, ref} from 'vue';
const {seconds} = defineProps({seconds:Number});
const remaining = ref(seconds);
const running = ref(false);
const status = ref('');
let timer, deadline;
function stop() {
  clearInterval(timer);
  running.value = false;
}
function tick() {
  remaining.value = Math.max(0,Math.ceil((deadline-Date.now())/1000));
  if (!remaining.value) {
    stop();
    status.value = '时间到，请对照验收项。';
  }
}
function toggle() {
  if (running.value) {
    tick();
    stop();
    if (remaining.value) status.value = '已暂停。';
    return;
  }
  if (!remaining.value) remaining.value = seconds;
  deadline = Date.now() + remaining.value * 1000;
  running.value = true;
  status.value = '计时中。';
  timer = setInterval(tick,200);
}
function reset() {
  stop();
  remaining.value = seconds;
  status.value = '';
}
onUnmounted(stop);
</script>
<template>
  <div class="timer">
    <output id="timer-readout" aria-live="off" aria-label="剩余时间">{{ Math.floor(remaining/60) }}:{{ String(remaining%60).padStart(2,'0') }}</output>
    <button class="plain-button" id="timer-start" @click="toggle">{{ running ? '暂停' : !remaining ? '再计一次' : status ? '继续计时' : '开始计时' }}</button>
    <button class="plain-button" id="timer-reset" @click="reset">重置</button>
    <span id="timer-status" role="status">{{ status }}</span>
  </div>
</template>
