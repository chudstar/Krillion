import { readFile } from 'node:fs/promises';
import assert from 'node:assert/strict';

const bank = JSON.parse(await readFile(new URL('../data/question_bank.json', import.meta.url), 'utf8'));
const normalize = value => value.normalize('NFKD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/&/g, 'and').replace(/[^a-z0-9]/g, '');
const added = bank.prompts.filter(prompt => prompt.id.startsWith('n'));
const latestBatch = added.filter(prompt => Number(prompt.id.slice(1)) >= 54);
assert.equal(bank.prompts.length, 388, 'expected 388 question prompts');
assert.equal(added.length, 381, 'expected 381 non-original categories');
assert.equal(latestBatch.length, 328, 'expected 328 newly added categories');
for (let i = 1; i <= 381; i++) assert.ok(bank.prompts.some(p => p.id === `n${String(i).padStart(2, '0')}`), `missing category n${i}`);
const nba = bank.prompts.find(prompt => prompt.id === 'p3');
assert.ok(nba.answers.some(answer => answer.answer === 'Shai Gilgeous-Alexander'), 'missing latest NBA MVP winner in existing NBA prompt');
for (const prompt of added) assert.ok(prompt.answers.length >= 20 && prompt.answers.length <= 35, `${prompt.id}: ${prompt.answers.length} answers`);
for (const prompt of bank.prompts) {
  const keys = prompt.answers.map(answer => normalize(answer.answer));
  assert.equal(new Set(keys).size, keys.length, `${prompt.id} contains duplicate canonical answers`);
  assert.ok(prompt.answers.length <= 35, `${prompt.id} exceeds 35 answers`);
}
const total = bank.prompts.reduce((sum, prompt) => sum + prompt.answers.length, 0);
console.log(JSON.stringify({ ok: true, prompts: bank.prompts.length, newPrompts: added.length, answerEntries: total, newPromptAnswerRange: [Math.min(...added.map(p => p.answers.length)), Math.max(...added.map(p => p.answers.length))] }, null, 2));
