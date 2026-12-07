<script setup>
defineProps({ feedback:Object });
defineEmits(['play']);
</script>

<template>
  <div class="feedback">
    <span class="score">{{ feedback.score }} / 10</span>
    <template v-if="feedback.correct_points.length">
      <h3>答对的部分</h3>
      <ul><li v-for="(point, i) in feedback.correct_points" :key="i" class="text">{{ point }}</li></ul>
    </template>
    <template v-if="feedback.missing_points.length">
      <h3>错误与遗漏</h3>
      <ul><li v-for="(point, i) in feedback.missing_points" :key="i" class="text">{{ point }}</li></ul>
    </template>
    <h3>讲解</h3><p class="text">{{ feedback.explanation }}</p>
    <h3>参考回答</h3><p class="text">{{ feedback.reference_answer }}</p>
    <button type="button" @click="$emit('play', feedback.spoken_feedback)">▶ 听讲解</button>
  </div>
</template>
