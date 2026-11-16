"""用 edge-tts 预生成章节与连续 MP3；需 ffmpeg/ffprobe。音频不提交 Git。"""
import asyncio, json, subprocess, re
from pathlib import Path
import edge_tts
ROOT=Path(__file__).resolve().parent
DATA=json.loads((ROOT/'content.json').read_text())
AUDIO=ROOT/'audio'
AUDIO.mkdir(exist_ok=True)

def spoken(s):
    for old,new in [('Spring AI','Spring A I'),('SFT','监督微调'),('LoRA','Low Ra'),('A2A','A to A'),('ONNX','Onyx'),('PII','个人敏感信息'),('LangChain4j','Lang Chain for Java'),('LangGraph','Lang Graph'),('AgentScope','Agent Scope'),('pgvector','P G vector'),('pg_trgm','P G trigram'),('Hire CLI','Hire 命令行工具'),('MCP','M C P'),('LLM','大语言模型'),('RAG','检索增强生成'),('RRF','R R F'),('Token','token'),('outbox','out box'),('JVM','J V M'),('API','A P I'),('ACL','访问控制列表')]:
        s=s.replace(old,new)
    return s

async def chapter(q,sem):
    path=AUDIO/(q['id']+'.mp3')
    if path.exists() and path.stat().st_size>1000: return
    text=f"第{int(q['id'])}题。{q['title']}。建议回答。{q['answer']}。"
    text+='注意经历边界。'+q['boundary']+'。'
    for f in q['followups']:
        text+='可能追问。'+f['question']+'。回答。'+f['answer']+'。'
    async with sem:
        for attempt in range(4):
            try:
                tmp=path.with_suffix('.part.mp3')
                await edge_tts.Communicate(spoken(text),'zh-CN-YunxiNeural',rate='+5%').save(str(tmp))
                tmp.replace(path)
                print('audio ready',q['id'],flush=True)
                return
            except Exception as e:
                if attempt==3: raise
                await asyncio.sleep(2*(attempt+1))

async def main():
    sem=asyncio.Semaphore(3)
    await asyncio.gather(*(chapter(q,sem) for q in DATA['questions']))
asyncio.run(main())

def duration(p):
    return float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','default=noprint_wrappers=1:nokey=1',str(p)]))
tracks={}
by_id={q['id']:q for q in DATA['questions']}
track_specs=[('sprint',[by_id[id] for id in DATA['sprintIds']]),('core',[q for q in DATA['questions'] if q['priority']=='P0']),('full',DATA['questions'])]
titles={'sprint':'复盘必练 6 题','core':'核心必练 12 题','full':'完整巩固 35 题'}
revision=DATA.get('audioRevision','review-20261116-v2')
for mode,questions in track_specs:
    # 标准化各段音频，再拼接，确保章节时间与连续轨道一致。
    parts=[]; chapters=[]; offset=0
    for q in questions:
        raw=AUDIO/(q['id']+'.mp3'); wav=AUDIO/(q['id']+'.wav')
        if not wav.exists():
            subprocess.run(['ffmpeg','-v','error','-y','-i',str(raw),'-ar','24000','-ac','1',str(wav)],check=True)
        seconds=duration(wav)
        chapters.append({'id':q['id'],'start':round(offset,3),'end':round(offset+seconds,3)})
        offset+=seconds; parts.append("file '"+str(wav)+"'")
    listing=AUDIO/(mode+'.txt'); listing.write_text('\n'.join(parts))
    target=AUDIO/(mode+'-'+revision+'.mp3')
    subprocess.run(['ffmpeg','-v','error','-y','-f','concat','-safe','0','-i',str(listing),'-c:a','libmp3lame','-b:a','48k','-metadata','title=沪上阿姨面试冲刺 · '+titles[mode],'-metadata','artist=面试准备',str(target)],check=True)
    tracks[mode]={'src':'audio/'+mode+'-'+revision+'.mp3','revision':revision,'title':titles[mode],'duration':duration(target),'chapters':chapters}
    print(mode,round(tracks[mode]['duration']/60,1),'minutes',flush=True)
(ROOT/'audio-manifest.json').write_text(json.dumps(tracks,ensure_ascii=False,indent=2))
for path in AUDIO.glob('*.wav'): path.unlink()
for path in AUDIO.glob('*.txt'): path.unlink()
