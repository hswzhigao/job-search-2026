import {computed, ref} from 'vue';
import {workspaceRequest} from './workspace-api.js';

export const context = ref(null);
export const modules = computed(() => Object.fromEntries(
  (context.value?.modules || []).map(item => [item.id, item])
));
export const courses = computed(() =>
  ['agent', 'java', 'ai-application', 'knowledge', 'library'].map(id => modules.value[id]).filter(Boolean)
);

export async function loadContext(home = false) {
  context.value = await workspaceRequest(home ? '/home' : '/navigation');
}

export function courseProgress(course) {
  if (!course.total) return null;
  const key = `jobsearch:learning-progress:${course.id==='agent'?'agent-lab':course.id}:${context.value.user.id}`;
  try {
    const item = JSON.parse(localStorage.getItem(key));
    if (Number.isInteger(item?.completed) && item.completed >= 0 && item.completed <= course.total) {
      return {completed:item.completed, resume:/^#[a-z0-9-]{1,40}$/.test(item.resume) ? item.resume : ''};
    }
  } catch {}
  return {completed:0, resume:''};
}
