import {createApp} from 'vue';
import DocumentPreview from './DocumentPreview.vue';

// Called from the standalone tech-notes editor. Only load PDF.js for PDFs.
export async function openPreview(host, file, url, kind, signal, close, deleteOriginal) {
  const component = kind==='pdf' ? (await import('./PdfPreview.vue')).default : DocumentPreview;
  if (signal.aborted) return;
  const app=createApp(component, kind==='pdf'
    ? {versionUrl:url,title:file.name,attachment:true,onClose:close,deleteOriginal}
    : {file,url,kind,onClose:close,deleteOriginal});
  app.mount(host);
  signal.addEventListener('abort',()=>app.unmount(),{once:true});
}
