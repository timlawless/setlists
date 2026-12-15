// SQL check for sql/schema_v19_member_emails.sql, run on PGlite (a real Postgres engine that runs in Node).
// It builds a tiny stand-in for the parts of Supabase the function touches (auth.users, auth.uid(), the
// anon and authenticated roles, band_members and is_band_member as in SQL v1), runs the real v19 file twice,
// and checks who gets what. It is NOT a test against your real Supabase project.
//
// One-time setup (outside the repository, nothing is added to it):
//   mkdir /tmp/pg && cd /tmp/pg && npm init -y && npm i @electric-sql/pglite
// Run from the repository root, pointing Node at that install:
//   NODE_PATH=/tmp/pg/node_modules node test/sql/member-emails-sql-check.mjs
// Exits 0 when every check passes and 1 otherwise. It is not run by `node --test`.
import { createRequire } from 'node:module';
import { readFileSync } from 'node:fs';
const require = createRequire(import.meta.url);
const { PGlite } = await import(require.resolve('@electric-sql/pglite', { paths: [process.env.NODE_PATH || '.'] }));

const db = new PGlite();
const sqlFile = readFileSync(new URL('../../sql/schema_v19_member_emails.sql', import.meta.url), 'utf8');
let ok = 0, bad = 0;
const check = (name, cond, extra = '') => { cond ? ok++ : bad++; console.log((cond ? 'PASS ' : 'FAIL ') + name + (cond ? '' : ' :: ' + extra)); };

await db.exec(`
  create role anon nologin; create role authenticated nologin;
  create schema auth;
  create table auth.users (id uuid primary key, email varchar(255));
  create function auth.uid() returns uuid language sql stable as $$ select nullif(current_setting('test.uid', true), '')::uuid $$;
  create table public.band_members (band_id uuid not null, user_id uuid not null, role text not null default 'editor', primary key (band_id, user_id));
  create function public.is_band_member(b uuid) returns boolean language sql stable security definer set search_path = public as
    $$ select exists (select 1 from public.band_members where band_id = b and user_id = auth.uid()) $$;
  grant usage on schema public, auth to anon, authenticated;
  grant execute on function public.is_band_member(uuid), auth.uid() to anon, authenticated;
  insert into auth.users values
    ('00000000-0000-0000-0000-0000000000a1','jo@example.com'),('00000000-0000-0000-0000-0000000000a2','sam@example.com'),
    ('00000000-0000-0000-0000-0000000000a3','maya@example.com'),('00000000-0000-0000-0000-0000000000a4','outsider@example.com'),
    ('00000000-0000-0000-0000-0000000000a5','other-band@example.com');
  insert into public.band_members values
    ('00000000-0000-0000-0000-00000000b001','00000000-0000-0000-0000-0000000000a1','owner'),
    ('00000000-0000-0000-0000-00000000b001','00000000-0000-0000-0000-0000000000a2','editor'),
    ('00000000-0000-0000-0000-00000000b001','00000000-0000-0000-0000-0000000000a3','viewer'),
    ('00000000-0000-0000-0000-00000000b002','00000000-0000-0000-0000-0000000000a5','owner');
`);
await db.exec(sqlFile); await db.exec(sqlFile); // the real file, twice: safe to run again
check('0 the file runs twice without error', true);

const BAND = '00000000-0000-0000-0000-00000000b001', OTHER = '00000000-0000-0000-0000-00000000b002';
const as = async (role, uid, band) => {
  await db.exec(`reset role; set role ${role}; select set_config('test.uid', '${uid}', false);`);
  try { return { rows: (await db.query('select user_id, email from public.band_member_emails($1) order by email', [band])).rows }; }
  catch (e) { return { error: String(e.message) }; }
};
const emails = (r) => (r.rows || []).map((x) => x.email).join(',');

let r = await as('authenticated', '00000000-0000-0000-0000-0000000000a1', BAND);
check('1a the owner sees every member of the band', emails(r) === 'jo@example.com,maya@example.com,sam@example.com', JSON.stringify(r));
r = await as('authenticated', '00000000-0000-0000-0000-0000000000a2', BAND);
check('1b an editor sees every member too', emails(r) === 'jo@example.com,maya@example.com,sam@example.com', JSON.stringify(r));
r = await as('authenticated', '00000000-0000-0000-0000-0000000000a3', BAND);
check('1c a viewer sees every member too', emails(r) === 'jo@example.com,maya@example.com,sam@example.com', JSON.stringify(r));
r = await as('authenticated', '00000000-0000-0000-0000-0000000000a4', BAND);
check('2a a signed-in person who is not in the band gets nothing', (r.rows || []).length === 0, JSON.stringify(r));
r = await as('authenticated', '00000000-0000-0000-0000-0000000000a5', BAND);
check('2b a member of a different band gets nothing for this band', (r.rows || []).length === 0, JSON.stringify(r));
r = await as('authenticated', '00000000-0000-0000-0000-0000000000a5', OTHER);
check('2c and sees only their own band\'s members for theirs', emails(r) === 'other-band@example.com', JSON.stringify(r));
r = await as('authenticated', '00000000-0000-0000-0000-0000000000a1', '00000000-0000-0000-0000-00000000b999');
check('2d a band that does not exist gives nothing', (r.rows || []).length === 0, JSON.stringify(r));
r = await as('authenticated', '', BAND);
check('2e a signed-in role with no user id gets nothing', (r.rows || []).length === 0, JSON.stringify(r));
r = await as('anon', '', BAND);
check('3a an anonymous visitor is refused outright', /permission denied/i.test(r.error || ''), JSON.stringify(r));
r = await as('anon', '00000000-0000-0000-0000-0000000000a1', BAND);
check('3b an anonymous visitor is refused even with a member\'s id set', /permission denied/i.test(r.error || ''), JSON.stringify(r));
await db.exec('reset role; set role authenticated;');
let denied = '';
try { await db.query('select email from auth.users'); } catch (e) { denied = String(e.message); }
check('4a the signed-in role still cannot read auth.users directly', /permission denied/i.test(denied), denied);
await db.exec('reset role;');
const cols = (await db.query(`select column_name from information_schema.columns where table_schema='public' order by 1`)).rows.map((x) => x.column_name);
check('4b no email column was added to any public table', !cols.includes('email'), cols.join(','));
const obj = (await db.query(`select count(*)::int n from pg_proc p join pg_namespace s on s.oid=p.pronamespace where s.nspname='public' and p.proname='band_member_emails'`)).rows[0].n;
check('4c exactly one band_member_emails function exists after running twice', obj === 1, obj);

console.log(`${ok} of ${ok + bad} checks passed`);
process.exit(bad ? 1 : 0);
