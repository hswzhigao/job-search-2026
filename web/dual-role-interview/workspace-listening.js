import {attachWorkspaceListening} from '/shared/workspace-listening.js';

function chapter(card) {
  const body = card.querySelector('.card-body')?.cloneNode(true);
  body?.querySelectorAll('button, audio').forEach((item) => item.remove());
  return {
    label: card.querySelector('.card-title')?.textContent || document.title,
    text: Array.from(body?.querySelectorAll('h3, p') || [])
      .map((item) => item.textContent.trim()).filter(Boolean).join('。\n'),
  };
}

try {
  const response = await fetch('/api/account/me', {cache:'no-store'});
  if (response.ok) {
    const {id} = await response.json();
    await attachWorkspaceListening(id, () => {
      const open = Array.from(document.querySelectorAll('#cards .card[open]'));
      const cards = open.length ? open : Array.from(document.querySelectorAll('#cards .card'));
      return cards.slice(0, 5).map(chapter);
    });
    const cards = document.querySelector('#cards');
    function addVoiceButtons() {
      for (const card of cards.querySelectorAll('.card')) {
        if (card.querySelector('.custom-voice')) continue;
        const button = Object.assign(document.createElement('button'), {
          type:'button', className:'custom-voice', textContent:'选择音色朗读',
        });
        button.addEventListener('click', () => {
          card.open = true;
          window.BackgroundAudio.setReader(() => {
            const item = chapter(card);
            return {title:item.label, chapters:[item]};
          });
          window.BackgroundAudio.show();
        });
        card.querySelector('.card-body')?.append(button);
      }
    }
    new MutationObserver(addVoiceButtons).observe(cards,{childList:true});
    addVoiceButtons();
  }
} catch (error) {
  console.error(error);
}
