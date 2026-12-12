import { readFile, readdir } from 'node:fs/promises';
import assert from 'node:assert/strict';
import { documents } from '../src/docs.mjs';
import { aiLinks } from '../src/docs.mjs';
import { SITE } from '../src/config.mjs';

const bank = JSON.parse(await readFile('data/question_bank.json', 'utf8'));
const added = bank.prompts.filter(p => p.id.startsWith('n'));
const questionIds = new Set(bank.prompts.map(prompt => prompt.id));
const maxId = added.length;
assert.ok(bank.prompts.length >= 15887);
assert.equal(bank.prompts.filter(p => p.id.startsWith('p')).length, 7);
assert.equal(added.length, bank.prompts.length - 7);
assert.equal(added.filter(p => Number(p.id.slice(1)) >= 54 && Number(p.id.slice(1)) <= 381).length, 328);
assert.equal(added.filter(p => Number(p.id.slice(1)) >= 382 && Number(p.id.slice(1)) <= 997).length, 616);
assert.equal(added.filter(p => Number(p.id.slice(1)) >= 998 && Number(p.id.slice(1)) <= 1013).length, 16);
assert.ok(added.filter(p => Number(p.id.slice(1)) >= 1014).length > 11863);
for (let i = 1; i <= maxId; i++) assert.ok(questionIds.has(`n${String(i).padStart(2, '0')}`));
assert.ok(added.every(p => p.answers.length >= 20 && p.answers.length <= 35));
for (const prompt of bank.prompts) {
  const canonical = prompt.answers.map(a => a.answer.normalize('NFKD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/&/g, 'and').replace(/[^a-z0-9]/g, ''));
  assert.equal(new Set(canonical).size, canonical.length, `duplicate answers in ${prompt.id}`);
  assert.ok(prompt.answers.length <= (prompt.id.startsWith('p') ? 55 : 35), `too many answers in ${prompt.id}`);
}
const answerEntries = bank.prompts.reduce((sum, p) => sum + p.answers.length, 0);
const aliasEntries = bank.prompts.reduce((sum, p) => sum + p.answers.reduce((n, a) => n + (a.aliases?.length || 0), 0), 0);
assert.ok(answerEntries >= 533000);
assert.ok(aliasEntries >= 1400);
const config = JSON.parse(await readFile('vercel.json', 'utf8'));
assert.equal(config.outputDirectory, 'public');
assert.ok(config.crons.some(job => job.path === '/api/cron/sync'));
const cargo = await readFile('Cargo.toml', 'utf8');
assert.equal((cargo.match(/^\[\[bin\]\]/gm) || []).length, 11);
assert.ok(cargo.includes('vercel_runtime'));
assert.ok(cargo.includes('libsql'));
assert.ok(cargo.includes('lto = false'));
assert.ok(cargo.includes('codegen-units = 16'));
assert.ok(cargo.includes('opt-level = 1'));
assert.ok((await readFile('src/lib.rs', 'utf8')).includes('route == "/api/cron/sync"')); 
assert.equal((await readFile('src/lib.rs', 'utf8')).includes('wrangler'), false);
for (const path of ['public/index.html', 'public/zh.html', 'public/privacy/index.html', 'public/about/index.html', 'public/robots.txt', 'public/sitemap.xml']) {
  await readFile(path);
}
for (const path of Object.keys(documents())) await readFile(`public/${path.slice(1)}`);
for (const lang of ['en', 'zh']) assert.equal(aiLinks(lang).length, 5);
const homepage = await readFile('public/index.html', 'utf8');
assert.ok(homepage.includes('id="game"'));
assert.ok(homepage.includes('/app.mjs'));
assert.ok(homepage.includes('LOCAL_DEVELOPMENT') === false);
assert.ok(homepage.includes('https://openkrillion.com/'));
assert.ok(!homepage.includes('wrangler'));

const scan = async dir => {
  for (const entry of await readdir(dir, { withFileTypes: true })) {
    const path = `${dir}/${entry.name}`;
    if (entry.isDirectory()) {
      if (['node_modules', '.git', 'target', '.vercel'].includes(entry.name)) continue;
      await scan(path);
    } else if (/\.(mjs|js|json|md|txt|sql|html|css|example|rs|toml)$/.test(path)) {
      const text = await readFile(path, 'utf8');
      assert.ok(!/gh[pousr]_[A-Za-z0-9]{30,}|AKIA[A-Z0-9]{16}|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----/.test(text), `Sensitive material in ${path}`);
    }
  }
};
for (const dir of ['src', 'public', 'scripts', 'tests', 'docs', 'migrations', 'api']) await scan(dir);
const docs = Object.keys(documents());
assert.equal(docs.length, 4);
assert.ok(SITE.origin.startsWith('https://'));
console.log(JSON.stringify({ ok: true, staticPages: 4, documents: docs, vercel: true, rustApiBinaries: 11, prompts: bank.prompts.length, answerEntries, aliases: aliasEntries }, null, 2));
