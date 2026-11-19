'use strict';
// 可用时声明为媒体播放；不依赖此实验 API，也不强制恢复用户主动暂停的音频。
document.addEventListener('play',event=>{
  if(event.target instanceof HTMLMediaElement){try{if(navigator.audioSession)navigator.audioSession.type='playback';}catch{}}
},true);
