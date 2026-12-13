import {createApp} from 'vue';
import {learningScope} from '../../shared/workspace-account.js';
import Practice from './Practice.vue';

if (/^#(day-[1-7]|final)$/.test(location.hash)) location.replace('./advanced.html'+location.hash);
else learningScope().then(account => createApp(Practice,{account}).mount('#practice'));
