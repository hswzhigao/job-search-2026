import {learningScope} from '/shared/workspace-account.js';
import {attachWorkspaceListening} from '/shared/workspace-listening.js?v=3';

const list = document.querySelector('#questions');
const search = document.querySelector('#question-search');
const status = document.querySelector('#guide-status');
const extract = (element) => [...element.querySelectorAll('p, li')]
  .map((item) => item.textContent.trim()).filter(Boolean).join('。\n') || element.textContent.trim();

const playerReady = learningScope().then((account) => attachWorkspaceListening(account, () =>
  [...list.querySelectorAll('article')].filter((card) => !card.hidden && !card.closest('section').hidden)
    .slice(0, 5).map((card) => ({label:card.querySelector('h3').textContent,text:extract(card.querySelector('[data-part="explanation"]'))})),
)).catch(() => {status.textContent = '播放器加载失败，请刷新页面后重试。';});

list.addEventListener('click', async (event) => {
  const button = event.target.closest('[data-listen]');
  if (!button) return;
  const card = button.closest('article');
  const question = card.querySelector('h3').textContent.trim();
  const part = button.dataset.listen;
  const content = part === 'question' ? question : extract(card.querySelector('[data-part="' + part + '"]'));
  const title = button.textContent.replace(/^▶ 播放/, '') + ' · ' + question;
  const player = await playerReady;
  if (player) void player.playSelection({title, chapters:[{label:title,text:content}]});
});

search.addEventListener('input', () => {
  const query = search.value.trim().toLowerCase();
  let visible = 0;
  for (const group of list.children) {
    let count = 0;
    for (const card of group.querySelectorAll('article')) {
      card.hidden = !card.textContent.toLowerCase().includes(query);
      if (!card.hidden) count++;
    }
    group.hidden = !count;
    visible += count;
  }
  status.textContent = query ? `找到 ${visible} 道题` : '';
});
