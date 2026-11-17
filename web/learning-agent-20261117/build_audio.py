"""生成专题连续音频。依赖 edge-tts、ffmpeg、ffprobe；音频不入 Git。"""
import asyncio,json,subprocess,hashlib
from pathlib import Path
import edge_tts
ROOT=Path(__file__).resolve().parent
DATA=json.loads((ROOT/'content.json').read_text())
AUDIO=ROOT/'audio';AUDIO.mkdir(exist_ok=True)
def spoken(s):
 for a,b in [('Hire CLI','Hire 命令行工具'),('pgvector','P G vector'),('pg_trgm','P G trigram'),('LangGraph','Lang Graph'),('Pydantic','派丹蒂克'),('JSON','杰森'),('Schema','斯基玛'),('MCP','M C P'),('RAG','检索增强生成'),('RRF','R R F'),('A2A','A to A'),('LLM','大语言模型'),('API','A P I'),('SOP','标准操作流程'),('CLI','命令行工具')]:s=s.replace(a,b)
 return s
async def chapter(m,sem):
 text=f"第{int(m['id'])}讲。{m['title']}。面试触发点。{m['trigger']}。先理解原理。{m['principle']}。举个例子。{m['example']}。参考回答。{m['answer']}。常见误区。{m['pitfall']}。今日练习。{m['task']}。经历边界。{m['boundary']}。"
 text=spoken(text);digest=hashlib.sha256(text.encode()).hexdigest()[:12];path=AUDIO/f"lesson-{m['id']}-{digest}.mp3"
 if path.exists() and path.stat().st_size>1000:return m['id'],path
 async with sem:
  for attempt in range(4):
   try:
    tmp=path.with_suffix('.part.mp3')
    await edge_tts.Communicate(text,'zh-CN-YunxiNeural',rate='+10%').save(str(tmp));tmp.replace(path)
    print('Ready lesson',m['id'],flush=True);return m['id'],path
   except Exception:
    if attempt==3:raise
    await asyncio.sleep(2*(attempt+1))
async def main():
 sem=asyncio.Semaphore(3)
 return dict(await asyncio.gather(*(chapter(m,sem)for m in DATA['modules'])))
paths=asyncio.run(main())
def duration(p):return float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','default=noprint_wrappers=1:nokey=1',str(p)]))
tracks={}
for mode,ms,title in [('core',[m for m in DATA['modules'] if m['core']],'优先补强 8 讲'),('full',DATA['modules'],'完整学习 16 讲')]:
 parts=[];chapters=[];offset=0
 for m in ms:
  raw=paths[m['id']];wav=raw.with_suffix('.wav')
  if not wav.exists():subprocess.run(['ffmpeg','-v','error','-y','-i',str(raw),'-ar','24000','-ac','1',str(wav)],check=True)
  seconds=duration(wav);chapters.append({'id':m['id'],'start':round(offset,3),'end':round(offset+seconds,3)});offset+=seconds;parts.append("file '"+str(wav)+"'")
 listing=AUDIO/(mode+'.txt');listing.write_text('\n'.join(parts))
 target=AUDIO/f"{mode}-{DATA['audioRevision']}.mp3"
 subprocess.run(['ffmpeg','-v','error','-y','-f','concat','-safe','0','-i',str(listing),'-c:a','libmp3lame','-b:a','48k','-metadata','title=2026-11-17 面试专项学习 '+title,'-metadata','artist=专项学习',str(target)],check=True)
 tracks[mode]={'src':'audio/'+target.name,'revision':DATA['audioRevision'],'title':title,'duration':duration(target),'chapters':chapters}
 print(mode,round(tracks[mode]['duration']/60,1),'minutes',flush=True)
(ROOT/'audio-manifest.json').write_text(json.dumps(tracks,ensure_ascii=False,indent=2)+'\n')
for p in list(AUDIO.glob('*.wav'))+list(AUDIO.glob('*.txt')):p.unlink()
