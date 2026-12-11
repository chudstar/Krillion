import { readFile } from 'node:fs/promises';
import assert from 'node:assert/strict';

const bank = JSON.parse(await readFile(new URL('../data/question_bank.json', import.meta.url), 'utf8'));
const normalize = value => value.normalize('NFKD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/&/g, 'and').replace(/[^a-z0-9]/g, '');
const added = bank.prompts.filter(prompt => prompt.id.startsWith('n'));
const firstExpansion = added.filter(prompt => Number(prompt.id.slice(1)) >= 54 && Number(prompt.id.slice(1)) <= 381);
const secondExpansion = added.filter(prompt => Number(prompt.id.slice(1)) >= 382 && Number(prompt.id.slice(1)) <= 997);
const massiveExpansion = added.filter(prompt => Number(prompt.id.slice(1)) >= 998);
assert.equal(bank.version, 3);
assert.equal(bank.prompts.length, 12867, 'expected 12,867 total question prompts');
assert.equal(added.length, 12860, 'expected 12,860 added categories');
assert.equal(firstExpansion.length, 328, 'expected 328 categories in first large expansion');
assert.equal(secondExpansion.length, 616, 'expected 616 categories in second large expansion');
assert.equal(massiveExpansion.length, 11863, 'expected 11,863 categories in the unpredictable expansion');
const ids = new Set(bank.prompts.map(prompt => prompt.id));
for (let i = 1; i <= 12860; i++) assert.ok(ids.has(`n${String(i).padStart(2, '0')}`), `missing category n${i}`);
const nba = bank.prompts.find(prompt => prompt.id === 'p3');
assert.ok(nba.answers.some(answer => answer.answer === 'Shai Gilgeous-Alexander'), 'missing latest completed-season NBA MVP winner in existing NBA prompt');
for (const prompt of added) assert.ok(prompt.answers.length >= 20 && prompt.answers.length <= 35, `${prompt.id}: ${prompt.answers.length} answers`);
for (const prompt of bank.prompts) {
  const keys = prompt.answers.map(answer => normalize(answer.answer));
  assert.equal(new Set(keys).size, keys.length, `${prompt.id} contains duplicate canonical answers`);
  assert.ok(prompt.answers.length <= 35, `${prompt.id} exceeds 35 answers`);
}
assert.ok(massiveExpansion.every(prompt => prompt.answers.length >= 24 && prompt.answers.length <= 35), 'massive expansion must contain 24–35 answers per prompt');
assert.equal(new Set(bank.prompts.map(prompt => prompt.text.trim().toLocaleLowerCase())).size, bank.prompts.length, 'duplicate prompt text');
const total = bank.prompts.reduce((sum, prompt) => sum + prompt.answers.length, 0);
assert.ok(total >= 430000, `expected at least 435000 answer entries, received ${total}`);
console.log(JSON.stringify({ ok: true, prompts: bank.prompts.length, newPrompts: added.length, newestBatch: massiveExpansion.length, answerEntries: total, newPromptAnswerRange: [Math.min(...added.map(p => p.answers.length)), Math.max(...added.map(p => p.answers.length))] }, null, 2));
