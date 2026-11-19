import asyncio
import shutil
import subprocess
import time

import pytest

from app import listening


def wait_ready(client, key):
    for _ in range(200):
        job = client.get('/api/listen/tracks/'+key).json()
        if job['status'] in ['ready', 'failed']:
            return job
        time.sleep(.025)
    raise AssertionError('track did not finish')


@pytest.fixture()
def audio_service(client, tmp_path, monkeypatch):
    if not shutil.which('ffmpeg'):
        pytest.skip('ffmpeg required')
    service = listening.TrackManager(tmp_path)
    monkeypatch.setattr(listening, 'manager', service)
    sample = tmp_path/'tone.mp3'
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','sine=frequency=330:duration=0.2','-ar','24000','-ac','1',str(sample)],check=True)
    seen=[]
    async def synth(text, voice):
        seen.append(text)
        return sample
    monkeypatch.setattr(service, 'synth', synth)
    return service, seen, sample


def test_audio_auth_validation_and_not_ready(client, audio_service):
    url='/api/listen/tracks'
    assert client.post(url,headers={'X-Token':''},json={}).status_code==401
    assert client.get(url+'/not-a-key',headers={'X-Token':''}).status_code==401
    assert client.get(url+'/not-a-key').status_code==404
    assert client.post(url,headers={'Origin':'https://other.test'},json={'title':'x','chapters':[{'label':'x','text':'x'}]}).status_code==403
    for body in [{'title':'x','chapters':[]},{'title':'x','chapters':[{'label':'x','text':' '}]},
                 {'title':'x','voice':'web','chapters':[{'label':'x','text':'x'}]},
                 {'title':'x','chapters':[{'label':'x','text':'x'*250001}]}]:
        assert client.post(url,json=body).status_code==422


def test_no_truncation_cache_chapters_and_range(client, audio_service):
    service, seen, sample=audio_service
    text='甲'*1801
    body={'title':'笔记','chapters':[{'label':'第一章','text':text},{'label':'第二章','text':'乙'*1000}]}
    job=client.post('/api/listen/tracks',json=body).json();key=job['id']
    assert client.post('/api/listen/tracks',json=body).json()['id']==key
    ready=wait_ready(client,key)
    assert ready['status']=='ready' and ready['done']==5
    assert ''.join(seen)==text+'乙'*1000 and all(len(s)<=900 for s in seen)
    assert len(ready['chapters'])==2 and abs(ready['chapters'][-1]['end']-ready['duration'])<.25
    assert 'request' not in ready and 'text' not in ready
    url='/api/listen/tracks/'+key+'/file'
    full=client.get(url);assert full.status_code==200 and full.headers['content-type']=='audio/mpeg'
    part=client.get(url,headers={'Range':'bytes=0-1023'})
    assert part.status_code==206 and part.content==full.content[:1024]
    assert part.headers['content-range'].startswith('bytes 0-1023/')
    assert client.get(url,headers={'Range':'bytes=9999999-'}).status_code==416
    assert client.get(url,headers={'X-Token':''}).status_code==401
    assert client.head(url).status_code==200
    assert client.post('/api/listen/tracks',json=body).json()['status']=='ready' and len(seen)==5


def test_restart_resume_and_retry_failure(client,audio_service,monkeypatch):
    service,seen,sample=audio_service
    real_start=service.start
    monkeypatch.setattr(service,'start',lambda key:None)
    job=client.post('/api/listen/tracks',json={'title':'resume','chapters':[{'label':'x','text':'恢复任务'}]}).json()
    assert client.get('/api/listen/tracks/'+job['id']+'/file').status_code==409
    monkeypatch.setattr(service,'start',real_start)
    assert wait_ready(client,job['id'])['status']=='ready'
    async def fail(*args):raise RuntimeError('sensitive input must not be exposed')
    monkeypatch.setattr(service,'synth',fail)
    body={'title':'failure','chapters':[{'label':'x','text':'另一个任务'}]}
    job=client.post('/api/listen/tracks',json=body).json()
    failed=wait_ready(client,job['id'])
    assert failed['status']=='failed' and 'sensitive' not in failed['error']
    async def good(*args):return sample
    monkeypatch.setattr(service,'synth',good)
    assert client.post('/api/listen/tracks',json=body).json()['id']==job['id']
    assert wait_ready(client,job['id'])['status']=='ready'
