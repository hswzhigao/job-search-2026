import {createApp} from 'vue';
import Accounts from './Accounts.vue';
import Workspace from './Workspace.vue';
import ModelSettings from './ModelSettings.vue';
import ResumeLibrary from './ResumeLibrary.vue';
import JdMatch from './JdMatch.vue';
import LearningLibrary from './LearningLibrary.vue';
import '../../shared/academy.css';
import './style.css';

const isHome = location.pathname === '/' || location.pathname === '/index.html';
if (isHome) document.title = '求职工作台';
const view = new URLSearchParams(location.search).get('view');
const workspaceViews = {model:ModelSettings, resumes:ResumeLibrary, match:JdMatch, library:LearningLibrary};
createApp(isHome ? (Object.hasOwn(workspaceViews,view) ? workspaceViews[view] : Workspace) : Accounts).mount('#app');
