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
const newCuratedBatch = added.filter(prompt => Number(prompt.id.slice(1)) >= 998 && Number(prompt.id.slice(1)) <= 1013);
const challengeBatch = added.filter(prompt => Number(prompt.id.slice(1)) >= 1014);

test('expanded bank retains every original question and includes the new curated layer', () => {
  assert.equal(bank.version, 3);
  assert.ok(bank.prompts.length >= 15887);
  assert.equal(original.length, 7);
  for (const id of ['p1', 'p2', 'p3', 'p4', 'p5', 'p6', 'p7']) {
    assert.ok(bank.prompts.some(prompt => prompt.id === id), `missing original prompt ${id}`);
  }
  assert.equal(added.length, bank.prompts.length - 7);
  assert.equal(previousLargeBatch.length, 328);
  assert.equal(secondLargeBatch.length, 616);
  assert.equal(newCuratedBatch.length, 16);
  assert.ok(challengeBatch.length > 11863);
  const ids = new Set(bank.prompts.map(prompt => prompt.id));
  for (let i = 1; i <= added.length; i++) assert.ok(ids.has(`n${String(i).padStart(2, '0')}`), `missing category n${i}`);
  assert.ok(challengeBatch.every(prompt => prompt.answers.length >= 24 && prompt.answers.length <= 35));
  assert.equal(new Set(bank.prompts.map(prompt => prompt.text.trim().toLocaleLowerCase())).size, bank.prompts.length, 'duplicate question text');
});

test('every added question has between 20 and 35 accepted canonical answers', () => {
  for (const prompt of added) {
    assert.ok(prompt.answers.length >= 20, `${prompt.id} has only ${prompt.answers.length} answers`);
    assert.ok(prompt.answers.length <= 35, `${prompt.id} has ${prompt.answers.length} answers`);
  }
});

test('original prompts have expanded answer pools where additional valid answers exist', () => {
  const minimums = { p1: 30, p2: 40, p3: 34, p4: 10, p5: 29, p6: 10, p7: 27 };
  for (const [id, minimum] of Object.entries(minimums)) {
    const prompt = bank.prompts.find(item => item.id === id);
    assert.ok(prompt.answers.length >= minimum, `${id} has ${prompt.answers.length} answers`);
  }
  assert.ok(newCuratedBatch.some(prompt => prompt.text === 'Name a famous novel'));
  assert.ok(newCuratedBatch.some(prompt => prompt.text === 'Name a space exploration mission'));
  assert.ok(newCuratedBatch.some(prompt => prompt.text === 'Name a mythological figure or deity'));
});

test('canonical answers and aliases are unique within each prompt', () => {
  for (const prompt of bank.prompts) {
    const canonical = prompt.answers.map(answer => normalize(answer.answer));
    assert.equal(new Set(canonical).size, canonical.length, `duplicate canonical answer in ${prompt.id}`);
    const used = new Map(canonical.map((key, index) => [key, index]));
    for (const [index, answer] of prompt.answers.entries()) {
      assert.ok(tiers.has(answer.tier), `unknown tier in ${prompt.id}`);
      assert.ok(answer.answer.trim().length > 0, `empty answer in ${prompt.id}`);
      for (const alias of answer.aliases || []) {
        const key = normalize(alias);
        assert.ok(key, `empty alias in ${prompt.id}`);
        const owner = used.get(key);
        assert.ok(owner === undefined || owner === index, `alias collides with another answer in ${prompt.id}: ${alias}`);
        if (owner === undefined) used.set(key, index);
      }
    }
  }
});

test('question bank documents its rarity model and has a larger answer pool', () => {
  assert.match(bank.tier_note, /editorial/i);
  assert.match(bank.generation_note, /letter.*length.*word-count/i);
  const answerCount = bank.prompts.reduce((sum, prompt) => sum + prompt.answers.length, 0);
  const aliasCount = bank.prompts.reduce((sum, prompt) => sum + prompt.answers.reduce((n, answer) => n + (answer.aliases?.length || 0), 0), 0);
  assert.ok(answerCount >= 533000);
  assert.ok(aliasCount >= 1400);
});

test('Albert Einstein remains an accepted canonical answer with a useful short alias', () => {
  const scientists = bank.prompts.find(prompt => prompt.id === 'n35');
  const einstein = scientists.answers.find(answer => answer.answer === 'Albert Einstein');
  assert.ok(einstein);
  assert.ok(einstein.aliases.includes('Einstein'));
});

test('NBA MVP answers retain historic winners and the previously added winner', () => {
  const nba = bank.prompts.find(prompt => prompt.id === 'p3');
  assert.ok(nba.answers.some(answer => answer.answer === 'Bill Walton'));
  assert.ok(nba.answers.some(answer => answer.answer === 'Shai Gilgeous-Alexander'));
});
