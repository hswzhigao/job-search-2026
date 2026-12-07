"""把一组文本生成单条可 Range 播放的 MP3；生成任务和私有缓存可跨刷新恢复。"""
import asyncio
import hashlib
import json
import os
import re
import secrets
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict, Field, model_validator

from .accounts import workspace_account
from .notes import notes_context
from .tts import VOICES


class ChapterIn(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")
    label: str = Field(min_length=1, max_length=200)
    text: str = Field(min_length=1, max_length=250_000)


class TrackIn(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")
    title: str = Field(min_length=1, max_length=200)
    voice: Literal["yunxi", "yunjian", "xiaoxiao", "yunyang"] = "yunxi"
    chapters: list[ChapterIn] = Field(min_length=1, max_length=300)

    @model_validator(mode="after")
    def total_length(self):
        if sum(len(c.text) for c in self.chapters) > 250_000:
            raise ValueError("一次音频最多 250000 字，请分批收听")
        if any(not c.text.strip() for c in self.chapters):
            raise ValueError("章节正文不能为空")
        return self


def atomic_json(path, data):
    tmp = path.with_name(path.name + '.' + secrets.token_hex(4) + '.tmp')
    tmp.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
    tmp.chmod(0o600)
    tmp.replace(path)


async def command(*args):
    process = await asyncio.create_subprocess_exec(*args, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
    try:
        out, _ = await asyncio.wait_for(process.communicate(), timeout=180)
    except (TimeoutError, asyncio.CancelledError):
        process.kill()
        await process.communicate()
        raise
    if process.returncode:
        raise RuntimeError('audio processing failed')
    return out.decode().strip()


class TrackManager:
    def __init__(self, root):
        self.root = Path(root)
        self.tasks = {}
        self.build_limit = asyncio.Semaphore(1)
        self.synth_limit = asyncio.Semaphore(3)

    def directory(self, key):
        if not re.fullmatch(r'[a-f0-9]{64}', key):
            raise HTTPException(404, 'track not found')
        return self.root / key

    def read(self, key):
        path = self.directory(key) / 'job.json'
        if not path.is_file():
            raise HTTPException(404, 'track not found')
        return json.loads(path.read_text())

    def authorized_job(self, key, owner):
        job = self.read(key)
        if job.get("owner") != owner:
            raise HTTPException(404, "track not found")
        return job

    def public(self, key):
        job = self.read(key)
        return {k: job[k] for k in ['id', 'title', 'status', 'done', 'total', 'duration', 'chapters', 'error']}

    def start(self, key):
        if key in self.tasks:
            return
        if len(self.tasks) >= 6:
            raise HTTPException(429, '音频任务较多，请稍后重试')
        task = asyncio.create_task(self.build(key))
        self.tasks[key] = task
        task.add_done_callback(lambda _: self.tasks.pop(key, None))

    def create(self, body, owner=None):
        payload = body.model_dump()
        namespace = 'continuous-mp3-v1\n' if owner is None else f'account-track-v1:{owner}\n'
        key = hashlib.sha256((namespace + json.dumps(payload, sort_keys=True, ensure_ascii=False)).encode()).hexdigest()
        directory = self.directory(key)
        if (directory / 'job.json').is_file():
            job = self.read(key)
            if job['status'] == 'ready' and (directory / 'track.mp3').is_file():
                return self.public(key)
            if key in self.tasks:
                return self.public(key)
        if len(self.tasks) >= 6:
            raise HTTPException(429, '音频任务较多，请稍后重试')
        directory.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.root.chmod(0o700)
        job = dict(id=key, title=body.title, request=payload, owner=owner, status='queued', done=0,
                   total=sum((len(c.text)+899)//900 for c in body.chapters), duration=0, chapters=[], error='')
        atomic_json(directory / 'job.json', job)
        self.start(key)
        return self.public(key)

    def status(self, key, owner=None):
        job = self.authorized_job(key, owner)
        if job['status'] in ['queued', 'building'] and key not in self.tasks:
            self.start(key)  # 服务重启后按已存请求恢复；正文不发回浏览器。
        return self.public(key)

    async def synth(self, text, voice):
        import edge_tts
        cache = self.root / 'segments'
        cache.mkdir(parents=True, exist_ok=True, mode=0o700)
        key = hashlib.sha256((voice+'\n'+text).encode()).hexdigest()
        path = cache / (key+'.mp3')
        if path.is_file() and path.stat().st_size > 1000:
            return path
        async with self.synth_limit:
            if path.is_file() and path.stat().st_size > 1000:
                return path
            tmp = cache / (key+'.'+secrets.token_hex(6)+'.part.mp3')
            try:
                for attempt in range(3):
                    try:
                        await asyncio.wait_for(edge_tts.Communicate(text, VOICES[voice], rate='+0%').save(str(tmp)), timeout=90)
                        if tmp.stat().st_size <= 1000:
                            raise RuntimeError('empty audio')
                        tmp.chmod(0o600)
                        tmp.replace(path)
                        return path
                    except Exception:
                        if attempt == 2:
                            raise
                        await asyncio.sleep(attempt + 1)
            finally:
                tmp.unlink(missing_ok=True)

    async def build(self, key):
        async with self.build_limit:
            directory = self.directory(key)
            job = self.read(key)
            job.update(status='building', done=0, error='')
            atomic_json(directory / 'job.json', job)
            try:
                # 全部内容按 <=900 字切分，既不静默截断，也不依赖客户端逐段续播。
                parts = []
                for index, chapter in enumerate(job['request']['chapters']):
                    for start in range(0, len(chapter['text']), 900):
                        parts.append((index, chapter['text'][start:start+900]))
                paths = [None] * len(parts)
                async def synth_part(i, text):
                    paths[i] = await self.synth(text, job['request']['voice'])
                    job['done'] += 1
                    atomic_json(directory / 'job.json', job)
                pending = [asyncio.create_task(synth_part(i, text)) for i, (_, text) in enumerate(parts)]
                try:
                    await asyncio.gather(*pending)
                except BaseException:
                    for task in pending:
                        task.cancel()
                    await asyncio.gather(*pending, return_exceptions=True)
                    raise
                chapters = []
                offset = 0.0
                listing = []
                for i, ((index, _), raw) in enumerate(zip(parts, paths)):
                    wav = directory / f'part-{i}.wav'
                    await command('ffmpeg','-v','error','-y','-i',str(raw),'-ar','24000','-ac','1',str(wav))
                    seconds = float(await command('ffprobe','-v','error','-show_entries','format=duration','-of','default=noprint_wrappers=1:nokey=1',str(wav)))
                    if not chapters or chapters[-1]['index'] != index:
                        chapters.append(dict(index=index, label=job['request']['chapters'][index]['label'], start=round(offset,3), end=0))
                    offset += seconds
                    chapters[-1]['end'] = round(offset,3)
                    listing.append("file '"+str(wav.resolve())+"'")
                manifest = directory / 'concat.txt'
                manifest.write_text('\n'.join(listing))
                target = directory / 'track.part.mp3'
                await command('ffmpeg','-v','error','-y','-f','concat','-safe','0','-i',str(manifest),'-c:a','libmp3lame','-b:a','48k',str(target))
                duration = float(await command('ffprobe','-v','error','-show_entries','format=duration','-of','default=noprint_wrappers=1:nokey=1',str(target)))
                if abs(duration-offset) > .25:
                    raise RuntimeError('chapter alignment failed')
                target.chmod(0o600)
                target.replace(directory / 'track.mp3')
                job.update(status='ready', duration=duration, chapters=chapters)
            except asyncio.CancelledError:
                job.update(status='queued')
                raise
            except Exception as exc:
                job.update(status='failed', error='音频生成失败，请重新点击收听重试。')
                print('[listening]', key[:10], type(exc).__name__, flush=True)
            finally:
                for path in list(directory.glob('*.wav')) + list(directory.glob('*.txt')) + list(directory.glob('*.part.mp3')):
                    path.unlink(missing_ok=True)
                atomic_json(directory / 'job.json', job)

    async def close(self):
        tasks = list(self.tasks.values())
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)


manager = TrackManager(os.environ.get('LISTEN_CACHE_DIR', './listening-cache'))


def build_listening_router(auth_dependency):
    router = APIRouter(prefix='/api/listen', dependencies=[Depends(auth_dependency), Depends(notes_context)])

    @router.post('/tracks')
    async def create_track(body: TrackIn):
        return manager.create(body)

    @router.get('/tracks/{key}')
    async def track_status(key: str):
        return manager.status(key)

    @router.api_route('/tracks/{key}/file', methods=['GET', 'HEAD'])
    async def track_file(key: str):
        return track_response(key, None)

    return router


def track_response(key, owner):
    job = manager.authorized_job(key, owner)
    path = manager.directory(key) / 'track.mp3'
    if job['status'] != 'ready' or not path.is_file():
        raise HTTPException(409, '音频尚未生成完成')
    return FileResponse(path, media_type='audio/mpeg', headers={
        'Cache-Control':'private, no-store',
        'Content-Disposition': 'inline; filename="listening-'+key[:12]+'.mp3"',
    })


workspace_listening = APIRouter(prefix="/api/workspace/listen", tags=["learning audio"])


@workspace_listening.post("/tracks")
async def create_workspace_track(body: TrackIn, user=Depends(workspace_account)):
    if len(body.chapters) > 40 or sum(len(item.text) for item in body.chapters) > 20_000:
        raise HTTPException(422, "一次最多朗读 20,000 字，请分批生成。")
    return manager.create(body, user.id)


@workspace_listening.get("/tracks/{key}")
async def workspace_track_status(key: str, user=Depends(workspace_account)):
    return manager.status(key, user.id)


@workspace_listening.api_route("/tracks/{key}/file", methods=["GET", "HEAD"])
async def workspace_track_file(key: str, user=Depends(workspace_account)):
    return track_response(key, user.id)
