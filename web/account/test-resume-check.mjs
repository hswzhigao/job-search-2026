import {test} from 'node:test';
import assert from 'node:assert/strict';
import {checkResume} from './src/resume-check.js';

test('empty text, missing results, and sensitive content are distinguished', () => {
  assert.equal(checkResume('  ').score, 0);
  const report = checkResume('Java 工程师\n项目经历\n负责接口交付\n身份证号：此处为测试文字');
  assert.equal(report.issues[0].label, '隐私检查');
  assert.ok(report.issues.some(item=>item.label==='量化证据'));
  assert.equal(report.score + report.issues.reduce((n,item)=>n+item.points,0),100);
  assert.ok(!JSON.stringify(report).includes('此处为测试文字'));
});
test('checkpoints react to editing without treating dates as metrics', () => {
  const text = 'Java 工程师\n工作经历\n2022.06 — 至今\n项目经历\n设计并交付 API';
  const report = checkResume(text);
  assert.ok(report.checks.find(item=>item.label==='经历时间').pass);
  assert.equal(checkResume(text+'，耗时降低 20%').score,report.score+10);
});
