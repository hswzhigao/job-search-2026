import days from './quiz-bank.json' with { type: 'json' };

// Each day has four topics, each with one question per group. Keep IDs stable across saved sessions.
const units = days.flat();

export const groups = ['基础辨析','代码与推演','场景排障'];
export const perDay = groups.length * 4;
export const bank = Array.from({length:units.length * groups.length}, (_,id)=>{
  const day = Math.floor(id / perDay) + 1;
  const group = Math.floor(id % perDay / 4);
  const [[topic,hint,knowledge],questions] = units[(day-1)*4 + id%4];
  const [stem,right,b,c,reason] = questions[group];
  return {id,day,group,topic,hint,knowledge,stem,choices:[right,b,c],reason};
});
export const forDay = day=>bank.filter(q=>q.day===day).map(q=>q.id);

function shuffle(items) {
  const a = [...items];
  for(let i=a.length-1;i>0;i--){
    const j=Math.floor(Math.random()*(i+1));
    [a[i],a[j]]=[a[j],a[i]];
  }
  return a;
}
// One pass through each day before taking a second question. Prefer missed items within a day.
export function mix(day,latest) {
  const pools=Array.from({length:day},(_,i)=>shuffle(forDay(i+1))
    .sort((a,b)=>Number(latest[a]>0)-Number(latest[b]>0)));
  const ids=[];
  while(ids.length<perDay){
    for(const pool of shuffle(pools)){
      ids.push(pool.pop());
      if(ids.length===perDay) break;
    }
  }
  return ids;
}
export function session(ids) {
  return {ids,orders:ids.map(()=>shuffle([0,1,2])),answers:{},pos:0};
}
