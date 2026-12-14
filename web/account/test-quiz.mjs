import assert from 'node:assert/strict';
import {bank,forDay,session,mix} from './src/quiz.js';

assert.equal(bank.length,252);
assert.equal(new Set(bank.map(q=>q.topic)).size,84);
assert.equal(new Set(bank.map(q=>q.stem)).size,252);
for(const q of bank){
  assert.equal(new Set(q.choices).size,3);
  for(const text of [q.stem,q.hint,q.reason,q.knowledge,...q.choices]) assert.ok(text?.trim(),q.id);
}
for(let day=1;day<=21;day++){
  const ids=forDay(day);
  assert.equal(ids.length,12);
  for(let unit=0;unit<4;unit++){
    assert.equal(new Set([0,4,8].map(n=>bank[ids[unit+n]].topic)).size,1);
  }
  for(const order of session(ids).orders) assert.deepEqual([...order].sort(),[0,1,2]);
  const mixed=mix(day,{0:1});
  assert.equal(new Set(mixed).size,12);
  assert.ok(mixed.every(id=>bank[id].day<=day));
  assert.equal(new Set(mixed.map(id=>bank[id].day)).size,Math.min(12,day));
  if(day<=12) assert.ok(mixed.includes(0));
}
console.log('21 days, 84 topics, 252 questions, options and mixed rounds OK');
