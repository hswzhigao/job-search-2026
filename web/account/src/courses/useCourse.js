import {nextTick, onMounted, onUnmounted, reactive, ref, watch} from 'vue';

export function useRecords(key, fallback, valid) {
  const failed = ref(false);
  let data = fallback;
  try {
    const saved = JSON.parse(localStorage.getItem(key));
    if (saved && valid(saved)) data = saved;
  } catch { failed.value = true; }

  const records = reactive(data);
  watch(records, () => {
    try {
      localStorage.setItem(key, JSON.stringify(records));
      failed.value = false;
    } catch { failed.value = true; }
  });
  return {records, failed};
}

export function useCourseRoute(resolve) {
  const section = ref(null);
  const current = ref(resolve());
  const phase = ref('study');
  async function navigate() {
    current.value = resolve();
    phase.value = 'study';
    await nextTick();
    if (!section.value) return;
    section.value.focus({preventScroll:true});
    section.value.scrollIntoView({block:'start'});
  }
  onMounted(() => {
    window.addEventListener('hashchange', navigate);
    if (location.hash) section.value.scrollIntoView({block:'start'});
  });
  onUnmounted(() => window.removeEventListener('hashchange', navigate));
  return {section, current, phase};
}
