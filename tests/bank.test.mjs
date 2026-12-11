import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';

const bank = JSON.parse(await readFile(new URL('../data/question_bank.json', import.meta.url), 'utf8'));
const normalize = value => value.normalize('NFKD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/&/g, 'and').replace(/[^a-z0-9]/g, '');
const tiers = new Set(['plankton', 'tooclever', 'schooler', 'rare', 'deepcut', 'krillion']);

test('expanded bank retains the original prompts and contains 388 total questions', () => {
  assert.equal(bank.version, 2);
  assert.equal(bank.prompts.length, 388);
  for (const id of ['p1', 'p2', 'p3', 'p4', 'p5', 'p6', 'p7']) {
    assert.ok(bank.prompts.some(prompt => prompt.id === id), `missing original prompt ${id}`);
  }
  for (let i = 1; i <= 381; i++) {
    assert.ok(bank.prompts.some(prompt => prompt.id === `n${String(i).padStart(2, '0')}`), `missing category n${i}`);
  }
  const latestBatch = bank.prompts.filter(prompt => prompt.id.startsWith('n') && Number(prompt.id.slice(1)) >= 54);
  assert.equal(latestBatch.length, 328);
});

test('every newly added question has between 20 and 35 accepted answers', () => {
  const added = bank.prompts.filter(prompt => prompt.id.startsWith('n'));
  assert.equal(added.length, 381);
  for (const prompt of added) {
    assert.ok(prompt.answers.length >= 20, `${prompt.id} has only ${prompt.answers.length} answers`);
    assert.ok(prompt.answers.length <= 35, `${prompt.id} has ${prompt.answers.length} answers`);
  }
});

test('existing questions are expanded where the valid answer universe allows it', () => {
  const expectedMinimums = { p1: 20, p2: 20, p3: 20, p4: 10, p5: 20, p6: 10, p7: 20 };
  for (const [id, minimum] of Object.entries(expectedMinimums)) {
    const prompt = bank.prompts.find(item => item.id === id);
    assert.ok(prompt.answers.length >= minimum, `${id} has ${prompt.answers.length} answers`);
  }
});

test('answers are unique after the same normalization the Rust service uses', () => {
  for (const prompt of bank.prompts) {
    const normalized = prompt.answers.map(answer => normalize(answer.answer));
    assert.equal(new Set(normalized).size, normalized.length, `duplicate answer in ${prompt.id}`);
    assert.ok(prompt.answers.every(answer => tiers.has(answer.tier)), `unknown tier in ${prompt.id}`);
    assert.ok(prompt.answers.every(answer => answer.answer.trim().length > 0), `empty answer in ${prompt.id}`);
  }
});

test('question bank has documented editorial tiers and a substantial expansion', () => {
  assert.match(bank.tier_note, /editorial/i);
  assert.ok(bank.prompts.reduce((sum, prompt) => sum + prompt.answers.length, 0) >= 9900);
});

test('NBA MVP answers include the current 2025–26 winner and historic winners', () => {
  const nba = bank.prompts.find(prompt => prompt.id === 'p3');
  assert.ok(nba.answers.some(answer => answer.answer === 'Bill Walton'));
  assert.ok(nba.answers.some(answer => answer.answer === 'Shai Gilgeous-Alexander'));
});
