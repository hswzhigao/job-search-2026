import {createApp} from 'vue';
import Navigation from './Navigation.vue';
import {loadContext} from './portal.js';

const host = document.querySelector('[data-portal]');
if (host) {
  loadContext(host.dataset.portal).then(() => {
    createApp(Navigation, {active:host.dataset.portal}).mount(host);
  }).catch(() => {
    // The static link remains usable if the navigation service is unavailable.
    host.querySelector('a').textContent = '返回求职工作台';
  });
}
