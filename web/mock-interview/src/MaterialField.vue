<script setup>
import { acceptedFiles, clipboardImages } from './api.js';

defineProps({
  id:String, label:String, modelValue:String, limit:Number, log:Array,
  required:Boolean, disabled:Boolean, optional:Boolean, rows:{type:Number, default:6},
  hint:{type:String, default:''}, placeholder:{type:String, default:''},
});
const emit = defineEmits(['update:modelValue', 'files']);

function paste(event) {
  const files = clipboardImages(event);
  if (!files.length) return;
  event.preventDefault();
  emit('files', files);
}

function choose(event) {
  emit('files', [...event.target.files]);
  event.target.value = '';
}
</script>

<template>
  <div>
    <label :for="id">
      {{ label }} <span v-if="optional" class="muted">（选填）</span>
    </label>
    <textarea :id="id" :name="id" :rows="rows" :maxlength="limit" :value="modelValue"
      :placeholder="placeholder" :required="required" :disabled="disabled"
      @input="emit('update:modelValue', $event.target.value)" @paste="paste"></textarea>
    <label class="file">上传{{ label }}附件
      <input type="file" :data-target="id" multiple :accept="acceptedFiles" :disabled="disabled" @change="choose">
    </label>
    <small v-if="hint" class="material-hint">{{ hint }}</small>
    <ul :id="id + '-attachments'" class="attachment-log" aria-live="polite">
      <li v-for="item in log" :key="item.id" :data-error="item.error || undefined">{{ item.name }} · {{ item.status }}</li>
    </ul>
  </div>
</template>
