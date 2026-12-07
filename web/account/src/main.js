import {createApp} from 'vue';
import Accounts from './Accounts.vue';
import Workspace from './Workspace.vue';
import '../../shared/academy.css';
import './style.css';

const isHome = location.pathname === '/' || location.pathname === '/index.html';
if (isHome) document.title = '个人工作台 · 面试学习中心';
createApp(isHome ? Workspace : Accounts).mount('#app');
