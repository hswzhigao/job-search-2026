import {createApp} from 'vue';
import {learningScope} from '../../shared/workspace-account.js';

const routes = {
  java: () => import('./courses/JavaCourse.vue'),
  advanced: () => import('./courses/AgentCourse.vue'),
};
const host = document.getElementById('course');
async function openCourse() {
  const account = await learningScope();
  const {default: Course} = await routes[host.dataset.course]();
  createApp(Course, {account}).mount(host);
}
openCourse().catch(error => {
  console.error(error);
  host.textContent = '课程加载失败，请刷新页面重试。';
});
