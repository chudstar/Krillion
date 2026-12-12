import { readFile } from 'node:fs/promises';
import assert from 'node:assert/strict';

const bank = JSON.parse(await readFile(new URL('../data/question_bank.json', import.meta.url), 'utf8'));
const normalize = value => value.normalize('NFKD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/&/g, 'and').replace(/[^a-z0-9]/g, '');
const added = bank.prompts.filter(prompt => prompt.id.startsWith('n'));
const firstExpansion = added.filter(prompt => Number(prompt.id.slice(1)) >= 54 && Number(prompt.id.slice(1)) <= 381);
const secondExpansion = added.filter(prompt => Number(prompt.id.slice(1)) >= 382 && Number(prompt.id.slice(1)) <= 997);
const curatedExpansion = added.filter(prompt => Number(prompt.id.slice(1)) >= 998 && Number(prompt.id.slice(1)) <= 1013);
const challengeExpansion = added.filter(prompt => Number(prompt.id.slice(1)) >= 1014);
assert.equal(bank.version, 3);
assert.ok(bank.prompts.length >= 15887, 'expected at least 15,887 total question prompts');
assert.equal(added.length, bank.prompts.length - 7);
assert.equal(firstExpansion.length, 328);
assert.equal(secondExpansion.length, 616);
assert.equal(curatedExpansion.length, 16);
assert.ok(challengeExpansion.length > 11863);
const ids = new Set(bank.prompts.map(prompt => prompt.id));
for (let i = 1; i <= added.length; i++) assert.ok(ids.has(`n${String(i).padStart(2, '0')}`), `missing category n${i}`);
const nba = bank.prompts.find(prompt => prompt.id === 'p3');
assert.ok(nba.answers.some(answer => answer.answer === 'Shai Gilgeous-Alexander'));
for (const prompt of added) assert.ok(prompt.answers.length >= 20 && prompt.answers.length <= 35, `${prompt.id}: ${prompt.answers.length} answers`);
for (const prompt of bank.prompts) {
  const keys = prompt.answers.map(item => normalize(item.answer));
  assert.equal(new Set(keys).size, keys.length, `${prompt.id} contains duplicate canonical answers`);
  assert.ok(prompt.answers.length <= (prompt.id.startsWith('p') ? 55 : 35), `${prompt.id} exceeds its answer ceiling`);
  const used = new Map(keys.map((key, index) => [key, index]));
  for (const [index, answer] of prompt.answers.entries()) {
    assert.ok(['plankton', 'tooclever', 'schooler', 'rare', 'deepcut', 'krillion'].includes(answer.tier), `unknown tier in ${prompt.id}`);
    for (const alias of answer.aliases || []) {
      const key = normalize(alias);
      assert.ok(key, `${prompt.id} contains an empty alias`);
      const owner = used.get(key);
      assert.ok(owner === undefined || owner === index, `${prompt.id} has an ambiguous alias: ${alias}`);
      if (owner === undefined) used.set(key, index);
    }
  }
}
assert.ok(challengeExpansion.every(prompt => prompt.answers.length >= 24 && prompt.answers.length <= 35));
assert.equal(new Set(bank.prompts.map(prompt => prompt.text.trim().toLocaleLowerCase())).size, bank.prompts.length);
const total = bank.prompts.reduce((sum, prompt) => sum + prompt.answers.length, 0);
const aliases = bank.prompts.reduce((sum, prompt) => sum + prompt.answers.reduce((n, answer) => n + (answer.aliases?.length || 0), 0), 0);
assert.ok(total >= 533000);
assert.ok(aliases >= 1400);
console.log(JSON.stringify({
  ok: true,
  prompts: bank.prompts.length,
  newPrompts: added.length,
  newCuratedPrompts: curatedExpansion.length,
  newChallengePrompts: challengeExpansion.length,
  answerEntries: total,
  aliases,
  newPromptAnswerRange: [Math.min(...added.map(p => p.answers.length)), Math.max(...added.map(p => p.answers.length))]
}, null, 2));
