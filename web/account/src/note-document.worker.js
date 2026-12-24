import MarkdownIt from 'markdown-it';
import {toMarkdown as doc} from '@mdgate/doc';
import {toMarkdown as docx} from '@mdgate/docx';

// Never resolve external URLs, embed HTML or execute macros supplied by a document.
const md = new MarkdownIt({html:false,linkify:false}).disable(['image','link','autolink']);
function decode(bytes) {
  if(bytes[0]===255 && bytes[1]===254) return new TextDecoder('utf-16le').decode(bytes);
  if(bytes[0]===254 && bytes[1]===255) return new TextDecoder('utf-16be').decode(bytes);
  try { return new TextDecoder('utf-8',{fatal:true}).decode(bytes); }
  catch { return new TextDecoder('gb18030').decode(bytes); }
}
self.onmessage=async ({data:{kind,buffer}})=>{
  try {
    const bytes=new Uint8Array(buffer);
    const word=kind==='doc'||kind==='docx';
    const text=word ? await (kind==='doc'?doc:docx)(bytes) : decode(bytes);
    if(word && !text.trim()) throw Error();
    // Large documents still have a paged source view without creating a huge DOM.
    const html=kind!=='text' && text.length<=300000 ? md.render(text) : '';
    self.postMessage({text,html});
  } catch {
    self.postMessage({error:'未能读取正文，请确认格式正确、文件未加密，或下载原件查看。'});
  }
};
