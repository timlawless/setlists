import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

// The page keeps cleanLink inside index.html, so these tests read the shipped source and run that exact function.
const src = readFileSync(new URL('../app/index.html', import.meta.url), 'utf8');
const tracking = src.match(/^const TRACKING = .*;$/m);
const wrapper = src.match(/^const cleanWebLink = .*$/m);
const start = src.indexOf('function cleanLink(');
assert.ok(tracking && wrapper && start > -1, 'cleanLink, cleanWebLink and TRACKING must be in app/index.html');
let depth = 0, end = -1;
for (let i = src.indexOf('{', start); i < src.length; i++) {
  if (src[i] === '{') depth++;
  else if (src[i] === '}' && --depth === 0) { end = i + 1; break; }
}
const [cleanLink, cleanWebLink] = new Function(`${tracking[0]}\n${src.slice(start, end)}\n${wrapper[0]}\nreturn [cleanLink, cleanWebLink];`)();

test('unwraps a pasted Google redirect link to the real site', () => {
  const pasted = 'https://www.google.com/url?sa=t&rct=j&q=&esrc=s&source=web&cd=&cad=rja&uact=8&ved=2ahUKEwjC8cPb&url=https%3A%2F%2Fwww.ultimate-guitar.com%2Fsong&usg=AOvVaw0mMIwY&opi=89978449';
  assert.equal(cleanLink(pasted), 'https://www.ultimate-guitar.com/song');
});
test('unwraps a redirect on another Google domain', () => {
  assert.equal(cleanLink('https://www.google.co.uk/url?q=https%3A%2F%2Fexample.com%2Ftab&sa=U'), 'https://example.com/tab');
});
test('removes tracking parameters but keeps the ones the page needs', () => {
  assert.equal(cleanLink('https://example.com/song?id=7&utm_source=x&fbclid=abc'), 'https://example.com/song?id=7');
  assert.equal(cleanLink('https://www.youtube.com/watch?v=abc123&t=30'), 'https://www.youtube.com/watch?v=abc123&t=30');
});
test('adds https when the scheme is missing', () => {
  assert.equal(cleanLink('example.com/lyrics'), 'https://example.com/lyrics');
});
test('keeps an http link as http', () => {
  assert.equal(cleanLink('http://example.com/a'), 'http://example.com/a');
});
test('rejects anything that is not http or https', () => {
  for (const bad of ['javascript:alert(1)', 'data:text/html,hi', 'ftp://example.com/x']) assert.equal(cleanLink(bad), '', bad);
});
test('returns an empty string for empty or unusable input', () => {
  for (const bad of ['', '   ', 'not a link at all', null, undefined]) assert.equal(cleanLink(bad), '', String(bad));
});

test('cleanWebLink gives the same result as cleanLink for ordinary links', () => {
  assert.equal(cleanWebLink('https://www.google.com/url?q=https%3A%2F%2Fexample.com%2Ftab&sa=U'), 'https://example.com/tab');
  assert.equal(cleanWebLink('example.com/lyrics'), 'https://example.com/lyrics');
  assert.equal(cleanWebLink('https://www.ultimate-guitar.com/song?id=7&utm_source=x'), 'https://www.ultimate-guitar.com/song?id=7');
});
test('cleanWebLink refuses words, single words and non-web links (some browsers accept these as addresses)', () => {
  for (const bad of ['not a link at all', 'Walk This Way lyrics', 'hello', 'https://hello', 'javascript:alert(1)', 'ftp://example.com/x', '', '   ', null, undefined]) assert.equal(cleanWebLink(bad), '', String(bad));
});

test('cleanWebLink refuses text with spaces even where the URL parser would encode them', () => {
  assert.equal(cleanLink('https://example.com/my song'), 'https://example.com/my%20song'); // the plain parser accepts it
  assert.equal(cleanWebLink('https://example.com/my song'), '');
});

// Guards for the places that were switched to cleanLink. They check the page source, not behaviour in a browser.
test('links added under Sheet music, tabs and other links are cleaned before they are saved', () => {
  assert.match(src, /url = cleanWebLink\(raw\)/);
  assert.doesNotMatch(src, /url = norm\(g\('url'\)\)/);
});
test('the lyrics link is cleaned before Save compares and stores it', () => {
  assert.match(src, /const ly = cleanWebLink\(p\.lyrics_url\)/);
  assert.match(src, /Check the lyrics link\./);
});
test('the lyrics link is never shown without being cleaned', () => {
  assert.doesNotMatch(src, /safe\(s\.lyrics_url\)/);
  assert.doesNotMatch(src, /[^b]cleanLink\(s\.lyrics_url\)/);
  assert.doesNotMatch(src, /href="\$\{esc\(s\.lyrics_url\)\}"/);
});
