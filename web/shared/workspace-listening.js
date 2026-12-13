export async function attachWorkspaceListening(account, reader) {
  if (!account || account === 'local') return;
  window.workspaceListeningAccount = account;
  const styles = document.createElement('link');
  styles.rel = 'stylesheet';
  styles.href = '/shared/background-audio.css';
  document.head.append(styles);
  await import('./background-audio.js?v=workspace-3');
  window.BackgroundAudio.setReader(() => {
    const chapters = reader().map(({label, section, text}) => ({
      label, text: text || (section ? window.BackgroundAudio.textOf(section) : ''),
    }));
    return {title: chapters[0]?.label || document.title, chapters};
  });
  return window.BackgroundAudio;
}
