import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';

const bank = JSON.parse(await readFile(new URL('../data/question_bank.json', import.meta.url), 'utf8'));
const normalize = value => value.normalize('NFKD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/&/g, 'and').replace(/[^a-z0-9]/g, '');
const tiers = new Set(['plankton', 'tooclever', 'schooler', 'rare', 'deepcut', 'krillion']);
const added = bank.prompts.filter(prompt => prompt.id.startsWith('n'));
const original = bank.prompts.filter(prompt => prompt.id.startsWith('p'));
const previousLargeBatch = added.filter(prompt => Number(prompt.id.slice(1)) >= 54 && Number(prompt.id.slice(1)) <= 381);
const secondLargeBatch = added.filter(prompt => Number(prompt.id.slice(1)) >= 382 && Number(prompt.id.slice(1)) <= 997);
const newestBatch = added.filter(prompt => Number(prompt.id.slice(1)) >= 998);

test('expanded bank retains the original prompts and contains more than twelve thousand questions', () => {
  assert.equal(bank.version, 3);
  assert.equal(bank.prompts.length, 12867);
  assert.equal(original.length, 7);
  for (const id of ['p1', 'p2', 'p3', 'p4', 'p5', 'p6', 'p7']) {
    assert.ok(bank.prompts.some(prompt => prompt.id === id), `missing original prompt ${id}`);
  }
  assert.equal(added.length, 12860);
  assert.equal(previousLargeBatch.length, 328);
  assert.equal(secondLargeBatch.length, 616);
  assert.equal(newestBatch.length, 11863);
  const ids = new Set(bank.prompts.map(prompt => prompt.id));
  for (let i = 1; i <= 12860; i++) assert.ok(ids.has(`n${String(i).padStart(2, '0')}`), `missing category n${i}`);
  assert.ok(newestBatch.every(prompt => prompt.answers.length >= 24 && prompt.answers.length <= 35));
  assert.equal(new Set(bank.prompts.map(prompt => prompt.text.trim().toLocaleLowerCase())).size, bank.prompts.length, 'duplicate question text');
});

test('every newly added question has between 20 and 35 accepted answers', () => {
  assert.equal(added.length, 12860);
  for (const prompt of added) {
    assert.ok(prompt.answers.length >= 20, `${prompt.id} has only ${prompt.answers.length} answers`);
    assert.ok(prompt.answers.length <= 35, `${prompt.id} has ${prompt.answers.length} answers`);
  }
});

test('original questions are retained and expanded where their valid answer universe allows it', () => {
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

test('question bank has documented tiers and a very substantial answer pool', () => {
  assert.match(bank.tier_note, /editorial/i);
  assert.match(bank.generation_note, /letter.*length.*word-count/i);
  assert.ok(bank.prompts.reduce((sum, prompt) => sum + prompt.answers.length, 0) >= 435000);
});

test('NBA MVP answers include the latest completed season winner and historic winners', () => {
  const nba = bank.prompts.find(prompt => prompt.id === 'p3');
  assert.ok(nba.answers.some(answer => answer.answer === 'Bill Walton'));
  assert.ok(nba.answers.some(answer => answer.answer === 'Shai Gilgeous-Alexander'));
});
