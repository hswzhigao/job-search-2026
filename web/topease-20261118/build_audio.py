"""生成版本化连续 MP3；依赖 edge-tts、ffmpeg、ffprobe。"""
import asyncio,hashlib,json,subprocess
from pathlib import Path
import edge_tts
P=Path(__file__).resolve().parent;D=json.loads((P/'content.json').read_text());A=P/'audio';A.mkdir(exist_ok=True)
def spoken(s):
 for x,y in [('JeeSite','Jee Site'),('Vue3','Vue 三'),('React','瑞艾克特'),('TypeScript','Type Script'),('TokenHub','Token Hub'),('AI','A I'),('OA','O A'),('PC','P C'),('DTO','D T O'),('SQL','S Q L'),('API','A P I'),('outbox','out box'),('EXPLAIN','Explain'),('Prompt','提示词')]:s=s.replace(x,y)
 return s
async def one(q,sem):
 text=f"第{int(q['id'])}题。{q['title']}。记住三个词。"+'，'.join(q['anchors'])+'。参考回答。'+q['answer']+'。'
 for f in q['followups']:text+='追问。'+f['q']+'。'+f['a']+'。'
 text+='经历边界。'+q['boundary']+'。最后自己练习。'+q['check']
 text=spoken(text);path=A/(q['id']+'-'+hashlib.sha256(text.encode()).hexdigest()[:12]+'.mp3')
 if path.exists()and path.stat().st_size>1000:return q['id'],path
 async with sem:
  for attempt in range(4):
   try:
    temp=path.with_suffix('.part.mp3');await edge_tts.Communicate(text,'zh-CN-YunxiNeural',rate='+10%').save(str(temp));temp.replace(path);print('Ready',q['id'],flush=True);return q['id'],path
   except Exception:
    if attempt==3:raise
    await asyncio.sleep(2*(attempt+1))
async def main():
 sem=asyncio.Semaphore(3);return dict(await asyncio.gather(*(one(q,sem)for q in D['questions'])))
paths=asyncio.run(main())
def duration(p):return float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','default=noprint_wrappers=1:nokey=1',str(p)]))
tracks={}
for mode,qs,title in [('core',D['questions'][:6],'必练 6 题'),('full',D['questions'],'含加练 10 题')]:
 parts=[];chapters=[];offset=0
 for q in qs:
  wav=paths[q['id']].with_suffix('.wav')
  if not wav.exists():subprocess.run(['ffmpeg','-v','error','-y','-i',str(paths[q['id']]),'-ar','24000','-ac','1',str(wav)],check=True)
  seconds=duration(wav);chapters.append({'id':q['id'],'start':round(offset,3),'end':round(offset+seconds,3)});offset+=seconds;parts.append("file '"+str(wav)+"'")
 listing=A/(mode+'.txt');listing.write_text('\n'.join(parts));target=A/(mode+'-'+D['revision']+'.mp3')
 subprocess.run(['ffmpeg','-v','error','-y','-f','concat','-safe','0','-i',str(listing),'-c:a','libmp3lame','-b:a','48k','-metadata','title=特易资讯 2026-11-18 面试 '+title,str(target)],check=True)
 tracks[mode]={'title':title,'src':'audio/'+target.name,'revision':D['revision'],'duration':duration(target),'chapters':chapters};print(mode,round(tracks[mode]['duration']/60,1),'minutes',flush=True)
(P/'audio-manifest.json').write_text(json.dumps(tracks,ensure_ascii=False,indent=2)+'\n')
for p in list(A.glob('*.wav'))+list(A.glob('*.txt')):p.unlink()
